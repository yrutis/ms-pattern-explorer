"""The four parts of the day used in the statistics of the views."""

import numpy as np
import pandas as pd

PARTS_OF_DAY = ("morning", "afternoon", "evening", "night")


def part_of_day(time_stamps):
    """Label time stamps with their part of the day.

    morning 03:00 to 08:59, afternoon 09:00 to 14:59, evening 15:00 to 20:59,
    night 21:00 to 02:59.

    :param time_stamps: anything pandas can read as datetimes
    :return: NumPy array of labels from PARTS_OF_DAY
    """
    hours = pd.DatetimeIndex(pd.to_datetime(time_stamps)).hour
    return np.select(
        [(hours >= 3) & (hours < 9), (hours >= 9) & (hours < 15), (hours >= 15) & (hours < 21)],
        ["morning", "afternoon", "evening"],
        default="night",
    )


def part_of_day_shares(time_stamps):
    """Share of the time stamps in each part of the day, as a dict over PARTS_OF_DAY."""
    labels = pd.Series(part_of_day(time_stamps))
    shares = labels.value_counts(normalize=True)
    return {part: float(shares.get(part, 0.0)) for part in PARTS_OF_DAY}
