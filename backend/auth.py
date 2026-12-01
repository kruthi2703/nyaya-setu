import re
from functools import wraps

from flask import Blueprint, current_app, g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db
from models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

TOKEN_MAX_AGE = 60 * 60 * 24 * 7  # login stays valid for 7 days


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="nyaya-setu-auth")


def make_token(user):
    return _serializer().dumps({"uid": user.id, "role": user.role})


def read_token(token):
    try:
        data = _serializer().loads(token, max_age=TOKEN_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None
    return db.session.get(User, data.get("uid"))


def login_required(roles=None):
    """Protect a route. Optionally allow only certain roles, e.g. roles=["admin"]."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            header = request.headers.get("Authorization", "")
            token = header[7:] if header.startswith("Bearer ") else ""
            user = read_token(token) if token else None
            if user is None:
                return jsonify({"error": "Please log in to continue."}), 401
            if roles and user.role not in roles:
                return jsonify({"error": "You do not have permission to do this."}), 403
            g.current_user = user
            return fn(*args, **kwargs)
        return wrapper
    return decorator


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    errors = {}

    full_name = str(data.get("full_name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    phone = re.sub(r"[\s-]", "", str(data.get("phone", "")))
    password = str(data.get("password", ""))
    role = data.get("role", "client")

    if not 2 <= len(full_name) <= 100:
        errors["full_name"] = "Please enter your full name."
    if len(email) > 120 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        errors["email"] = "Enter a valid email address."
    if not re.fullmatch(r"(\+91)?[6-9]\d{9}", phone):
        errors["phone"] = "Enter a valid 10-digit Indian mobile number."
    if not 8 <= len(password) <= 128 or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        errors["password"] = "Password must be at least 8 characters and include a letter and a number."
    if role not in ("client", "lawyer"):
        errors["role"] = "Please choose Client or Lawyer."

    if errors:
        return jsonify({"errors": errors}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"errors": {"email": "This email is already registered. Try logging in."}}), 409

    user = User(
        full_name=full_name,
        email=email,
        phone=phone,
        password_hash=generate_password_hash(password),
        role=role,
    )
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"errors": {"email": "This email is already registered. Try logging in."}}), 409

    return jsonify({"token": make_token(user), "user": user.to_dict()}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    user = User.query.filter_by(email=email).first()
    if user is None or not check_password_hash(user.password_hash, password):
        return jsonify({"error": "Incorrect email or password."}), 401

    return jsonify({"token": make_token(user), "user": user.to_dict()})


@auth_bp.route("/me")
@login_required()
def me():
    return jsonify(g.current_user.to_dict())
