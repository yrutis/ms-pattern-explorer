"""Sequences for the similar-pattern search, gaps included."""

import logging

import numpy as np

from src.controller.heartrate import HeartrateController
from src.controller.steps import StepsController
from src.preprocessing.abstract_preprocessor import AbstractPreprocessor

logger = logging.getLogger(__name__)


class SimilarPatternsPreprocessor(AbstractPreprocessor):
    """Cuts the data of all people into the sequences that the search compares; sequences with gaps keep NaN."""

    def __init__(self, config):
        """Load the aggregated heart rate or steps of the request."""
        super().__init__(config)
        self.df = self.__get_data()
        self.sequences = None

    def create_sequences(self):
        """Cut the data of every person into windows of ``seq_len`` rows, one every ``window_size`` rows."""
        sequences = []
        reverse_lookup = []
        # 1. get all patient Ids:
        patient_ids = self.df["patient_id"].unique().tolist()

        # convert the index to a separate column for reverse mapping
        self.df["id"] = self.df.index

        # get the sequences for each patient
        for patient_id in patient_ids:
            # get only the data for this patient and create the sequences
            patient_df = self.df.loc[self.df["patient_id"] == patient_id]

            # window_size is the step between two sequences
            # get the sequences
            try:
                current_sequence = np.lib.stride_tricks.sliding_window_view(
                    patient_df["values"].values, self.config.preprocessing.seq_len
                )[:: self.config.preprocessing.window_size, :]

                # create reverse lookup for later meta data
                current_reverse_lookup = np.lib.stride_tricks.sliding_window_view(
                    patient_df["id"].values, self.config.preprocessing.seq_len
                )[:: self.config.preprocessing.window_size, :]

                # append to list of all sequences, reverse lookup
                sequences.append(current_sequence)
                reverse_lookup.append(current_reverse_lookup)

            except ValueError:
                # fewer rows than one sequence has
                logger.warning("not enough data for patient %s", patient_id)

        # convert to a np array with shape [.., seq len]
        self.sequences = np.concatenate(sequences)
        self.reverse_lookup = np.concatenate(reverse_lookup)

    def run_preprocessing(self):
        """Create the sequences."""
        # create the sequences
        self.create_sequences()

        # sequences with gaps get a NaN distance in the search and are listed last

    def get_df(self):
        """The aggregated data, one row per person and time step."""
        return self.df

    def get_sequences(self):
        """The sequences, one per row, with NaN where a value is missing."""
        return self.sequences

    def get_reverse_lookup(self):
        """For every sequence, the rows of the data that it consists of."""
        return self.reverse_lookup

    def __get_data(self):
        """Aggregated heart rate or steps of the request, of the whole period."""
        if self.config.preprocessing.attribute == "heartrate":
            return HeartrateController.get_heartrate(self.config)
        elif self.config.preprocessing.attribute == "steps":
            return StepsController.get_steps(self.config)
        else:
            raise NotImplementedError("choose either heartrate or steps as attribute")
