from flask import Blueprint, render_template
from flask_login import login_required, current_user

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@login_required
def index():
    if current_user.role != "admin":
        return render_template("admin_401.html"), 401

    # No admin-only content is implemented yet — this route exists
    # purely as a placeholder/flavor endpoint for this stage of the
    # project. Non-admin users always receive the 401 page above.
    return render_template("admin_401.html"), 401