import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from werkzeug.security import generate_password_hash

from app import create_app, db
from app.models import User


def seed():
    app = create_app()

    with app.app_context():
        db.create_all()

        existing = User.query.filter_by(username="employee").first()
        if existing:
            print("User 'employee' already exists. Skipping.")
            return

        user = User(
            username="employee",
            password_hash=generate_password_hash("password123"),
            role="employee",
        )
        db.session.add(user)
        db.session.commit()
        print("Seeded user 'employee' with role 'employee'.")


if __name__ == "__main__":
    seed()
