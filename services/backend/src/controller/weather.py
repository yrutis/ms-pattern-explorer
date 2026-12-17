"""Weather of the days of a month, for the icons beside the pixel chart."""

import calendar

import pandas as pd

from src.controller import datasource


class WeatherController(object):
    """Weather at noon of the days of a month."""

    @staticmethod
    def get_weather_by_month(config):
        """Weather of the month of the request between 12:00 and 12:15, one row per time stamp."""
        start, end = datasource.month_range(config.preprocessing.month)
        df = datasource.load("weather", start=start, end=end)

        if df.empty:
            return df

        # one value per day, the one at noon
        index = pd.DatetimeIndex(df["time_stamp"])
        df = df.iloc[index.indexer_between_time("12:00", "12:15")]

        # in case of multiple values for a timestamp keep the first
        df = df.drop_duplicates(subset="time_stamp", keep="first")

        return df

    @staticmethod
    def icons_by_day(config):
        """Weather icon at noon of every day of the month, from the 1st on; None where there is no weather."""
        df = WeatherController.get_weather_by_month(config)
        days = calendar.monthrange(datasource.data_year(), config.preprocessing.month)[1]
        if df.empty:
            return [None] * days
        icon_of_day = dict(zip(pd.to_datetime(df["time_stamp"]).dt.day, df["weather_icon"], strict=True))
        return [icon_of_day.get(day) for day in range(1, days + 1)]
