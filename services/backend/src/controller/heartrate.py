"""Heart rate, aggregated to the granularity of a request by its mean."""

import pandas as pd

from src.controller import datasource


def person(config):
    """The person a request is about, or None for everyone (patient_id 0)."""
    return None if int(config.patient_id) == 0 else int(config.patient_id)


def day(date):
    """A time stamp from a dict with the keys year, month and day."""
    return pd.Timestamp(year=int(date["year"]), month=int(date["month"]), day=int(date["day"]))


def on_regular_steps(df, frequency):
    """One row per person and time step, from their first step to their last; NaN where a step had no row.

    The sequences of the views are runs of consecutive rows: a missing row would join the values on both sides
    of it, so it becomes a gap, like a row with NULL.
    """
    parts = []
    for person, rows in df.groupby("patient_id", sort=False):
        stamps = pd.date_range(rows["time_stamp"].iloc[0], rows["time_stamp"].iloc[-1], freq=frequency)
        if len(stamps) == len(rows):
            parts.append(rows)
        else:
            values = rows.set_index("time_stamp")["values"].reindex(stamps).to_numpy()
            parts.append(pd.DataFrame({"patient_id": person, "time_stamp": stamps, "values": values}))
    return pd.concat(parts, ignore_index=True) if parts else df


class HeartrateController(object):
    """Heart rate of one person or of everyone, as the mean per time step of the granularity."""

    @staticmethod
    def summarize_to_gran_level(df, config):
        """Mean heart rate per person and time step, one row for every step (see :func:`on_regular_steps`)."""
        # group by patient id and granularity level so e.g. 15 values of 1 patient --> 1 value
        df = df.groupby(["patient_id", df.time_stamp.dt.floor(config.preprocessing.granularity_level)])["value"].mean()

        df = pd.DataFrame(
            {
                "patient_id": df.index.get_level_values(0),
                "time_stamp": df.index.get_level_values(1),
                "values": df.values,
            }
        )

        return on_regular_steps(df, config.preprocessing.granularity_level)

    @staticmethod
    def get_heartrate(config):
        """Aggregated heart rate of the whole period."""
        df = datasource.load("heartrate", patient_id=person(config))
        df = HeartrateController.summarize_to_gran_level(df=df, config=config)
        return df

    @staticmethod
    def get_heartrate_by_date(config, start_date, end_date):
        """Aggregated heart rate from ``start_date`` up to, but excluding, ``end_date``."""
        df = datasource.load("heartrate", patient_id=person(config), start=day(start_date), end=day(end_date))
        if df.empty:
            return df
        df = HeartrateController.summarize_to_gran_level(df=df, config=config)
        return df

    @staticmethod
    def get_heartrate_by_patient_and_month(config):
        """Aggregated heart rate of the month of the request."""
        start, end = datasource.month_range(config.preprocessing.month)
        df = datasource.load("heartrate", patient_id=person(config), start=start, end=end)
        if df.empty:
            return df
        df = HeartrateController.summarize_to_gran_level(df=df, config=config)
        return df
