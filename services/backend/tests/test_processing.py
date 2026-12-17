import numpy as np
import pandas as pd
import pytest

from src.api.utils import granularity_level_lookup, parse_som_args, to_json
from src.controller.heartrate import HeartrateController
from src.controller.steps import StepsController
from src.preprocessing.pixelchart_preprocessor import PixelChartPreprocessor
from src.preprocessing.som_preprocessor import SOMPreprocessor
from src.som.evaluation import EvalModel, ranges
from src.som.training import TrainSom


def minutes(values, patient_id=1, start="2024-03-04 08:00"):
    return pd.DataFrame(
        {
            "patient_id": patient_id,
            "time_stamp": pd.date_range(start, periods=len(values), freq="min"),
            "value": values,
        }
    )


def test_granularity_levels_of_the_frontend():
    assert [granularity_level_lookup(level) for level in (1, 2, 3, 4)] == ["1min", "15min", "h", "D"]


def test_heart_rate_is_averaged_and_steps_are_summed(config):
    config.preprocessing.granularity_level = "15min"
    data = minutes(list(range(60, 90)))  # 30 minutes: 60, 61, ..., 89

    heart_rate = HeartrateController.summarize_to_gran_level(data, config)
    steps = StepsController.summarize_to_gran_level(data, config)

    assert list(heart_rate.columns) == ["patient_id", "time_stamp", "values"]
    assert heart_rate["values"].tolist() == [67.0, 82.0]
    assert steps["values"].tolist() == [sum(range(60, 75)), sum(range(75, 90))]
    assert heart_rate["time_stamp"].tolist() == [pd.Timestamp("2024-03-04 08:00"), pd.Timestamp("2024-03-04 08:15")]


def test_sequences_skip_gaps_and_are_normalized(config, monkeypatch):
    values = [60, 61, 62, 63, 64, np.nan, 66, 67, 68, 69]
    aggregated = pd.DataFrame(
        {
            "patient_id": 1,
            "time_stamp": pd.date_range("2024-03-04", periods=len(values), freq="h"),
            "values": values,
        }
    )
    monkeypatch.setattr(HeartrateController, "get_heartrate", staticmethod(lambda config: aggregated.copy()))
    config.preprocessing.attribute = "heartrate"
    config.preprocessing.seq_len = 3
    config.preprocessing.window_size = 1
    config.preprocessing.norm = "min_max"

    preprocessor = SOMPreprocessor(config)
    preprocessor.run_preprocessing()

    # 8 windows of length 3; the three that contain the gap are dropped
    assert preprocessor.X_un_normalized.tolist() == [
        [60, 61, 62],
        [61, 62, 63],
        [62, 63, 64],
        [66, 67, 68],
        [67, 68, 69],
    ]
    assert preprocessor.reverse_lookup[:, 0].tolist() == [0, 1, 2, 6, 7]
    # the share of a person's sequences in a cell counts only those without gaps
    assert preprocessor.sequences_patient_len == {1: 5}
    assert preprocessor.norm_values == [60, 69]
    assert preprocessor.X_normalized.min() == 0 and preprocessor.X_normalized.max() == 1


def test_training_iterations_come_from_the_slider(config):
    args = dict(
        attribute="heartrate", windowSize=1, seqLen=6, granularityLevel=3, norm="MinMax", somShape=5, trainingIter=7
    )
    config = parse_som_args(config, args, patient_id=1)
    assert config.training.training_iterations == 700  # the slider counts in hundreds
    assert (config.training.som_shape_0, config.training.som_shape_1) == (5, 5)
    assert config.preprocessing.granularity_level == "h"


@pytest.fixture(scope="module")
def trained_som():
    from src.som.utils import load_config

    config = load_config()
    config.patient_id = 1
    config.preprocessing.attribute = "heartrate"
    config.preprocessing.granularity_level = "h"
    config.preprocessing.seq_len = 6
    config.preprocessing.window_size = 1
    config.preprocessing.norm = "min_max"
    config.training.som_shape_0 = config.training.som_shape_1 = 3
    config.training.training_iterations = 500

    preprocessor = SOMPreprocessor(config)
    preprocessor.run_preprocessing()
    trainer = TrainSom(config=config, data=preprocessor.X_normalized, model="som")
    trainer.train_som()
    return EvalModel(config, preprocessor, trainer), preprocessor, trainer


def test_som_assigns_every_sequence_to_exactly_one_cell(trained_som):
    evaluation, preprocessor, _ = trained_som
    cells = evaluation.get_mean_min_max()
    assert sum(cell[4] for cell in cells) == len(preprocessor.X_normalized)
    for position, minimum, mean, maximum, count, lower_quartile, upper_quartile in cells:
        assert 0 <= position[0] < 3 and 0 <= position[1] < 3
        assert count > 0
        assert np.all(np.array(minimum) <= np.array(mean) + 1e-9)
        assert np.all(np.array(mean) <= np.array(maximum) + 1e-9)
        assert np.all(np.array(lower_quartile) <= np.array(upper_quartile) + 1e-9)


def test_cells_are_those_of_minisom(trained_som):
    evaluation, preprocessor, trainer = trained_som
    expected = trainer.som.win_map(preprocessor.X_normalized, return_indices=True)
    # the same cells in the same order, with the same sequences
    assert list(evaluation.cells) == [(int(row), int(col)) for row, col in expected]
    for (row, col), sequences in expected.items():
        assert evaluation.cells[(int(row), int(col))].tolist() == sequences


def test_ranges_join_starts_one_step_apart():
    assert ranges([7, 1, 2, 3, 5], 1) == [[1, 3], [5, 5], [7, 7]]
    assert ranges([0, 2, 4, 5], 2) == [[0, 4], [5, 5]]


def test_som_statistics_cover_the_parts_of_the_day(trained_som):
    evaluation, _, _ = trained_som
    evaluation.compute_statistics()
    shares = evaluation.context_info.drop(columns="position")
    assert len(evaluation.context_info) == len(evaluation.cells)
    assert np.allclose(shares.sum(axis=1), 1, atol=0.05)  # shares per cell are rounded to 2 digits


def test_similar_pattern_search_finds_an_identical_sequence(client, config):
    config.patient_id = 1
    config.preprocessing.granularity_level = "h"
    hourly = HeartrateController.get_heartrate(config)
    start = 100
    while hourly["values"].iloc[start : start + 6].isna().any():
        start += 1
    pattern = hourly["values"].iloc[start : start + 6].tolist()

    response = client.post(
        "/similarpatterns/1",
        query_string=dict(attribute="heartrate", windowSize=1, seqLen=6, granularityLevel=3, norm="MinMax", showTop=5),
        json={"patterns": pattern},
    )

    assert response.status_code == 200
    matches = pd.read_json(pd.io.common.StringIO(response.get_json()["message"]))
    assert len(matches) == 5
    assert matches["distance"].iloc[0] == pytest.approx(0)
    assert matches["distance"].is_monotonic_increasing
    assert pd.Timestamp(matches["time_stamp"].iloc[0]) == hourly["time_stamp"].iloc[start]


def test_sequences_start_every_window_size_rows(config, monkeypatch):
    # 10 rows: windows of 3 rows start at rows 0, 3 and 6; row 9 belongs to no window
    aggregated = pd.DataFrame(
        {"patient_id": 1, "time_stamp": pd.date_range("2024-03-04", periods=10, freq="h"), "values": range(60, 70)}
    )
    monkeypatch.setattr(HeartrateController, "get_heartrate", staticmethod(lambda config: aggregated.copy()))
    config.preprocessing.attribute = "heartrate"
    config.preprocessing.seq_len = 3
    config.preprocessing.window_size = 3
    config.preprocessing.norm = "min_max"

    preprocessor = SOMPreprocessor(config)
    preprocessor.run_preprocessing()

    assert preprocessor.X_un_normalized.tolist() == [[60, 61, 62], [63, 64, 65], [66, 67, 68]]
    assert preprocessor.reverse_lookup[:, 0].tolist() == [0, 3, 6]


def test_steps_without_any_value_are_a_gap(config):
    # four quarters of an hour: complete, without any value, partly without values, complete
    values = [1.0] * 15 + [np.nan] * 15 + [np.nan] * 10 + [2.0] * 5 + [3.0] * 15
    config.preprocessing.granularity_level = "15min"

    steps = StepsController.summarize_to_gran_level(minutes(values), config)["values"].tolist()

    assert steps[0] == 15 and np.isnan(steps[1]) and steps[2] == 10 and steps[3] == 45


def test_pixel_chart_by_day_keeps_the_weeks_in_order_across_new_year(config, monkeypatch):
    # Sunday, 1 January 2023, belongs to ISO week 52 of 2022
    days = pd.DataFrame(
        {"patient_id": 1, "time_stamp": pd.date_range("2022-12-28", "2023-01-10", freq="D"), "values": 70.0}
    )
    monkeypatch.setattr(HeartrateController, "get_heartrate", staticmethod(lambda config: days.copy()))
    config.preprocessing.attribute = "heartrate"
    config.preprocessing.granularity_level = "D"

    chart = PixelChartPreprocessor(config, starts=["2023-01-01 00:00:00", "2023-01-09 00:00:00"])
    chart.run_preprocessing()

    assert chart.y_text == ["Week 52", "Week 1", "Week 2"]
    assert chart.row_starts == ["2022-12-26 00:00:00", "2023-01-02 00:00:00", "2023-01-09 00:00:00"]
    assert chart.values[0] == ["null", "null", 70, 70, 70, 70, 70]
    assert chart.values[2] == [70, 70, "null", "null", "null", "null", "null"]
    assert chart.selected_x_y == {"first_x": [6, 0], "first_y": [1, 3]}


def test_json_for_the_browser_has_no_nan():
    assert to_json([[0, 1], [float("nan"), 2.5], {"a": float("inf")}]) == '[[0, 1], [null, 2.5], {"a": null}]'


def test_missing_rows_become_gaps(config):
    # four hours of minutes, the third hour without any rows (not even NULL)
    data = minutes([70] * 240)
    data = data[(data["time_stamp"] < "2024-03-04 10:00") | (data["time_stamp"] >= "2024-03-04 11:00")]
    config.preprocessing.granularity_level = "h"

    for controller in (HeartrateController, StepsController):
        hours = controller.summarize_to_gran_level(data, config)
        assert hours["time_stamp"].dt.hour.tolist() == [8, 9, 10, 11]
        assert np.isnan(hours["values"].iloc[2])  # a gap, so no sequence joins 9:00 and 11:00
