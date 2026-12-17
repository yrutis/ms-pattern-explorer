import os

import pytest

# The tests run on the synthetic data only; they never need a database.
os.environ["DATA_SOURCE"] = "mock"

from src import create_app  # noqa: E402
from src.som.utils import load_config  # noqa: E402


@pytest.fixture(scope="session")
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


@pytest.fixture
def config():
    """A fresh copy of the default configuration for one test."""
    return load_config()
