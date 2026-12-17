"""Validation of the request parameters, and helpers shared by the endpoints."""

import json
import math

import numpy as np
import pandas as pd
from flask import request
from flask_restx import Api
from werkzeug.exceptions import HTTPException

from src.controller import datasource


def to_json(value):
    """JSON text in which NaN and infinite numbers become null, so that browsers can parse it."""

    def clean(item):
        if isinstance(item, float) and not math.isfinite(item):
            return None
        if isinstance(item, (list, tuple)):
            return [clean(element) for element in item]
        if isinstance(item, dict):
            return {key: clean(element) for key, element in item.items()}
        return item

    return json.dumps(clean(value))


# the values the app offers; the API accepts the same
GRANULARITY_LEVELS = {1: "1min", 2: "15min", 3: "h", 4: "D"}
NORMS = {"MinMax": "min_max", "Z-Score": "z_score"}
ATTRIBUTES = ("heartrate", "steps")


class InvalidRequest(Exception):
    """A request with missing or wrong parameters. The API answers with `status` (400 or 404) and the message."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def make_api(blueprint):
    """The Flask-RESTX Api of a blueprint, without Swagger, answering invalid requests with their status."""
    # add_specs only takes effect in init_app: Api(blueprint, add_specs=False) still serves /swagger.json
    api = Api(doc=False)
    api.init_app(blueprint, add_specs=False)

    @api.errorhandler(InvalidRequest)
    def invalid_request(error):
        return {"status": "fail", "message": str(error)}, error.status

    # the same form for the errors of Flask itself, e.g. 405 for a GET where only POST is allowed
    @api.errorhandler(HTTPException)
    def http_error(error):
        return {"status": "fail", "message": error.description}, error.code

    return api


def whole_number(args, name, low, high):
    """A query parameter as a whole number from low to high."""
    message = f"{name} must be a whole number from {low} to {high}"
    try:
        value = int(args[name])
    except (KeyError, TypeError, ValueError):
        raise InvalidRequest(message) from None
    if not low <= value <= high:
        raise InvalidRequest(message)
    return value


def one_of(args, name, choices):
    """A query parameter that has to be one of the given values."""
    value = args.get(name)
    if value not in choices:
        raise InvalidRequest(f"{name} must be one of {', '.join(choices)}")
    return value


def check_person(patient_id, everyone=True):
    """A person of the data, or 0 for everyone where `everyone` allows it."""
    if patient_id == 0 and everyone:
        return
    if patient_id == 0:
        raise InvalidRequest("this request needs one person; 0 means everyone")
    if patient_id not in datasource.patient_ids():
        raise InvalidRequest(f"there is no person {patient_id}", status=404)


def json_body():
    """The JSON object in the body of the request; an empty one if the body is empty."""
    if not request.get_data(cache=True):
        return {}
    try:
        body = request.get_json(force=True, silent=True)
    except RecursionError:
        body = None
    if not isinstance(body, dict):
        raise InvalidRequest("the body must be a JSON object")
    return body


def parse_starts(value):
    """Start times of the sequences to frame, as "YYYY-MM-DD HH:MM:SS" texts; an empty list if there are none."""
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(start, str) for start in value):
        raise InvalidRequest("starts must be a list of time stamps")
    return value


def parse_pattern(values, seq_len):
    """The selected sequence as numbers; it needs one finite value for every step of the sequence."""
    message = "the pattern needs a value for every step of the sequence"
    try:
        pattern = np.array(values, dtype=float)
    except (TypeError, ValueError, OverflowError):
        raise InvalidRequest(message) from None
    if pattern.shape != (seq_len,) or not np.isfinite(pattern).all():
        raise InvalidRequest(message)
    return pattern


def parse_start(value):
    """Where the selected sequence starts, from {"patient_id": 1, "time_stamp": "2024-03-05 08:00:00"}; or None."""
    if value is None:
        return None
    try:
        return int(value["patient_id"]), pd.Timestamp(value["time_stamp"])
    except (KeyError, TypeError, ValueError, OverflowError):
        raise InvalidRequest('start needs "patient_id" and "time_stamp"') from None


def granularity_level_lookup(x):
    """Pandas frequency of a granularity level of the app, 1 to 4."""
    return GRANULARITY_LEVELS[x]


def norm_strategy_lookup(x):
    """Internal name of a normalization of the app, MinMax or Z-Score."""
    return NORMS[x]


def parse_basic_args(config, args, patient_id, everyone=True):
    """The configuration with the parameters that all views share, within the ranges the API accepts.

    Sets the person and ``attribute``, ``windowSize``, ``seqLen``, ``granularityLevel`` and ``norm``. ``everyone``
    tells whether 0, for all people, is allowed. Raises :class:`InvalidRequest` for a missing or invalid value.
    """
    check_person(patient_id, everyone)
    config.patient_id = patient_id
    config.preprocessing.attribute = one_of(args, "attribute", ATTRIBUTES)
    config.preprocessing.window_size = whole_number(args, "windowSize", 1, 10)
    config.preprocessing.seq_len = whole_number(args, "seqLen", 2, 24)
    config.preprocessing.granularity_level = granularity_level_lookup(whole_number(args, "granularityLevel", 1, 4))
    config.preprocessing.norm = norm_strategy_lookup(one_of(args, "norm", tuple(NORMS)))
    return config


def parse_similar_pattern_args(config, args, patient_id):
    """The configuration for the similar-pattern search: the shared parameters and ``showTop``."""
    config = parse_basic_args(config, args, patient_id)
    config.preprocessing.show_top = whole_number(args, "showTop", 1, 100)
    return config


def parse_pixel_charts_args(config, args, patient_id):
    """The configuration for the pixel chart: the shared parameters and a ``month`` with data of the person."""
    config = parse_basic_args(config, args, patient_id, everyone=False)
    month = whole_number(args, "month", 1, 12)
    if month not in datasource.available_months(patient_id):
        raise InvalidRequest(f"person {patient_id} has no data in month {month}")
    config.preprocessing.month = month
    return config


def parse_som_args(config, args, patient_id):
    """The configuration for the Pattern Explorer: the shared parameters, ``somShape`` and ``trainingIter``."""
    config = parse_basic_args(config, args, patient_id)
    shape = whole_number(args, "somShape", 3, 9)
    config.training.som_shape_0 = shape
    config.training.som_shape_1 = shape
    config.training.training_iterations = whole_number(args, "trainingIter", 1, 100) * 100
    return config
