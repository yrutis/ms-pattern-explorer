"""Steps, aggregated to the granularity of a request by their sum."""

import pandas as pd

from src.controller import datasource
from src.controller.heartrate import day, on_regular_steps, person


class StepsController(object):
    """Steps of one person or of everyone, as the sum per time step of the granularity."""

    @staticmethod
    def summarize_to_gran_level(df, config):
        """Sum of the steps per person and time step, one row for every step (see :func:`on_regular_steps`).

        A time step without any value is a gap (NaN), not 0 steps, like for the heart rate.
        """
        df = df.groupby(["patient_id", df.time_stamp.dt.floor(config.preprocessing.granularity_level)])["value"].sum(
            min_count=1
        )

        df = pd.DataFrame(
            {
                "patient_id": df.index.get_level_values(0),
                "time_stamp": df.index.get_level_values(1),
                "values": df.values,
            }
        )
        return on_regular_steps(df, config.preprocessing.granularity_level)

    @staticmethod
    def get_steps(config):
        """Aggregated steps of the whole period."""
        df = datasource.load("steps", patient_id=person(config))
        df = StepsController.summarize_to_gran_level(df=df, config=config)
        return df

    @staticmethod
    def get_steps_by_date(config, start_date, end_date):
        """Aggregated steps from ``start_date`` up to, but excluding, ``end_date``."""
        df = datasource.load("steps", patient_id=person(config), start=day(start_date), end=day(end_date))
        if df.empty:
            return df
        df = StepsController.summarize_to_gran_level(df=df, config=config)
        return df

    @staticmethod
    def get_steps_by_patient_and_month(config):
        """Aggregated steps of the month of the request."""
        start, end = datasource.month_range(config.preprocessing.month)
        df = datasource.load("steps", patient_id=person(config), start=start, end=end)
        if df.empty:
            return df
        df = StepsController.summarize_to_gran_level(df=df, config=config)
        return df
