"""Create (or promote) an admin account. Run from the backend folder:  python create_admin.py"""
import getpass
import re
import sys

from werkzeug.security import generate_password_hash

from app import app
from extensions import db
from models import User


def main():
    print("Create a Nyaya Setu admin account\n")
    email = input("Admin email: ").strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        sys.exit("That does not look like a valid email.")

    with app.app_context():
        existing = User.query.filter_by(email=email).first()
        if existing:
            if existing.role == "admin":
                sys.exit("That account is already an admin.")
            answer = input(f"{email} already exists as a {existing.role}. Make it an admin? (y/n): ").strip().lower()
            if answer != "y":
                sys.exit("Cancelled.")
            existing.role = "admin"
            db.session.commit()
            print("Done. That account is now an admin.")
            return

        full_name = input("Full name: ").strip()
        phone = re.sub(r"[\s-]", "", input("Mobile number: "))
        if len(full_name) < 2:
            sys.exit("Please enter a name.")
        if not re.fullmatch(r"(\+91)?[6-9]\d{9}", phone):
            sys.exit("Enter a valid 10-digit Indian mobile number.")

        password = getpass.getpass("Password (hidden as you type): ")
        if len(password) < 8 or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
            sys.exit("Password must be at least 8 characters with a letter and a number.")
        if getpass.getpass("Confirm password: ") != password:
            sys.exit("Passwords do not match.")

        db.session.add(User(
            full_name=full_name,
            email=email,
            phone=phone,
            password_hash=generate_password_hash(password),
            role="admin",
        ))
        db.session.commit()
        print("Done. Admin account created.")


main()
