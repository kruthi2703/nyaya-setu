from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

import os
from extensions import db
from auth import auth_bp

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
# Set SECRET_KEY as an environment variable when you deploy. This default is for local development only.
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me-before-deploying")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "nyayasetu.db")
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
app.register_blueprint(auth_bp)

with app.app_context():
    db.create_all()

# Sample data for now. In a later step this moves into MySQL.
LAWYERS = [
    {"id": 1, "name": "Adv. Meera Rao", "specialization": "Family and Divorce", "city": "Mysuru", "experience": 12, "fee": 800, "languages": ["Kannada", "English"], "verified": True, "available": True},
    {"id": 2, "name": "Adv. Suresh Gowda", "specialization": "Property and Land", "city": "Bengaluru", "experience": 8, "fee": 600, "languages": ["Kannada", "English", "Hindi"], "verified": True, "available": True},
    {"id": 3, "name": "Adv. Anita Shetty", "specialization": "Consumer Protection", "city": "Mangaluru", "experience": 5, "fee": 500, "languages": ["Kannada", "Tulu", "English"], "verified": True, "available": False},
    {"id": 4, "name": "Adv. Rajesh Kumar", "specialization": "Criminal", "city": "Bengaluru", "experience": 15, "fee": 1500, "languages": ["Hindi", "English", "Kannada"], "verified": True, "available": True},
    {"id": 5, "name": "Adv. Lakshmi Narayan", "specialization": "Civil", "city": "Mysuru", "experience": 10, "fee": 700, "languages": ["Kannada", "Tamil"], "verified": True, "available": True},
    {"id": 6, "name": "Adv. Farhan Sheikh", "specialization": "Corporate and Business", "city": "Bengaluru", "experience": 9, "fee": 1800, "languages": ["English", "Hindi", "Urdu"], "verified": True, "available": True},
    {"id": 7, "name": "Adv. Divya Prakash", "specialization": "Labour and Employment", "city": "Hubballi", "experience": 6, "fee": 450, "languages": ["Kannada", "English"], "verified": False, "available": True},
    {"id": 8, "name": "Adv. Karthik Reddy", "specialization": "Cybercrime and IT", "city": "Hyderabad", "experience": 7, "fee": 1200, "languages": ["Telugu", "English"], "verified": True, "available": True},
    {"id": 9, "name": "Adv. Savitha Hegde", "specialization": "Family and Divorce", "city": "Mangaluru", "experience": 3, "fee": 400, "languages": ["Kannada", "Tulu"], "verified": False, "available": True},
    {"id": 10, "name": "Adv. Mohan Das", "specialization": "Property and Land", "city": "Mysuru", "experience": 20, "fee": 2000, "languages": ["Kannada", "English"], "verified": True, "available": False},
]


@app.route("/")
def home():
    return "Nyaya Setu backend is running."


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "project": "Nyaya Setu"})


@app.route("/api/lawyers")
def lawyers():
    spec = request.args.get("specialization", "").strip().lower()
    city = request.args.get("city", "").strip().lower()
    min_exp = request.args.get("experience", default=0, type=int)
    max_fee = request.args.get("max_fee", type=int)
    sort = request.args.get("sort", "")

    results = []
    for lw in LAWYERS:
        if spec and lw["specialization"].lower() != spec:
            continue
        if city and city not in lw["city"].lower():
            continue
        if lw["experience"] < min_exp:
            continue
        if max_fee is not None and lw["fee"] > max_fee:
            continue
        results.append(lw)

    if sort == "experience":
        results.sort(key=lambda x: x["experience"], reverse=True)
    elif sort == "fee_low":
        results.sort(key=lambda x: x["fee"])

    return jsonify(results)


@app.route("/api/lawyers/<int:lawyer_id>")
def lawyer_detail(lawyer_id):
    for lw in LAWYERS:
        if lw["id"] == lawyer_id:
            return jsonify(lw)
    return jsonify({"error": "Lawyer not found"}), 404


import re
from datetime import date

APPOINTMENTS = []
TIME_SLOTS = ["10:00 AM", "11:00 AM", "12:00 PM", "2:00 PM", "3:00 PM", "4:00 PM", "5:00 PM"]


@app.route("/api/appointments", methods=["POST"])
def create_appointment():
    data = request.get_json(silent=True) or {}
    errors = {}

    lawyer = next((lw for lw in LAWYERS if lw["id"] == data.get("lawyer_id")), None)
    if lawyer is None:
        errors["lawyer_id"] = "Please choose a valid lawyer."
    elif not lawyer["available"]:
        errors["lawyer_id"] = "This lawyer is currently unavailable."

    name = str(data.get("client_name", "")).strip()
    if len(name) < 2:
        errors["client_name"] = "Please enter your full name."

    phone = re.sub(r"[\s-]", "", str(data.get("phone", "")))
    if not re.fullmatch(r"(\+91)?[6-9]\d{9}", phone):
        errors["phone"] = "Enter a valid 10-digit Indian mobile number."

    email = str(data.get("email", "")).strip()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        errors["email"] = "Enter a valid email address."

    try:
        appt_date = date.fromisoformat(str(data.get("date", "")))
        if appt_date < date.today():
            errors["date"] = "Please choose today or a future date."
    except ValueError:
        errors["date"] = "Please choose a valid date."

    slot = data.get("slot", "")
    if slot not in TIME_SLOTS:
        errors["slot"] = "Please choose a time slot."

    issue = str(data.get("issue", "")).strip()
    if len(issue) < 10:
        errors["issue"] = "Please describe your issue in at least 10 characters."
    elif len(issue) > 1000:
        errors["issue"] = "Please keep the description under 1000 characters."

    if errors:
        return jsonify({"errors": errors}), 400

    reference = f"NS-{len(APPOINTMENTS) + 1:04d}"
    APPOINTMENTS.append({
        "reference": reference,
        "lawyer_id": lawyer["id"],
        "client_name": name,
        "phone": phone,
        "email": email,
        "date": appt_date.isoformat(),
        "slot": slot,
        "issue": issue,
        "status": "Pending",
    })
    return jsonify({
        "reference": reference,
        "lawyer": lawyer["name"],
        "date": appt_date.isoformat(),
        "slot": slot,
    }), 201


# Temporary: lets you check bookings while developing. Will be admin-only later.
@app.route("/api/appointments", methods=["GET"])
def list_appointments():
    return jsonify(APPOINTMENTS)


if __name__ == "__main__":
    app.run(debug=True, port=5001)
