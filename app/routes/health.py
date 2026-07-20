from flask import Blueprint, jsonify

health_bp = Blueprint("health", __name__)


@health_bp.route("/healthz")
def healthz():
    """
    Container healthcheck endpoint. Intentionally unauthenticated
    and lightweight — no database queries, no login requirement —
    so Docker's healthcheck can hit it cheaply and reliably.
    """
    return jsonify({"status": "ok"}), 200