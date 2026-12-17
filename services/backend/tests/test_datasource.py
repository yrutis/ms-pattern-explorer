import pandas as pd
import pytest

from src.controller import datasource


def test_people_months_and_year_of_the_mock_data():
    assert datasource.patient_ids() == list(range(1, 9))
    assert datasource.available_months(1) == [3, 4, 5]
    assert datasource.data_year() == 2024


def test_load_filters_by_person_and_time():
    day = datasource.load("heartrate", patient_id=2, start="2024-04-01", end="2024-04-02")
    assert set(day["patient_id"]) == {2}
    assert len(day) == 24 * 60
    assert day["time_stamp"].min() == pd.Timestamp("2024-04-01 00:00")
    assert day["time_stamp"].max() == pd.Timestamp("2024-04-01 23:59")


def test_load_without_person_returns_everyone():
    day = datasource.load("steps", start="2024-04-01", end="2024-04-02")
    assert sorted(day["patient_id"].unique()) == list(range(1, 9))


def test_weather_has_no_person():
    day = datasource.load("weather", patient_id=3, start="2024-04-01", end="2024-04-02")
    assert len(day) == 24


def test_month_range_uses_the_year_of_the_data():
    assert datasource.month_range(4) == (pd.Timestamp("2024-04-01"), pd.Timestamp("2024-05-01"))


def test_unknown_table_is_refused():
    with pytest.raises(ValueError):
        datasource.load("patients")


def test_unknown_source_is_refused(monkeypatch):
    monkeypatch.setenv("DATA_SOURCE", "excel")
    with pytest.raises(RuntimeError, match="DATA_SOURCE"):
        datasource.load("heartrate")


def test_postgres_needs_a_database_url(monkeypatch):
    monkeypatch.setenv("DATA_SOURCE", "postgres")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    datasource._engine.cache_clear()
    try:
        with pytest.raises(RuntimeError, match="DATABASE_URL"):
            datasource.load("heartrate", patient_id=1)
    finally:
        datasource._engine.cache_clear()


@pytest.mark.parametrize(
    "url", ["postgresql://user:secret@localhost:5432/db", "postgresql+psycopg2://user:secret@localhost:5432/db"]
)
def test_postgres_urls_use_the_installed_driver(monkeypatch, url):
    # creating the engine connects to nothing yet, so no database is needed
    monkeypatch.setenv("DATABASE_URL", url)
    datasource._engine.cache_clear()
    try:
        assert datasource._engine().dialect.driver == "psycopg2"
    finally:
        datasource._engine.cache_clear()
