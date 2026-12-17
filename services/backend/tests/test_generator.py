import pandas as pd
import pytest

from src.mock.generator import generate

SMALL = dict(seed=1, persons=3, start="2024-03-01", days=14)


@pytest.fixture(scope="module")
def tables():
    return generate(**SMALL)


def test_same_seed_gives_same_data(tables):
    again = generate(**SMALL)
    for name, table in tables.items():
        pd.testing.assert_frame_equal(table, again[name])


def test_other_seed_gives_other_data(tables):
    other = generate(**dict(SMALL, seed=2))
    assert not tables["heartrate"]["value"].equals(other["heartrate"]["value"])


def test_one_row_per_person_and_minute(tables):
    for name in ("heartrate", "steps"):
        table = tables[name]
        assert list(table.columns) == ["patient_id", "time_stamp", "value"]
        assert len(table) == 3 * 14 * 24 * 60
        assert sorted(table["patient_id"].unique()) == [1, 2, 3]
        assert not table.duplicated(["patient_id", "time_stamp"]).any()


def test_values_are_plausible(tables):
    heart_rate = tables["heartrate"]["value"].dropna()
    steps = tables["steps"]["value"].dropna()
    assert heart_rate.between(40, 200).all()
    assert steps.between(0, 200).all()


def test_device_is_sometimes_not_worn(tables):
    missing = tables["heartrate"]["value"].isna().mean()
    assert 0.01 < missing < 0.35
    # heart rate and steps are missing at the same minutes
    assert (tables["heartrate"]["value"].isna() == tables["steps"]["value"].isna()).all()


def test_nights_are_calmer_than_days(tables):
    heart_rate = tables["heartrate"].dropna()
    steps = tables["steps"].dropna()
    night_hours, day_hours = [3, 4], [12, 13, 14]
    night = heart_rate[heart_rate["time_stamp"].dt.hour.isin(night_hours)]["value"].mean()
    day = heart_rate[heart_rate["time_stamp"].dt.hour.isin(day_hours)]["value"].mean()
    assert night < day - 5
    assert steps[steps["time_stamp"].dt.hour.isin(night_hours)]["value"].mean() < 1


def test_weather_is_hourly_with_icon_codes(tables):
    weather = tables["weather"]
    assert list(weather.columns) == ["time_stamp", "temp", "weather_icon"]
    assert len(weather) == 14 * 24
    assert weather["weather_icon"].str.fullmatch(r"(01|02|03|04|09|10|13)[dn]").all()
    assert weather["temp"].between(240, 320).all()  # Kelvin


def test_period_must_lie_within_one_year():
    with pytest.raises(ValueError):
        generate(start="2024-12-20", days=20)
