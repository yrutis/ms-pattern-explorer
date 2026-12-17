"""Health check of the backend."""

from flask import Blueprint
from flask_restx import Resource

from src.api.utils import make_api

ping_blueprint = Blueprint("ping", __name__)
api = make_api(ping_blueprint)


class Ping(Resource):
    """``GET /ping``: confirms that the backend is running."""

    def get(self):
        return {"status": "success", "message": "pong!"}


api.add_resource(Ping, "/ping")
