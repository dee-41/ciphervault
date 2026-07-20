from app import db
from app.models import Note, FlagNote
from app.crypto.vault_cipher import encrypt, decrypt

# ============================================================
# Helper functions for storing and retrieving flag-bearing notes.
#
# This module does NOT contain any exploitation logic — it simply
# wraps the same encrypt()/decrypt() calls used for regular notes,
# but also creates an associated FlagNote row so organizers can
# mark certain notes as containing a secret flag.
# ============================================================


def create_flag_note(owner_id: int, title: str, flag_plaintext: str, flag_name: str) -> Note:
    """
    Create a note containing a flag, encrypted the same way as any
    other note (fixed key, fixed IV), and link it to a FlagNote
    record marking it as secret.
    """
    ciphertext_b64 = encrypt(flag_plaintext)

    note = Note(
        owner_id=owner_id,
        title=title,
        encrypted_content=ciphertext_b64,
    )
    db.session.add(note)
    db.session.flush()  # assigns note.id before we reference it below

    flag_note = FlagNote(
        note_id=note.id,
        flag_name=flag_name,
        is_secret=True,
    )
    db.session.add(flag_note)
    db.session.commit()

    return note


def get_flag_note_by_name(flag_name: str) -> Note | None:
    """
    Look up the Note associated with a given flag_name via FlagNote.
    Returns None if no matching flag note exists.
    """
    flag_note = FlagNote.query.filter_by(flag_name=flag_name).first()
    if flag_note is None:
        return None
    return Note.query.get(flag_note.note_id)


def is_flag_note(note_id: int) -> bool:
    """
    Return True if the given note_id is associated with a FlagNote
    (i.e. it's a secret note, not a regular employee note).
    """
    return FlagNote.query.filter_by(note_id=note_id).first() is not None


def decrypt_flag_note(note: Note) -> str:
    """
    Decrypt the plaintext of a flag-bearing note. Organizer/admin-side
    utility only — never call this from a player-facing route.
    """
    return decrypt(note.encrypted_content)