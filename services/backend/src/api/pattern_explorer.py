"""Endpoint of the Pattern Explorer: a self-organizing map of the sequences."""

import logging
import time

from flask import Blueprint, request
from flask_restx import Resource

from src.api.utils import make_api, parse_som_args, to_json
from src.preprocessing.som_preprocessor import SOMPreprocessor
from src.som.evaluation import EvalModel
from src.som.training import TrainSom
from src.som.utils import load_config

logger = logging.getLogger(__name__)

pattern_explorer_blueprint = Blueprint("patternexplorer", __name__)
api = make_api(pattern_explorer_blueprint)


class PatternExplorer(Resource):
    """``GET /patternexplorer/<id>``: a SOM of the sequences of one person, or of everyone for 0.

    For every cell, the answer gives the minimum, mean, maximum and quartiles of its sequences per time step,
    their number, the shares of the parts of the day (of the weekdays at the granularity of days) and where its
    sequences start; for everyone, also the three people with the largest share of their sequences in the cell.
    """

    def get(self, patient_id):
        start = time.time()
        config = parse_som_args(config=load_config(), args=request.args.to_dict(), patient_id=patient_id)

        logger.info("pattern explorer: preprocessing")
        preprocessor = SOMPreprocessor(config)
        preprocessor.run_preprocessing()

        logger.info("pattern explorer: training the SOM")
        trainer = TrainSom(config=config, data=preprocessor.X_normalized, model="som")
        trainer.train_som()

        logger.info("pattern explorer: statistics")
        evaluation = EvalModel(config, preprocessor, trainer)
        mean_min_max_list = evaluation.get_mean_min_max()
        evaluation.compute_statistics()

        context_info = evaluation.context_info.to_json(orient="records")
        message = to_json(mean_min_max_list)

        elapsed = time.time() - start
        logger.info("pattern explorer: done in %.1f s", elapsed)

        return {
            "patients_seq_ratio_list": evaluation.patients_seq_ratio_list,
            "time needed": elapsed,
            "norm_values": preprocessor.norm_values,
            "message": message,
            "context_info": context_info,
            "sequence_starts": evaluation.sequence_starts(),
        }


api.add_resource(PatternExplorer, "/patternexplorer/<int:patient_id>")
