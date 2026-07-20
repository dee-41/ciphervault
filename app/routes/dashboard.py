from flask import Blueprint, render_template
from flask_login import login_required, current_user

from app.models import Note

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
@login_required
def index():
    notes = Note.query.filter_by(owner_id=current_user.id).all()
    return render_template("dashboard.html", user=current_user, notes=notes)
