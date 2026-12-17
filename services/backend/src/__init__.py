"""Flask application of the MS Pattern Explorer backend."""

import logging

from flask import Flask
from flask_cors import CORS

cors = CORS()


def create_app():
    """The Flask application with logging, CORS and the blueprints of all endpoints."""
    logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO)

    app = Flask(__name__)
    # the message of a 404 is the API's own, without Flask-RESTX's suggestion of similar URLs
    app.config["RESTX_ERROR_404_HELP"] = False

    # allow requests from every origin, so the frontend can run on another port or host
    cors.init_app(app, resources={r"*": {"origins": "*"}})

    from src.api.patient import patient_blueprint
    from src.api.pattern_explorer import pattern_explorer_blueprint
    from src.api.ping import ping_blueprint
    from src.api.pixelchart import pixelchart_blueprint
    from src.api.similar_patterns import similar_patterns_blueprint

    app.register_blueprint(ping_blueprint)
    app.register_blueprint(pixelchart_blueprint)
    app.register_blueprint(pattern_explorer_blueprint)
    app.register_blueprint(similar_patterns_blueprint)
    app.register_blueprint(patient_blueprint)

    return app
