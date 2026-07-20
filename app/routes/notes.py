from flask import Blueprint, render_template, redirect, url_for, request, flash, abort
from flask_login import login_required, current_user

from app import db
from app.models import Note
from app.crypto.vault_cipher import encrypt, decrypt, ciphertext_prefix_hex

notes_bp = Blueprint("notes", __name__, url_prefix="/notes")


@notes_bp.route("/")
@login_required
def list_notes():
    notes = Note.query.filter_by(owner_id=current_user.id).order_by(Note.created_at.desc()).all()

    notes_with_prefix = [
        {
            "id": note.id,
            "title": note.title,
            "ciphertext": note.encrypted_content,
            "ciphertext_prefix": ciphertext_prefix_hex(note.encrypted_content),
            "created_at": note.created_at,
        }
        for note in notes
    ]

    return render_template("notes.html", notes=notes_with_prefix)


@notes_bp.route("/new", methods=["GET", "POST"])
@login_required
def new_note():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "")

        if not title or not content:
            flash("Title and content are required.", "danger")
            return redirect(url_for("notes.new_note"))

        ciphertext_b64 = encrypt(content)

        note = Note(
            owner_id=current_user.id,
            title=title,
            encrypted_content=ciphertext_b64,
        )
        db.session.add(note)
        db.session.commit()

        flash("Note created and encrypted.", "success")
        return redirect(url_for("notes.list_notes"))

    return render_template("note_new.html")


@notes_bp.route("/<int:note_id>")
@login_required
def note_detail(note_id):
    note = Note.query.get_or_404(note_id)

    # Only the owner can view their own note.
    if note.owner_id != current_user.id:
        abort(403)

    plaintext = decrypt(note.encrypted_content)
    prefix = ciphertext_prefix_hex(note.encrypted_content)

    return render_template(
        "note_detail.html",
        note=note,
        plaintext=plaintext,
        ciphertext_prefix=prefix,
    )