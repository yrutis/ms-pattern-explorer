"""Normalization of the sequences and the default configuration."""

import json
from pathlib import Path

from dotmap import DotMap

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config.json"


def z_score_normalize(matrix):
    """Z-score normalization with the mean and standard deviation of the whole array."""
    return (matrix - matrix.mean()) / matrix.std()


def min_max_normalize(matrix):
    """Min-max normalization to [0, 1] with the minimum and maximum of the whole array."""
    return (matrix - matrix.min()) / (matrix.max() - matrix.min())


def load_config():
    """The default configuration from ``services/backend/config.json``, wherever the backend is started from.

    Its values can be read as attributes, e.g. ``config.preprocessing.seq_len``.
    """
    with open(CONFIG_PATH) as f:
        return DotMap(json.load(f))
