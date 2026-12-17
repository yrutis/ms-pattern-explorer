"""Endpoint of the search for the sequences most similar to a selected one."""

import logging
import time

from flask import Blueprint, request
from flask_restx import Resource

from src.api.utils import json_body, make_api, parse_pattern, parse_similar_pattern_args, parse_start
from src.preprocessing.similarpatterns_preprocessor import SimilarPatternsPreprocessor
from src.similarity.calc_similarity import SimilarPatternFinder
from src.similarity.evaluation import SimilarPatternEvalModel
from src.som.utils import load_config

logger = logging.getLogger(__name__)

similar_patterns_blueprint = Blueprint("similarpatterns", __name__)
api = make_api(similar_patterns_blueprint)


class SimilarPatterns(Resource):
    """``POST /similarpatterns/<id>``: the sequences closest to a pattern, of one person or of everyone for 0.

    The body holds the pattern, ``{"patterns": [...]}``, and optionally where it starts, ``"start"``, so that the
    selected sequence itself comes first. Besides the sequences with their day or week, the answer gives the shares
    of the parts of the day and of the weekdays among them.
    """

    def post(self, patient_id):
        start = time.time()
        config = parse_similar_pattern_args(load_config(), request.args.to_dict(), patient_id)

        # a sequence with gaps, or one cut off at the end of the data, cannot be compared
        body = json_body()
        input_pattern = parse_pattern(body.get("patterns"), config.preprocessing.seq_len)
        # where the selected sequence starts, so that it comes first in the results
        input_start = parse_start(body.get("start"))

        logger.info("similar patterns: preprocessing")
        preprocessor = SimilarPatternsPreprocessor(config)
        preprocessor.run_preprocessing()

        logger.info("similar patterns: search")
        similar_pattern_finder = SimilarPatternFinder(input_pattern, preprocessor, config)
        similar_pattern_finder.find_most_similar_patterns(input_start)
        sequences_info = similar_pattern_finder.get_sequences_info()

        context_info = SimilarPatternEvalModel.compute_part_of_day(sequences_info)
        week_day_info = SimilarPatternEvalModel.get_weekday_info(sequences_info)

        sequences_info["time_stamp"] = sequences_info.time_stamp.dt.strftime("%Y-%m-%d %H:%M:%S")
        response_object = sequences_info.to_json(orient="records")

        time_dif = time.time() - start
        logger.info("similar patterns: done in %.1f s", time_dif)

        return {
            "status": "success",
            "time_dif": time_dif,
            "message": response_object,
            "context_info": context_info,
            "week_day_info": week_day_info,
        }


api.add_resource(SimilarPatterns, "/similarpatterns/<int:patient_id>")
