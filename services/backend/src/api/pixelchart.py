"""Endpoint of the pixel chart: the aggregated values of one person as a grid."""

from functools import lru_cache

from flask import Blueprint, request
from flask_restx import Resource

from src.api.utils import json_body, make_api, parse_pixel_charts_args, parse_starts
from src.controller.heartrate import HeartrateController
from src.controller.steps import StepsController
from src.controller.weather import WeatherController
from src.preprocessing.pixelchart_preprocessor import PixelChartPreprocessor
from src.som.utils import load_config

pixelchart_blueprint = Blueprint("pixelchart", __name__)


@lru_cache(maxsize=16)
def global_value_range(attribute, granularity_level):
    """Smallest and largest aggregated value over everyone, for a color scale shared by all people."""
    config = load_config()
    config.patient_id = 0
    config.preprocessing.attribute = attribute
    config.preprocessing.granularity_level = granularity_level
    load = HeartrateController.get_heartrate if attribute == "heartrate" else StepsController.get_steps
    values = load(config)["values"].dropna()
    return [float(values.min()), float(values.max())]


api = make_api(pixelchart_blueprint)


class Pixelchart(Resource):
    """``POST /pixelchart/<id>``: the pixel chart of one person.

    Below the granularity of days, the chart covers one month, one row per day, with the weather of each day; at
    the granularity of days, it covers all data, one row per week. The optional body ``{"starts": [...]}`` lists the
    start times of sequences; the answer gives the cells in which they start, so that the frontend can frame them.
    """

    def post(self, patient_id):
        config = parse_pixel_charts_args(load_config(), request.args.to_dict(), patient_id)

        # start times of the sequences to frame, e.g. those of a cell of the Pattern Explorer
        starts = parse_starts(json_body().get("starts"))

        # below one day the pixel chart shows the weather of every day, in the order of its rows (1st on top)
        weather_icons = []
        if config.preprocessing.granularity_level != "D":
            weather_icons = WeatherController.icons_by_day(config)

        # create the preprocessor instance
        preprocessor = PixelChartPreprocessor(config=config, starts=starts)

        # run preprocessing
        preprocessor.run_preprocessing()

        return {
            "status": "success",
            "weather_icons": weather_icons,
            "x_text": preprocessor.x_text,
            "y_text": preprocessor.y_text,
            "not_selected": {"values": preprocessor.values},
            "selected_x_y": preprocessor.selected_x_y,
            "row_starts": preprocessor.row_starts,
            "step_minutes": preprocessor.step_minutes,
            "value_range": global_value_range(config.preprocessing.attribute, config.preprocessing.granularity_level),
        }


api.add_resource(Pixelchart, "/pixelchart/<int:patient_id>")
