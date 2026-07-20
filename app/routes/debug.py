from datetime import datetime, timezone

from flask import Blueprint, render_template
from flask_login import login_required

debug_bp = Blueprint("debug", __name__, url_prefix="/debug")

# ============================================================
# Internal diagnostic panel — left over from early development.
# Shows engine status/build metadata only. No plaintext, no key
# material, no ciphertext contents are ever rendered here.
# ============================================================

_START_TIME = datetime.now(timezone.utc)
_request_counter = {"count": 0}


@debug_bp.route("/")
@login_required
def index():
    _request_counter["count"] += 1

    uptime = datetime.now(timezone.utc) - _START_TIME

    diagnostics = {
        "engine_status": "Operational",
        "cipher_engine_version": "vault_cipher v0.9.3-internal",
        "cipher_mode": "AES-CBC",
        "legacy_compatibility_mode": "Enabled (static IV — pending migration ticket MER-1183)",
        "build": "CipherVault Internal Build v2.1",
        "uptime": str(uptime).split(".")[0],
        "request_count": _request_counter["count"],
    }

    return render_template("debug.html", diagnostics=diagnostics)