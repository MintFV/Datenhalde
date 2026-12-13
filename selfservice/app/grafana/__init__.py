from flask import Blueprint

bp = Blueprint("grafana", __name__)

from . import routes  # noqa: E402,F401
