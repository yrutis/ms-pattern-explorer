"""Search for the sequences closest to a pattern, by Euclidean distance."""

import numpy as np
import pandas as pd

from src.controller.heartrate import HeartrateController
from src.controller.steps import StepsController
from src.preprocessing.similarpatterns_preprocessor import SimilarPatternsPreprocessor


class SimilarPatternFinder(object):
    """Finds the sequences closest to an input pattern and collects their day or week for the frontend."""

    def __init__(self, input_pattern, similar_pattern_preprocessor: SimilarPatternsPreprocessor, config):
        self.input_pattern = input_pattern
        self.sequences = similar_pattern_preprocessor.get_sequences()
        self.reverse_lookup = similar_pattern_preprocessor.get_reverse_lookup()
        self.config = config
        self.show_top = self.config.preprocessing.show_top
        self.df = similar_pattern_preprocessor.get_df()
        self.sequences_info = None

    def get_sequences_info(self):
        """The result of the search: one row per sequence, with its start, distance, values and day or week."""
        return self.sequences_info

    def find_most_similar_patterns(self, start=None):
        """Find the ``show_top`` sequences closest to the input pattern, by Euclidean distance.

        :param start: (person, time stamp) where the input sequence starts; it comes first, as the input
        """
        eucl_distance = np.linalg.norm(self.input_pattern - self.sequences, axis=1)

        # by distance; equal distances keep the order of the sequences, so results are reproducible.
        # Sequences with gaps have the distance NaN and come last.
        order = np.argsort(eucl_distance, kind="stable")

        if start is not None:
            person, stamp = start
            first_rows = self.reverse_lookup[:, 0]
            is_input = (self.df["patient_id"].to_numpy()[first_rows] == person) & (
                self.df["time_stamp"].to_numpy()[first_rows] == stamp.to_datetime64()
            )
            own = np.flatnonzero(is_input)
            if own.size:
                order = np.concatenate([own[:1], order[order != own[0]]])

        top = order[: self.show_top]
        eucl_distance = eucl_distance[top]

        # get the start info for each sequence
        sequences_info = self.df.iloc[self.reverse_lookup[top, 0]]

        # add the distance as column
        sequences_info["distance"] = eucl_distance

        # the values of the sequence itself, which may reach into the next day or week, unlike the ones below
        sequences_info["sequence"] = [[None if np.isnan(v) else float(v) for v in s] for s in self.sequences[top]]

        # get the full day for each time stamp

        if self.config.preprocessing.granularity_level != "D":
            sequences_info["complete_data"] = sequences_info.apply(self.get_complete_day, axis=1)

            sequences_info["pattern_start"] = sequences_info.apply(self.get_start_position, axis=1)
            sequences_info["pattern_end"] = sequences_info.apply(self.get_end_position, axis=1)

        else:
            sequences_info["complete_data"] = sequences_info.apply(self.get_complete_week, axis=1)
            sequences_info["pattern_start"] = sequences_info["time_stamp"].dt.day_of_week
            sequences_info["pattern_end"] = sequences_info["pattern_start"] + self.config.preprocessing.seq_len - 1
            sequences_info.loc[(sequences_info["pattern_end"] >= 7), "pattern_end"] = 6

        # for json response
        self.sequences_info = sequences_info

    def get_complete_week(self, row):
        """Values of the week, Monday to Sunday, in which the sequence of a result row starts."""
        current_day_in_week = row.loc["time_stamp"].day_of_week

        # enddate is next day
        start_date = row.loc["time_stamp"] - pd.DateOffset(current_day_in_week)
        end_date = row.loc["time_stamp"] + pd.DateOffset(
            7 - current_day_in_week
        )  # 7 because week is range 0-6 including 6 but excluding 7
        start_date = {"year": start_date.year, "month": start_date.month, "day": start_date.day}
        end_date = {"year": end_date.year, "month": end_date.month, "day": end_date.day}
        self.config.patient_id = row.loc["patient_id"]

        if self.config.preprocessing.attribute == "heartrate":
            attribute = HeartrateController.get_heartrate_by_date(
                config=self.config, start_date=start_date, end_date=end_date
            )

        elif self.config.preprocessing.attribute == "steps":
            attribute = StepsController.get_steps_by_date(config=self.config, start_date=start_date, end_date=end_date)

        else:
            raise NotImplementedError("choose either steps or heartrate as attribute")
        return attribute["values"].values.tolist()

    def get_complete_day(self, row):
        """Values of the day on which the sequence of a result row starts."""
        start_date = {
            "year": row.loc["time_stamp"].year,
            "month": row.loc["time_stamp"].month,
            "day": row.loc["time_stamp"].day,
        }

        # enddate is next day
        date_offset_one = row.loc["time_stamp"] + pd.DateOffset(1)
        end_date = {"year": date_offset_one.year, "month": date_offset_one.month, "day": date_offset_one.day}
        self.config.patient_id = row.loc["patient_id"]

        if self.config.preprocessing.attribute == "heartrate":
            attribute = HeartrateController.get_heartrate_by_date(
                config=self.config, start_date=start_date, end_date=end_date
            )

        elif self.config.preprocessing.attribute == "steps":
            attribute = StepsController.get_steps_by_date(config=self.config, start_date=start_date, end_date=end_date)

        else:
            raise NotImplementedError("choose either steps or heartrate as attribute")
        # assert 1 day (1440)
        return attribute["values"].values.tolist()

    def get_start_position(self, row):
        """Time step of the day at which the sequence of a result row starts."""
        gran_map = {
            "1min": 1,
            "15min": 15,
            "h": 60,
        }

        return (
            row.loc["time_stamp"].hour * 60 / gran_map[self.config.preprocessing.granularity_level]
            + row.loc["time_stamp"].minute / gran_map[self.config.preprocessing.granularity_level]
        )

    def get_end_position(self, row):
        """Time step of the day at which the sequence of a result row ends, at most the last step of the day."""
        gran_map = {
            "1min": 1,
            "15min": 15,
            "h": 60,
        }

        return (
            min(
                (row["pattern_start"] + self.config.preprocessing.seq_len),
                (24 * (60 / gran_map[self.config.preprocessing.granularity_level])),
            )
            - 1
        )
