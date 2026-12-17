"""Common base class of the preprocessors."""

import abc


class AbstractPreprocessor(abc.ABC):
    """Common base of the preprocessors of the views."""

    def __init__(self, config):
        self.config = config

    @abc.abstractmethod
    def run_preprocessing(self):
        """Run the preprocessing of the view."""

    def get_df(self):
        """The aggregated data, one row per person and time step."""
        return self.df
