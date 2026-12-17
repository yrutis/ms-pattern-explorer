"""Endpoints that list the people in the data and the months in which each has data."""

from flask import Blueprint
from flask_restx import Resource

from src.api.utils import check_person, make_api
from src.controller import datasource

patient_blueprint = Blueprint("patient", __name__)
api = make_api(patient_blueprint)


class PatientList(Resource):
    """``GET /patients``: the IDs of all people in the data."""

    def get(self):
        return {"patients": datasource.patient_ids()}


class Patient(Resource):
    """``GET /patients/<id>``: the months in which a person has data."""

    def get(self, patient_id):
        check_person(patient_id, everyone=False)
        return {"available_months": datasource.available_months(patient_id)}


api.add_resource(PatientList, "/patients")
api.add_resource(Patient, "/patients/<int:patient_id>")
