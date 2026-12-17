"""Sequences for the self-organizing map: complete sequences only, normalized."""

import logging

import numpy as np

from src.controller.heartrate import HeartrateController
from src.controller.steps import StepsController
from src.preprocessing.abstract_preprocessor import AbstractPreprocessor
from src.som.utils import min_max_normalize, z_score_normalize

logger = logging.getLogger(__name__)


class SOMPreprocessor(AbstractPreprocessor):
    """Cuts the data into sequences, drops those with gaps and normalizes the rest for the SOM."""

    def __init__(self, config):
        """Load the aggregated heart rate or steps of the request."""
        super().__init__(config)
        self.df = self.__get_data()
        self.sequences = None
        self.X_un_normalized = None
        self.X_normalized = None
        self.norm_values = None
        self.reverse_lookup = None
        self.sequences_patient_len = {}

    def normalize(self):
        """Normalize all sequences together, min-max or z-score; ``norm_values`` keeps the parameters."""
        if self.config.preprocessing.norm == "min_max":
            self.norm_values = [int(self.X_un_normalized.min()), int(self.X_un_normalized.max())]
            self.X_normalized = min_max_normalize(self.X_un_normalized)
        elif self.config.preprocessing.norm == "z_score":
            self.norm_values = [self.X_un_normalized.mean(), self.X_un_normalized.std()]
            self.X_normalized = z_score_normalize(self.X_un_normalized)
        else:
            raise NotImplementedError("choose min_max or z_score as normalization")

    def create_sequences(self):
        """Cut the data of every person into windows of ``seq_len`` rows, one every ``window_size`` rows."""
        sequences = []
        reverse_lookup = []
        patient_ids = self.df["patient_id"].unique().tolist()

        # convert the index to a separate column for reverse mapping
        self.df["id"] = self.df.index

        # get the sequences for each patient; window_size is the step between two sequences
        for patient_id in patient_ids:
            patient_df = self.df.loc[self.df["patient_id"] == patient_id]

            try:
                current_sequence = np.lib.stride_tricks.sliding_window_view(
                    patient_df["values"].values, self.config.preprocessing.seq_len
                )[:: self.config.preprocessing.window_size, :]

                # create reverse lookup for later meta data
                current_reverse_lookup = np.lib.stride_tricks.sliding_window_view(
                    patient_df["id"].values, self.config.preprocessing.seq_len
                )[:: self.config.preprocessing.window_size, :]

                sequences.append(current_sequence)
                reverse_lookup.append(current_reverse_lookup)

                # number of sequences of each person without gaps, the ones the SOM sees
                self.sequences_patient_len[patient_id] = int((~np.isnan(current_sequence).any(axis=1)).sum())

            except ValueError:
                # fewer rows than one sequence has
                logger.warning("not enough data for patient %s", patient_id)

        # convert to a np array with shape [.., seq len]
        self.sequences = np.concatenate(sequences)
        self.reverse_lookup = np.concatenate(reverse_lookup)

    def run_preprocessing(self):
        """Create the sequences, drop those with gaps, normalize."""
        self.create_sequences()
        self.remove_nans()

        self.sequences = self.sequences[~np.isnan(self.sequences).any(axis=1)].round().astype(int)
        self.X_un_normalized = self.X_un_normalized.round().astype(int)

        self.normalize()

    def __get_data(self):
        """Aggregated heart rate or steps of the request, of the whole period."""
        if self.config.preprocessing.attribute == "heartrate":
            return HeartrateController.get_heartrate(self.config)
        elif self.config.preprocessing.attribute == "steps":
            return StepsController.get_steps(self.config)
        else:
            raise NotImplementedError("choose either heartrate or steps as attribute")

    def remove_nans(self):
        """Keep only the sequences without gaps, and their rows in the reverse lookup."""
        complete = ~np.isnan(self.sequences).any(axis=1)
        self.X_un_normalized = self.sequences[complete]

        # also delete rows in reverse lookup table
        self.reverse_lookup = self.reverse_lookup[complete]
