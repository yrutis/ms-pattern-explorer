"""Command-line entry point of the backend, e.g. ``python manage.py run --port 5001``."""

from flask.cli import FlaskGroup

from src import create_app

cli = FlaskGroup(create_app=create_app)

if __name__ == "__main__":
    cli()
