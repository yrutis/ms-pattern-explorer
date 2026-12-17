"""Where the backend reads heart rate, steps and weather from.

Set ``DATA_SOURCE`` to choose:

- ``mock`` (default): synthetic data from ``src.mock.generator``, created in
  memory on first use. No database needed.
- ``postgres``: the tables ``heartrate``, ``steps`` and ``weather`` in the
  database given by ``DATABASE_URL``, for example
  ``postgresql://user:password@localhost:5432/ms_pattern_explorer``.
  See ``docs/data-format.md`` for the columns.

All reads go through :func:`load`, so the controllers do not know which source
is active.
"""

import os
from functools import lru_cache

import pandas as pd

TABLES = ("heartrate", "steps", "weather")


def source_name():
    """The data source named by ``DATA_SOURCE``; ``mock`` if it is not set."""
    return os.environ.get("DATA_SOURCE", "mock").strip().lower()


@lru_cache(maxsize=1)
def _mock_tables():
    """The synthetic tables, generated once per process."""
    from src.mock.generator import generate

    return generate()


@lru_cache(maxsize=1)
def _engine():
    """SQLAlchemy engine for the database in ``DATABASE_URL``."""
    from sqlalchemy import create_engine, make_url

    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATA_SOURCE=postgres needs DATABASE_URL, "
            "e.g. postgresql://user:password@localhost:5432/ms_pattern_explorer"
        )
    url = make_url(url)
    # SQLAlchemy 2.1 reads postgresql:// as psycopg 3; the installed driver is psycopg2
    if url.drivername == "postgresql":
        url = url.set(drivername="postgresql+psycopg2")
    return create_engine(url)


def _check_source():
    """Raise an error if ``DATA_SOURCE`` names an unknown source."""
    if source_name() not in ("mock", "postgres"):
        raise RuntimeError(f"unknown DATA_SOURCE {source_name()!r}, use 'mock' or 'postgres'")


def load(table, patient_id=None, start=None, end=None):
    """Rows of one table, optionally for one person and a time window.

    :param table: ``heartrate``, ``steps`` or ``weather``
    :param patient_id: only rows of this person; ``None`` for everyone
        (ignored for ``weather``, which has no person)
    :param start: first time stamp to include
    :param end: first time stamp to exclude
    :return: DataFrame with the table's columns and ``time_stamp`` as datetime
    """
    if table not in TABLES:
        raise ValueError(f"unknown table {table!r}")
    _check_source()
    with_person = patient_id is not None and table != "weather"

    if source_name() == "mock":
        df = _mock_tables()[table]
        mask = pd.Series(True, index=df.index)
        if with_person:
            mask &= df["patient_id"] == int(patient_id)
        if start is not None:
            mask &= df["time_stamp"] >= pd.Timestamp(start)
        if end is not None:
            mask &= df["time_stamp"] < pd.Timestamp(end)
        return df.loc[mask].reset_index(drop=True).copy()

    from sqlalchemy import text

    conditions, params = [], {}
    if with_person:
        conditions.append("patient_id = :patient_id")
        params["patient_id"] = int(patient_id)
    if start is not None:
        conditions.append("time_stamp >= :start")
        params["start"] = pd.Timestamp(start).to_pydatetime()
    if end is not None:
        conditions.append("time_stamp < :end")
        params["end"] = pd.Timestamp(end).to_pydatetime()
    sql = f"SELECT * FROM {table}"  # table is one of TABLES, checked above
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    with _engine().connect() as connection:
        return pd.read_sql(text(sql), connection, params=params, parse_dates=["time_stamp"])


def patient_ids():
    """IDs of all people with heart rate data, sorted."""
    _check_source()
    if source_name() == "mock":
        return sorted(int(i) for i in _mock_tables()["heartrate"]["patient_id"].unique())
    from sqlalchemy import text

    with _engine().connect() as connection:
        rows = connection.execute(text("SELECT DISTINCT patient_id FROM heartrate ORDER BY patient_id"))
        return [int(row[0]) for row in rows]


def available_months(patient_id):
    """Months (1 to 12) in which a person has heart rate data, sorted."""
    _check_source()
    if source_name() == "mock":
        df = load("heartrate", patient_id=patient_id)
        return sorted(int(m) for m in df["time_stamp"].dt.month.unique())
    from sqlalchemy import text

    sql = text(
        "SELECT DISTINCT CAST(EXTRACT(MONTH FROM time_stamp) AS INTEGER) AS month "
        "FROM heartrate WHERE patient_id = :patient_id ORDER BY month"
    )
    with _engine().connect() as connection:
        return [int(row[0]) for row in connection.execute(sql, {"patient_id": int(patient_id)})]


@lru_cache(maxsize=1)
def data_year():
    """The calendar year of the data.

    The views select data by month only, so all data has to lie within one
    calendar year. This is the year of the earliest heart rate measurement.
    """
    _check_source()
    if source_name() == "mock":
        return int(_mock_tables()["heartrate"]["time_stamp"].min().year)
    from sqlalchemy import text

    with _engine().connect() as connection:
        first = connection.execute(text("SELECT MIN(time_stamp) FROM heartrate")).scalar()
    if first is None:
        raise RuntimeError("the heartrate table is empty")
    return int(pd.Timestamp(first).year)


def month_range(month):
    """First time stamp of a month and of the following month, in the data year."""
    start = pd.Timestamp(year=data_year(), month=int(month), day=1)
    return start, start + pd.offsets.MonthBegin(1)
