"""Assignment of the sequences to the cells of a trained SOM, and statistics per cell."""

import numpy as np
import pandas as pd

from src.part_of_day import part_of_day
from src.preprocessing.som_preprocessor import SOMPreprocessor
from src.som.training import TrainSom

# sequences per block when finding the closest cells, which bounds the memory to some megabytes
BLOCK_SIZE = 50_000

# length of one time step of each granularity, in minutes
STEP_MINUTES = {"1min": 1, "15min": 15, "h": 60, "D": 24 * 60}


def closest_cells(weights, data):
    """Flat index (row * columns + column) of the cell closest to every sequence.

    The cells are those of MiniSom's ``winner``, found for all sequences at once
    instead of one by one, with the same squared Euclidean distances that MiniSom
    uses for its own computations on many sequences.

    :param weights: weights of the SOM, shape (rows, columns, sequence length)
    :param data: sequences, shape (number of sequences, sequence length)
    """
    cells = weights.reshape(-1, weights.shape[-1])
    cells_squared = (cells**2).sum(axis=1)
    closest = np.empty(len(data), dtype=np.int64)
    for start in range(0, len(data), BLOCK_SIZE):
        block = data[start : start + BLOCK_SIZE]
        distances = (block**2).sum(axis=1)[:, None] - 2 * block @ cells.T + cells_squared[None, :]
        closest[start : start + BLOCK_SIZE] = distances.argmin(axis=1)
    return closest


def group_by_cell(closest, columns):
    """The sequences of every cell, keyed by (row, column).

    Like MiniSom's ``win_map``: only cells with sequences, in the order in which
    their first sequence occurs, each with its sequences in their original order.
    """
    order = np.argsort(closest, kind="stable")
    cells, first = np.unique(closest[order], return_index=True)
    groups = sorted(zip(cells, np.split(order, first[1:]), strict=True), key=lambda group: group[1][0])
    return {(int(cell) // columns, int(cell) % columns): sequences for cell, sequences in groups}


def ranges(values, step):
    """Sorted integers as [first, last] pairs of runs in which each value is ``step`` above the one before."""
    values = np.sort(values)
    breaks = np.flatnonzero(np.diff(values) != step)
    firsts = values[np.r_[0, breaks + 1]]
    lasts = values[np.r_[breaks, len(values) - 1]]
    return np.column_stack([firsts, lasts]).tolist()


class EvalModel(object):
    """Assigns every sequence to the closest cell of the trained SOM and computes the statistics of each cell."""

    def __init__(self, config, preprocessor: SOMPreprocessor, trainer: TrainSom):
        self.config = config
        self.X_normalized = preprocessor.X_normalized
        self.reverse_lookup = preprocessor.reverse_lookup
        self.df = preprocessor.df
        self.sequences_patient_len = preprocessor.sequences_patient_len

        # indices of the sequences of every cell, into X_normalized and reverse_lookup
        weights = trainer.som.get_weights()
        self.cells = group_by_cell(closest_cells(weights, self.X_normalized), columns=weights.shape[1])

        self.context_info = pd.DataFrame()
        self.patients_seq_ratio_list = []

    def __compute_part_of_day(self, win_map_context_info, position):
        """Add the shares of the parts of the day in which the sequences of a cell start."""
        shares = pd.Series(part_of_day(win_map_context_info["time_stamp"])).value_counts(normalize=True).round(2)
        current_df = pd.DataFrame([shares.to_dict()])
        current_df["position"] = f"{position[0]}, {position[1]}"
        self.context_info = pd.concat([self.context_info, current_df])

    def __compute_patient_ratio(self, win_map_context_info, position):
        """For everyone (person 0), add the three people with the largest share of their sequences in a cell."""
        if self.config.patient_id == 0:
            all_amnt_of_seq = []
            patients_in_current_pos = win_map_context_info["patient_id"].unique()
            for patient in patients_in_current_pos:
                # get the ratio of how many sequences of the current patient is in this position
                # vs all sequences of this patient
                amnt_of_seq = (
                    win_map_context_info[win_map_context_info["patient_id"] == patient].shape[0]
                    / self.sequences_patient_len[patient]
                )
                all_amnt_of_seq.append(amnt_of_seq)

            patients_seq_len_df = pd.DataFrame({"seq_dist": all_amnt_of_seq, "id": patients_in_current_pos})
            # equal shares keep the order in which the people occur in the cell
            patients_seq_len_df = patients_seq_len_df.sort_values(
                "seq_dist", ascending=False, kind="stable"
            ).reset_index(drop=True)
            patients_seq_len_df = patients_seq_len_df.iloc[0:3]

            # round to 2 decimals
            patients_seq_len_df["seq_dist"] = patients_seq_len_df["seq_dist"].round(2)

            patients_seq_ratio = patients_seq_len_df.to_dict("records")
            patients_seq_ratio = {"patient_" + str(key + 1): item for key, item in enumerate(patients_seq_ratio)}

            patients_seq_ratio["position"] = str(position)
            self.patients_seq_ratio_list.append(patients_seq_ratio)

    def compute_stats_of_day(self):
        """Statistics below the granularity of days: parts of the day and people of every cell."""
        for position, sequences in self.cells.items():
            # the first time step of each sequence
            win_map_context_info = self.df.iloc[self.reverse_lookup[sequences, 0]]

            self.__compute_part_of_day(win_map_context_info, position)
            self.__compute_patient_ratio(win_map_context_info, position)

        # parts of the day without sequences
        self.context_info = self.context_info.fillna(0)

    def __compute_day_gran_stats(self):
        """Statistics at the granularity of days: weekdays and people of every cell."""
        for position, sequences in self.cells.items():
            sequence_keys = self.reverse_lookup[sequences]

            # get only first for patient ratio calc
            win_map_context_info = self.df.iloc[sequence_keys[:, 0]]
            self.__compute_patient_ratio(win_map_context_info, position)

            # get all the context info for each point in pattern
            win_map_context_info = self.df.iloc[sequence_keys.flatten()]
            self.compute_weekday_info(win_map_context_info, position)

        # rename the cols to the days of the week
        self.context_info = self.context_info.rename(
            columns={0: "Mon", 1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri", 5: "Sat", 6: "Sun"}
        )

    def compute_statistics(self):
        """Compute the statistics of every cell that suit the granularity."""
        if self.config.preprocessing.granularity_level != "D":
            self.compute_stats_of_day()
        else:
            self.__compute_day_gran_stats()

    def get_mean_min_max(self):
        """Per cell: position, minimum, mean and maximum per time step, number of sequences, quartiles."""
        mean_min_max_list = []
        for position, sequences in self.cells.items():
            values = self.X_normalized[sequences]
            current_list = [
                [int(position[0]), int(position[1])],
                np.min(values, axis=0).tolist(),
                np.mean(values, axis=0).tolist(),
                np.max(values, axis=0).tolist(),
                len(values),
                np.percentile(values, 25, axis=0).tolist(),
                np.percentile(values, 75, axis=0).tolist(),
            ]
            mean_min_max_list.append(current_list)
        return mean_min_max_list

    def sequence_starts(self):
        """Where the sequences of every cell start, so that the pixel chart can frame them.

        Start times count time steps of the granularity from ``origin``. For every
        cell and person they come as [first, last] ranges of starts that are
        ``window`` steps apart; neighboring sequences often fall into the same
        cell, which keeps the answer small.
        """
        step = pd.Timedelta(minutes=STEP_MINUTES[self.config.preprocessing.granularity_level])
        window = int(self.config.preprocessing.window_size)
        origin = self.df["time_stamp"].min()

        cells = {}
        for position, sequences in self.cells.items():
            starts = self.df.iloc[self.reverse_lookup[sequences, 0]]
            steps = ((starts["time_stamp"] - origin) // step).to_numpy()
            people = starts["patient_id"].to_numpy()
            cells[f"({position[0]}, {position[1]})"] = {
                str(int(person)): ranges(steps[people == person], window) for person in np.unique(people)
            }

        return {
            "origin": origin.strftime("%Y-%m-%d %H:%M:%S"),
            "step_minutes": int(step.total_seconds() // 60),
            "window": window,
            "cells": cells,
        }

    def compute_weekday_info(self, win_map_context_info, position):
        """Add the shares of the weekdays among all time steps of the sequences of a cell."""
        # get the weekdays for left join later
        weekdays_df = pd.DataFrame([0, 1, 2, 3, 4, 5, 6], columns=["weekday"])

        # get the corresponding weekday
        win_map_context_info.loc[:, "weekday"] = win_map_context_info.loc[:, "time_stamp"].dt.day_of_week

        # get the dist of the week days for the current position
        weekdays_dist_df = win_map_context_info.groupby("weekday").size().reset_index(name="counts")

        # check if a day is missing and fill with 0s
        weekdays_dist_df = weekdays_dist_df.merge(weekdays_df, on="weekday", how="right")
        weekdays_dist_df["counts"] = weekdays_dist_df["counts"].fillna(0)

        # sort according to weekday and reset index
        weekdays_dist_df = weekdays_dist_df.sort_values(by=["weekday"]).reset_index(drop=True)

        # transpose df to get one column per weekday
        current_df = weekdays_dist_df.T.iloc[1:, :]

        # get ratio instead of total numbers
        current_df = current_df / current_df.sum(axis=1).values[0]

        # round to 2 decimals
        current_df = current_df.round(2)

        # add corresponding position info to df
        current_df["position"] = str(position[0]) + ", " + str(position[1])

        self.context_info = pd.concat([self.context_info, current_df])
