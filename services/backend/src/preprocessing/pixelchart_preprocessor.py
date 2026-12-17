"""Layout of the pixel chart: rows, columns, labels and selected cells."""

import calendar
import datetime
from calendar import monthrange

import pandas as pd

from src.controller import datasource
from src.controller.heartrate import HeartrateController
from src.controller.steps import StepsController
from src.preprocessing.abstract_preprocessor import AbstractPreprocessor


class PixelChartPreprocessor(AbstractPreprocessor):
    """Arranges the aggregated values of one person as the grid of the pixel chart.

    Below the granularity of days, the grid covers one month: one row per day and one column per time step. At the
    granularity of days, it covers all data: one row per week, Monday to Sunday, and one column per weekday.
    """

    def __init__(self, config, starts=None):
        """Load the aggregated heart rate or steps of the request.

        :param config: configuration of the request
        :param starts: start times ("YYYY-MM-DD HH:MM:SS") of the sequences to frame, e.g. those of a cell
            of the Pattern Explorer or a similar pattern
        """
        super().__init__(config)
        self.complete_data = self.__get_data()
        self.df = self.complete_data["values"]
        self.starts = starts
        self.values = None
        self.selected_x_y = "null"
        # time of the first cell of every row, and the time between two cells of a row
        self.row_starts = None
        self.step_minutes = None

    def __set_labels(self):
        """Set the labels of the rows and columns, and the time stamps as text, as the starts come."""
        self.y_text = self.get_y_text()
        self.x_text = self.get_x_text()
        self.complete_data["time_stamp"] = self.complete_data.time_stamp.dt.strftime("%Y-%m-%d %H:%M:%S")

    def get_y_text(self):
        """Row labels: the days of the month, e.g. "Mon the 1.", or the ISO weeks, e.g. "Week 10"."""
        if self.config.preprocessing.granularity_level != "D":
            year = datasource.data_year()
            month = self.config.preprocessing.month
            min_day = 1
            num_days = calendar.monthrange(year, month)[1]

            all_days = []

            for i in range(min_day, num_days + 1):
                weekday_map = {
                    0: "Mon",
                    1: "Tue",
                    2: "Wed",
                    3: "Thu",
                    4: "Fri",
                    5: "Sat",
                    6: "Sun",
                }

                current_day = calendar.weekday(year, month, i)
                y_tick = "{} the {}.".format(weekday_map[current_day], i)
                all_days.append(y_tick)

            return all_days
        else:
            mondays = self.complete_data["monday"].drop_duplicates()
            return ("Week " + mondays.dt.isocalendar().week.astype(str)).tolist()

    def get_x_text(self):
        """Column labels: the hours 0 to 23, or the weekdays."""
        if self.config.preprocessing.granularity_level != "D":
            time_list = [str(d) for d in range(0, 24)]
            return time_list
        else:
            x = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            return x

    def __handle_nans(self):
        """Replace missing values with "null", which the frontend draws as an empty cell."""
        self.complete_data["values"] = self.complete_data["values"].fillna("null")

    def __map_granularity_to_minutes(self):
        """Length of one time step in minutes, below the granularity of days."""
        gran_map = {
            "1min": 1,
            "15min": 15,
            "h": 60,
        }
        return gran_map[self.config.preprocessing.granularity_level]

    def __set_day_and_time(self):
        """Set the row (``y``) and the column (``x``) of every value in the grid."""
        if self.config.preprocessing.granularity_level == "D":
            # the rows are the weeks in their order, also across the turn of a year: numbered by their Monday
            stamps = self.complete_data["time_stamp"]
            self.complete_data["monday"] = stamps.dt.floor("D") - pd.to_timedelta(stamps.dt.day_of_week, unit="D")
            self.complete_data["y"] = self.complete_data["monday"].rank(method="dense").astype(int)
            self.complete_data["x"] = stamps.dt.day_of_week
        else:
            self.complete_data["y"] = self.complete_data["time_stamp"].dt.day
            self.complete_data["x"] = self.complete_data.index % ((60 // self.__map_granularity_to_minutes()) * 24)
            self.complete_data["x"] = self.complete_data["x"] + 1

    def run_preprocessing(self):
        """Build the grid; below the granularity of days, time steps without a value become empty cells."""
        # set day and time that serve as x and y in the plot
        self.__set_day_and_time()

        self.complete_data["values"] = self.complete_data["values"].round().astype("Int64").astype(object)

        self.__handle_nans()

        if self.config.preprocessing.granularity_level != "D":
            num_days = monthrange(datasource.data_year(), self.config.preprocessing.month)[1]
            granularity_in_minutes = self.__map_granularity_to_minutes()

            all_time_stamps = [
                (
                    datetime.datetime(datasource.data_year(), self.config.preprocessing.month, 1, 0, 0, 0)
                    + datetime.timedelta(minutes=granularity_in_minutes * x)
                )
                for x in range(24 * (60 // granularity_in_minutes) * num_days)
            ]
            all_time_stamps_df = pd.DataFrame(all_time_stamps, columns=["time_stamp"])
            self.complete_data = self.complete_data.merge(all_time_stamps_df, on="time_stamp", how="right")

            # time stamps without a measurement become empty cells
            self.complete_data["values"] = self.complete_data["values"].fillna("null")

            # sort by timestamp in ascending order to calculate x
            self.complete_data = self.complete_data.sort_values(by=["time_stamp"]).reset_index(drop=True)

            self.complete_data["y"] = self.complete_data["time_stamp"].dt.day
            self.complete_data["x"] = self.complete_data.index % ((60 // self.__map_granularity_to_minutes()) * 24)
            self.complete_data["x"] = self.complete_data["x"] + 1

            self.values = (
                self.complete_data.groupby(self.complete_data.time_stamp.dt.floor("D"))["values"]
                .apply(list)
                .values.tolist()
            )
            self.row_starts = [
                stamp.strftime("%Y-%m-%d %H:%M:%S")
                for stamp in all_time_stamps_df["time_stamp"][:: len(self.values[0])]
            ]
            self.step_minutes = granularity_in_minutes

        else:
            self.values = self.complete_data.groupby("monday")["values"].apply(list).values.tolist()
            if len(self.values[0]) != 7:
                fill = ["null"] * (7 - len(self.values[0]))
                self.values[0] = fill + self.values[0]
            if len(self.values[-1]) != 7:
                fill = ["null"] * (7 - len(self.values[-1]))
                self.values[-1] = self.values[-1] + fill

            # every row is a week from Monday on
            self.row_starts = self.complete_data["monday"].drop_duplicates().dt.strftime("%Y-%m-%d %H:%M:%S").tolist()
            self.step_minutes = 24 * 60

        self.__set_labels()

        if self.starts:
            self.__locate_starts()

    def __locate_starts(self):
        """Find the cells in which the selected sequences start; the frontend frames each sequence from there.

        Sequences that start outside the chart, e.g. in another month, are left out.
        """
        selected = self.complete_data[self.complete_data["time_stamp"].isin(set(self.starts))]
        first_x = selected["x"].astype(int).tolist()
        first_y = selected["y"].astype(int).tolist()
        self.selected_x_y = {"first_x": first_x, "first_y": first_y}

    def __get_data(self):
        """Aggregated heart rate or steps: of the month of the request below the granularity of days, else all."""
        if self.config.preprocessing.attribute == "heartrate":
            if self.config.preprocessing.granularity_level == "D":
                return HeartrateController.get_heartrate(config=self.config)
            elif self.config.preprocessing.granularity_level in ["1min", "15min", "h"]:
                return HeartrateController.get_heartrate_by_patient_and_month(
                    config=self.config,
                )
            else:
                raise NotImplementedError("the granularity level must be 1min, 15min, h or D")
        elif self.config.preprocessing.attribute == "steps":
            if self.config.preprocessing.granularity_level == "D":
                return StepsController.get_steps(config=self.config)
            elif self.config.preprocessing.granularity_level in ["1min", "15min", "h"]:
                return StepsController.get_steps_by_patient_and_month(self.config)
            else:
                raise NotImplementedError("the granularity level must be 1min, 15min, h or D")
        else:
            raise NotImplementedError("choose either heartrate or steps as attribute")
