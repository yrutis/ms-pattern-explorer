import datetime
import json

import pytest

from src.controller import datasource

BASE = dict(windowSize=1, norm="MinMax")


def test_ping(client):
    assert client.get("/ping").get_json() == {"status": "success", "message": "pong!"}


def test_there_is_no_swagger(client):
    assert client.get("/swagger.json").status_code == 404


def test_a_wrong_method_is_refused_in_the_same_form(client):
    response = client.get("/pixelchart/1")
    assert response.status_code == 405
    assert response.get_json()["status"] == "fail"


def test_patients_and_months(client):
    assert client.get("/patients").get_json() == {"patients": list(range(1, 9))}
    assert client.get("/patients/1").get_json() == {"available_months": [3, 4, 5]}


def expand(ranges, origin, step_minutes, window):
    """Start times of a person's sequences in one cell, from the [first, last] ranges of the response."""
    origin = datetime.datetime.fromisoformat(origin)
    steps = [step for first, last in ranges for step in range(first, last + 1, window)]
    return [(origin + datetime.timedelta(minutes=step * step_minutes)).strftime("%Y-%m-%d %H:%M:%S") for step in steps]


@pytest.mark.parametrize("attribute", ["heartrate", "steps"])
@pytest.mark.parametrize("patient_id", [1, 0])  # 0 means everyone
def test_pattern_explorer(client, attribute, patient_id):
    response = client.get(
        f"/patternexplorer/{patient_id}",
        query_string=dict(BASE, attribute=attribute, granularityLevel=3, seqLen=6, somShape=4, trainingIter=5),
    )
    assert response.status_code == 200
    data = response.get_json()
    assert {"message", "norm_values", "context_info", "patients_seq_ratio_list", "sequence_starts"} <= set(data)
    starts = data["sequence_starts"]
    assert starts["step_minutes"] == 60 and starts["window"] == 1
    assert 0 < len(starts["cells"]) <= 16
    cells = json.loads(data["message"])
    # the starts of every cell are as many as its sequences, of the requested people only
    for (row, col), count in ((cell[0], cell[4]) for cell in cells):
        people = starts["cells"][f"({row}, {col})"]
        assert patient_id == 0 or set(people) == {str(patient_id)}
        assert count == sum(len(expand(ranges, starts["origin"], 60, 1)) for ranges in people.values())
    for ratio in data["patients_seq_ratio_list"]:
        assert ratio["position"].startswith("(") and "np." not in ratio["position"]


@pytest.mark.parametrize("granularity_level, step_minutes", [(1, 1), (2, 15), (3, 60)])
def test_pixel_chart_frames_exactly_the_sequences_of_a_cell(client, granularity_level, step_minutes):
    query = dict(BASE, attribute="steps", granularityLevel=granularity_level, seqLen=6)
    explorer = client.get("/patternexplorer/0", query_string=dict(query, somShape=3, trainingIter=5)).get_json()
    starts = explorer["sequence_starts"]
    cell = max(starts["cells"].values(), key=lambda people: len(people.get("3", [])))
    in_march = [start for start in expand(cell["3"], starts["origin"], step_minutes, 1) if start.startswith("2024-03")]
    assert in_march

    response = client.post("/pixelchart/3", query_string=dict(query, month=3), json={"starts": in_march})
    data = response.get_json()
    framed = data["selected_x_y"]
    assert data["step_minutes"] == step_minutes and len(data["row_starts"]) == 31
    # every frame starts in the row of its day and the column of its time
    located = []
    for x, y in zip(framed["first_x"], framed["first_y"], strict=True):
        row_start = datetime.datetime.fromisoformat(data["row_starts"][y - 1])
        located.append((row_start + datetime.timedelta(minutes=(x - 1) * step_minutes)).strftime("%Y-%m-%d %H:%M:%S"))
    assert sorted(located) == sorted(in_march)


def test_pixel_chart_by_day_starts_every_row_on_a_monday(client):
    data = client.post(
        "/pixelchart/1",
        query_string=dict(BASE, attribute="steps", granularityLevel=4, seqLen=3, month=3),
        json={"starts": ["2024-03-01 00:00:00", "2024-03-11 00:00:00"]},
    ).get_json()
    assert data["step_minutes"] == 24 * 60
    assert len(data["row_starts"]) == len(data["not_selected"]["values"])
    assert all(datetime.date.fromisoformat(start[:10]).weekday() == 0 for start in data["row_starts"])
    # 1 March 2024 is the Friday of the first row, 11 March the Monday of the third
    assert sorted(zip(data["selected_x_y"]["first_y"], data["selected_x_y"]["first_x"], strict=True)) == [
        (1, 4),
        (3, 0),
    ]


@pytest.mark.parametrize("month, days", [(3, 31), (4, 30)])
def test_pixel_chart_has_one_row_and_one_weather_icon_per_day(client, month, days):
    response = client.post(
        "/pixelchart/1",
        query_string=dict(BASE, attribute="heartrate", granularityLevel=3, seqLen=6, month=month),
        json={"patterns": None},
    )
    assert response.status_code == 200
    data = response.get_json()
    assert len(data["y_text"]) == days
    assert len(data["weather_icons"]) == days
    assert data["x_text"] == [str(hour) for hour in range(24)]


def test_weather_icons_follow_the_rows_from_the_first_day_on(client):
    data = client.post(
        "/pixelchart/1",
        query_string=dict(BASE, attribute="heartrate", granularityLevel=3, seqLen=6, month=3),
        json={"patterns": None},
    ).get_json()
    weather = datasource.load("weather")
    noon = weather[weather["time_stamp"].dt.strftime("%m-%d %H:%M").isin(["03-01 12:00", "03-31 12:00"])]
    assert data["y_text"][0].endswith(" 1.")
    assert data["weather_icons"][0] == noon["weather_icon"].iloc[0]
    assert data["weather_icons"][-1] == noon["weather_icon"].iloc[-1]


def test_pixel_chart_by_day_shows_weeks(client):
    response = client.post(
        "/pixelchart/1",
        query_string=dict(BASE, attribute="steps", granularityLevel=4, seqLen=3, month=3),
        json={"patterns": None},
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["x_text"] == ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    assert data["weather_icons"] == []
    # every week has seven cells, also the first and the last one, which start or end within the week
    weeks = data["not_selected"]["values"]
    assert {len(week) for week in weeks} == {7}


@pytest.mark.parametrize("granularity_level, sequence_length", [(1, 6), (2, 6), (3, 6), (4, 3)])
def test_similar_patterns_for_every_granularity(client, granularity_level, sequence_length):
    response = client.post(
        "/similarpatterns/1",
        query_string=dict(
            BASE, attribute="steps", granularityLevel=granularity_level, seqLen=sequence_length, showTop=10
        ),
        json={"patterns": [100] * sequence_length},
    )
    assert response.status_code == 200
    assert len(json.loads(response.get_json()["message"])) == 10


@pytest.mark.parametrize(
    "pattern",
    [
        ["null"] * 6,  # a day without measurements, as the pixel chart sends it
        [100, 101, "null", 99, 98, 97],  # a gap
        [100, 101, None, 99, 98, 97],
        [100, 101, 102],  # cut off at the end of the data
        [[100] * 6],
    ],
)
def test_similar_patterns_refuse_incomplete_patterns(client, pattern):
    response = client.post(
        "/similarpatterns/1",
        query_string=dict(BASE, attribute="heartrate", granularityLevel=3, seqLen=6, showTop=10),
        json={"patterns": pattern},
    )
    assert response.status_code == 400
    assert response.get_json()["status"] == "fail"


def test_pixel_chart_sends_the_value_range_of_everyone(client):
    query = dict(BASE, attribute="heartrate", granularityLevel=3, seqLen=6, month=3)
    first = client.post("/pixelchart/1", query_string=query, json={"patterns": None}).get_json()
    other = client.post("/pixelchart/5", query_string=query, json={"patterns": None}).get_json()
    low, high = first["value_range"]
    assert 40 <= low < high <= 200
    assert other["value_range"] == first["value_range"]  # the same for every person


@pytest.mark.parametrize(
    "path, query",
    [
        ("/patternexplorer/1", dict(BASE, attribute="heartrate", granularityLevel=3, seqLen=6, somShape=4)),
        ("/patternexplorer/1", dict(BASE, attribute="pulse", granularityLevel=3, seqLen=6, somShape=4, trainingIter=5)),
        ("/patternexplorer/1", dict(BASE, attribute="steps", granularityLevel=9, seqLen=6, somShape=4, trainingIter=5)),
        ("/patternexplorer/1", dict(BASE, attribute="steps", granularityLevel=3, seqLen=0, somShape=4, trainingIter=5)),
        (
            "/patternexplorer/1",
            dict(BASE, attribute="steps", granularityLevel=3, seqLen=6, somShape=40, trainingIter=5),
        ),
        ("/patternexplorer/1", dict(attribute="steps", granularityLevel=3, seqLen=6, somShape=4, trainingIter=5)),
    ],
)
def test_invalid_parameters_are_refused(client, path, query):
    response = client.get(path, query_string=query)
    assert response.status_code == 400
    assert response.get_json()["status"] == "fail"


def test_unknown_people_and_months_are_refused(client):
    query = dict(BASE, attribute="steps", granularityLevel=3, seqLen=6)
    assert client.get("/patternexplorer/99", query_string=dict(query, somShape=4, trainingIter=5)).status_code == 404
    assert client.post("/pixelchart/1", query_string=dict(query, month=7), json={}).status_code == 400
    assert client.post("/pixelchart/0", query_string=dict(query, month=3), json={}).status_code == 400
    response = client.get("/patients/99")
    assert response.status_code == 404
    assert response.get_json() == {"status": "fail", "message": "there is no person 99"}
    assert client.get("/patients/0").status_code == 400


@pytest.mark.parametrize("path", ["/pixelchart/1", "/similarpatterns/1"])
@pytest.mark.parametrize("body", ["[1, 2]", '"text"', "5", "true", "{not json", "[" * 100_000])
def test_bodies_that_are_no_json_object_are_refused(client, path, body):
    query = dict(BASE, attribute="heartrate", granularityLevel=3, seqLen=6, month=3, showTop=5)
    response = client.post(path, query_string=query, data=body, content_type="application/json")
    assert response.status_code == 400
    assert response.get_json() == {"status": "fail", "message": "the body must be a JSON object"}


@pytest.mark.parametrize("starts", [5, "2024-03-05 08:00:00", [[1, 2]], [None]])
def test_pixel_chart_refuses_starts_that_are_no_list_of_time_stamps(client, starts):
    query = dict(BASE, attribute="heartrate", granularityLevel=3, seqLen=6, month=3)
    assert client.post("/pixelchart/1", query_string=query, json={"starts": starts}).status_code == 400


@pytest.mark.parametrize(
    "body",
    [
        '{"patterns": [1, 2, 3, 4, 5, 6], "start": {"patient_id": 1e400, "time_stamp": "2024-03-05 08:00:00"}}',
        '{"patterns": [' + "9" * 400 + ", 2, 3, 4, 5, 6]}",
    ],
)
def test_similar_patterns_refuse_numbers_beyond_any_range(client, body):
    query = dict(BASE, attribute="heartrate", granularityLevel=3, seqLen=6, showTop=5)
    response = client.post("/similarpatterns/1", query_string=query, data=body, content_type="application/json")
    assert response.status_code == 400


@pytest.mark.parametrize("window_size", [2, 3, 7])
def test_every_window_size_of_the_api_works(client, window_size):
    query = dict(attribute="heartrate", granularityLevel=3, seqLen=6, windowSize=window_size, norm="MinMax")
    explorer = client.get("/patternexplorer/0", query_string=dict(query, somShape=3, trainingIter=5))
    assert explorer.status_code == 200
    starts = explorer.get_json()["sequence_starts"]
    assert starts["window"] == window_size
    # all people start at the origin, so every sequence starts a multiple of the window size later
    ranges = [r for people in starts["cells"].values() for person in people.values() for r in person]
    assert ranges and all(first % window_size == 0 and (last - first) % window_size == 0 for first, last in ranges)

    similar = client.post("/similarpatterns/0", query_string=dict(query, showTop=5), json={"patterns": [70] * 6})
    assert similar.status_code == 200
    assert len(json.loads(similar.get_json()["message"])) == 5


def test_steps_have_gaps_where_the_device_was_not_worn(client):
    query = dict(BASE, granularityLevel=3, seqLen=6, month=3)
    charts = {
        attribute: client.post("/pixelchart/1", query_string=dict(query, attribute=attribute), json={}).get_json()
        for attribute in ("heartrate", "steps")
    }
    days = {
        attribute: [day for day, row in enumerate(chart["not_selected"]["values"]) if set(row) == {"null"}]
        for attribute, chart in charts.items()
    }
    assert days["heartrate"]  # the synthetic data has whole days without the device
    assert days["steps"] == days["heartrate"]


def test_similar_patterns_send_the_values_of_each_sequence_also_across_midnight(client):
    query = dict(BASE, attribute="heartrate", granularityLevel=3, seqLen=6)
    chart = client.post("/pixelchart/1", query_string=dict(query, month=3), json={}).get_json()
    row = chart["row_starts"].index("2024-03-05 00:00:00")
    days = chart["not_selected"]["values"]
    pattern = days[row][22:] + days[row + 1][:4]

    response = client.post(
        "/similarpatterns/1",
        query_string=dict(query, showTop=5),
        json={"patterns": pattern, "start": {"patient_id": 1, "time_stamp": "2024-03-05 22:00:00"}},
    )
    data = response.get_json()
    first = json.loads(data["message"])[0]
    assert first["time_stamp"] == "2024-03-05 22:00:00"
    assert [round(value) for value in first["sequence"]] == pattern
    assert len(first["complete_data"]) == 24  # the day of the start only
    assert sum(data["week_day_info"][0].values()) == pytest.approx(1)


@pytest.mark.parametrize(
    "attribute, granularity_level, start",
    [
        ("steps", 2, "2024-03-20 00:00:00"),  # a night of zeros: many sequences are just as close
        ("heartrate", 3, "2024-03-05 08:00:00"),  # the pixel chart sends rounded means
    ],
)
def test_the_selected_sequence_comes_first(client, attribute, granularity_level, start):
    query = dict(BASE, attribute=attribute, granularityLevel=granularity_level, seqLen=6)
    chart = client.post("/pixelchart/1", query_string=dict(query, month=3), json={}).get_json()
    row = chart["row_starts"].index(start[:10] + " 00:00:00")
    column = chart["x_text"].index("0") + (int(start[11:13]) * 60 + int(start[14:16])) // chart["step_minutes"]
    pattern = chart["not_selected"]["values"][row][column : column + 6]

    response = client.post(
        "/similarpatterns/1",
        query_string=dict(query, showTop=10),
        json={"patterns": pattern, "start": {"patient_id": 1, "time_stamp": start}},
    )
    first = json.loads(response.get_json()["message"])[0]
    assert (first["patient_id"], first["time_stamp"]) == (1, start)
