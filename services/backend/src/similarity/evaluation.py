"""Statistics of the similar sequences: parts of the day and weekdays."""

import pandas as pd

from src.part_of_day import part_of_day_shares


class SimilarPatternEvalModel(object):
    """Statistics of the result of the similar-pattern search."""

    @staticmethod
    def compute_part_of_day(data):
        """Share of the similar sequences that start in each part of the day."""
        return [part_of_day_shares(data["time_stamp"])]

    @staticmethod
    def get_weekday_info(data):
        """Share of the similar sequences that start on each weekday."""
        # get the weekdays for left join later
        weekdays_df = pd.DataFrame([0, 1, 2, 3, 4, 5, 6], columns=["weekday"])

        # get the corresponding weekday
        data.loc[:, "weekday"] = data.loc[:, "time_stamp"].dt.day_of_week

        # get the dist of the week days for the current position
        weekdays_dist_df = data.groupby("weekday").size().reset_index(name="counts")

        # check if a day is missing and fill with 0s
        weekdays_dist_df = weekdays_dist_df.merge(weekdays_df, on="weekday", how="right")
        weekdays_dist_df["counts"] = weekdays_dist_df["counts"].fillna(0)

        # sort according to weekday and reset index
        weekdays_dist_df = weekdays_dist_df.sort_values(by=["weekday"]).reset_index(drop=True)

        # transpose df to get one column per weekday
        current_df = weekdays_dist_df.T.iloc[1:, :]
        current_df = current_df.rename(columns={0: "Mon", 1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri", 5: "Sat", 6: "Sun"})
        current_df = current_df / len(data)

        return current_df.to_dict(orient="records")
