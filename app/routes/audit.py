import base64

from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user

from app.models import Note
from app.crypto.vault_cipher import encrypt, ciphertext_prefix_hex
from app.crypto import flag_store

audit_bp = Blueprint("audit", __name__, url_prefix="/audit")

# Cap on player-submitted input for the comparison utility below.
# Prevents trivial memory/CPU abuse of the encryption oracle.
MAX_INPUT_LENGTH = 256

# Name used to look up the seeded flag note via flag_store.get_flag_note_by_name().
# Must match whatever flag_name was used when the flag note was created.
FLAG_NAME = "main"


@audit_bp.route("/")
@login_required
def index():
    notes = Note.query.filter_by(owner_id=current_user.id).order_by(Note.created_at.desc()).all()

    audit_rows = [
        {
            "id": note.id,
            "title": note.title,
            "ciphertext_prefix": ciphertext_prefix_hex(note.encrypted_content),
            "created_at": note.created_at,
            "algorithm": "AES-128-CBC",
            "audit_status": "Pending Review",
        }
        for note in notes
    ]

    return render_template("audit.html", audit_rows=audit_rows)


@audit_bp.route("/compare", methods=["POST"])
@login_required
def compare():
    """
    Engineering Diagnostic Utility (internal, accidentally exposed).

    Encrypts `player_input + FLAG` using the existing AES-CBC vault
    cipher (fixed key, fixed IV) and returns only the resulting
    ciphertext. Never returns the flag plaintext, the AES key, or
    the IV, and never logs plaintext input or the flag.
    """
    player_input = request.form.get("player_input", "")

    if len(player_input) > MAX_INPUT_LENGTH:
        return jsonify({
            "error": f"Input too long. Maximum {MAX_INPUT_LENGTH} characters."
        }), 400

    flag_note = flag_store.get_flag_note_by_name(FLAG_NAME)
    if flag_note is None:
        return jsonify({
            "error": "Comparison target is not configured on this instance."
        }), 503

    flag_plaintext = flag_store.decrypt_flag_note(flag_note)

    combined_plaintext = player_input + flag_plaintext
    ciphertext_b64 = encrypt(combined_plaintext)
    ciphertext_raw = base64.b64decode(ciphertext_b64)

    return jsonify({
        "ciphertext_base64": ciphertext_b64,
        "ciphertext_hex": ciphertext_raw.hex().upper(),
        "ciphertext_length": len(ciphertext_raw),
    })