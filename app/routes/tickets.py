from flask import Blueprint, render_template
from flask_login import login_required

tickets_bp = Blueprint("tickets", __name__, url_prefix="/tickets")

# ============================================================
# Static internal support ticket feed — flavor/atmosphere only.
# No user input, no database writes, no dynamic behavior.
# ============================================================

_FAKE_TICKETS = [
    {
        "id": "MER-1180",
        "subject": "Ciphertexts look strangely similar",
        "submitted_by": "j.alvarez (QA)",
        "status": "Open",
        "body": (
            "Ran a few test notes through the vault this morning and noticed the "
            "encrypted output for repeated content looks... suspiciously consistent "
            "at the start. Might just be me. Flagging for someone with more crypto "
            "background than me to take a look."
        ),
    },
    {
        "id": "MER-1181",
        "subject": "Compliance requested encryption review",
        "submitted_by": "compliance-bot",
        "status": "Pending",
        "body": (
            "Automated notice: the encryption module backing CipherVault has not "
            "completed its scheduled Q2 security review. Please assign an owner."
        ),
    },
    {
        "id": "MER-1182",
        "subject": "Please remove debug mode before release",
        "submitted_by": "r.chen (Eng Lead)",
        "status": "Open",
        "body": (
            "Reminder that the internal diagnostics panel was only supposed to be "
            "live during the sprint. Can we get this pulled before the next release "
            "goes external?"
        ),
    },
    {
        "id": "MER-1183",
        "subject": "Debug endpoint still accessible internally",
        "submitted_by": "j.alvarez (QA)",
        "status": "Open",
        "body": (
            "Following up on MER-1182 — the debug endpoint is still reachable. "
            "Also noting the IV migration ticket referenced in the diagnostics "
            "output hasn't been picked up yet either."
        ),
    },
]


@tickets_bp.route("/")
@login_required
def index():
    return render_template("tickets.html", tickets=_FAKE_TICKETS)