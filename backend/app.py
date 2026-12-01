import os
from datetime import date

from flask import Flask, g, jsonify, request
from flask_cors import CORS

from auth import auth_bp, login_required
from extensions import db
from models import Appointment, LawyerProfile

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
# Set SECRET_KEY as an environment variable when you deploy. This default is for local development only.
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me-before-deploying")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "nyayasetu.db")
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
app.register_blueprint(auth_bp)

TIME_SLOTS = ["10:00 AM", "11:00 AM", "12:00 PM", "2:00 PM", "3:00 PM", "4:00 PM", "5:00 PM"]
ACTIVE = ("Pending", "Confirmed")  # statuses that occupy a time slot

SAMPLE_LAWYERS = [
    {"name": "Adv. Meera Rao", "specialization": "Family and Divorce", "city": "Mysuru", "experience": 12, "fee": 800, "languages": ["Kannada", "English"], "verified": True, "available": True},
    {"name": "Adv. Suresh Gowda", "specialization": "Property and Land", "city": "Bengaluru", "experience": 8, "fee": 600, "languages": ["Kannada", "English", "Hindi"], "verified": True, "available": True},
    {"name": "Adv. Anita Shetty", "specialization": "Consumer Protection", "city": "Mangaluru", "experience": 5, "fee": 500, "languages": ["Kannada", "Tulu", "English"], "verified": True, "available": False},
    {"name": "Adv. Rajesh Kumar", "specialization": "Criminal", "city": "Bengaluru", "experience": 15, "fee": 1500, "languages": ["Hindi", "English", "Kannada"], "verified": True, "available": True},
    {"name": "Adv. Lakshmi Narayan", "specialization": "Civil", "city": "Mysuru", "experience": 10, "fee": 700, "languages": ["Kannada", "Tamil"], "verified": True, "available": True},
    {"name": "Adv. Farhan Sheikh", "specialization": "Corporate and Business", "city": "Bengaluru", "experience": 9, "fee": 1800, "languages": ["English", "Hindi", "Urdu"], "verified": True, "available": True},
    {"name": "Adv. Divya Prakash", "specialization": "Labour and Employment", "city": "Hubballi", "experience": 6, "fee": 450, "languages": ["Kannada", "English"], "verified": False, "available": True},
    {"name": "Adv. Karthik Reddy", "specialization": "Cybercrime and IT", "city": "Hyderabad", "experience": 7, "fee": 1200, "languages": ["Telugu", "English"], "verified": True, "available": True},
    {"name": "Adv. Savitha Hegde", "specialization": "Family and Divorce", "city": "Mangaluru", "experience": 3, "fee": 400, "languages": ["Kannada", "Tulu"], "verified": False, "available": True},
    {"name": "Adv. Mohan Das", "specialization": "Property and Land", "city": "Mysuru", "experience": 20, "fee": 2000, "languages": ["Kannada", "English"], "verified": True, "available": False},
]


def seed_lawyers():
    """Fill the lawyers table with sample data the first time only."""
    if LawyerProfile.query.count() > 0:
        return
    for lw in SAMPLE_LAWYERS:
        db.session.add(LawyerProfile(
            name=lw["name"],
            specialization=lw["specialization"],
            city=lw["city"],
            experience=lw["experience"],
            fee=lw["fee"],
            languages=", ".join(lw["languages"]),
            verified=lw["verified"],
            available=lw["available"],
        ))
    db.session.commit()


with app.app_context():
    db.create_all()
    seed_lawyers()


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

    query = LawyerProfile.query
    if spec:
        query = query.filter(db.func.lower(LawyerProfile.specialization) == spec)
    if city:
        query = query.filter(db.func.lower(LawyerProfile.city).contains(city, autoescape=True))
    if min_exp:
        query = query.filter(LawyerProfile.experience >= min_exp)
    if max_fee is not None:
        query = query.filter(LawyerProfile.fee <= max_fee)

    if sort == "experience":
        query = query.order_by(LawyerProfile.experience.desc())
    elif sort == "fee_low":
        query = query.order_by(LawyerProfile.fee.asc())
    else:
        query = query.order_by(LawyerProfile.id.asc())

    return jsonify([lw.to_dict() for lw in query.all()])


@app.route("/api/lawyers/<int:lawyer_id>")
def lawyer_detail(lawyer_id):
    lawyer = db.session.get(LawyerProfile, lawyer_id)
    if lawyer is None:
        return jsonify({"error": "Lawyer not found"}), 404
    return jsonify(lawyer.to_dict())


@app.route("/api/lawyers/<int:lawyer_id>/booked")
def booked_slots(lawyer_id):
    """Time slots already taken for one lawyer on one day."""
    try:
        day = date.fromisoformat(request.args.get("date", ""))
    except ValueError:
        return jsonify({"error": "Invalid date."}), 400
    rows = Appointment.query.filter(
        Appointment.lawyer_id == lawyer_id,
        Appointment.date == day,
        Appointment.status.in_(ACTIVE),
    ).all()
    return jsonify({"booked": [r.slot for r in rows]})


@app.route("/api/appointments", methods=["POST"])
@login_required(roles=["client"])
def create_appointment():
    data = request.get_json(silent=True) or {}
    errors = {}

    lawyer_id = data.get("lawyer_id")
    lawyer = db.session.get(LawyerProfile, lawyer_id) if isinstance(lawyer_id, int) else None
    if lawyer is None:
        errors["lawyer_id"] = "Please choose a valid lawyer."
    elif not lawyer.available:
        errors["lawyer_id"] = "This lawyer is currently unavailable."

    appt_date = None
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

    if not errors:
        taken = Appointment.query.filter(
            Appointment.lawyer_id == lawyer.id,
            Appointment.date == appt_date,
            Appointment.slot == slot,
            Appointment.status.in_(ACTIVE),
        ).first()
        if taken:
            errors["slot"] = "That time slot is already booked. Please choose another."

    if errors:
        return jsonify({"errors": errors}), 400

    appt = Appointment(
        lawyer_id=lawyer.id,
        client_id=g.current_user.id,
        date=appt_date,
        slot=slot,
        issue=issue,
    )
    db.session.add(appt)
    db.session.flush()  # gives the new row its id
    appt.reference = f"NS-{appt.id:04d}"
    db.session.commit()

    return jsonify({
        "reference": appt.reference,
        "lawyer": lawyer.name,
        "date": appt.date.isoformat(),
        "slot": appt.slot,
    }), 201


@app.route("/api/appointments/mine")
@login_required(roles=["client"])
def my_appointments():
    rows = (
        Appointment.query.filter_by(client_id=g.current_user.id)
        .order_by(Appointment.date.desc(), Appointment.id.desc())
        .all()
    )
    return jsonify([r.to_dict() for r in rows])


@app.route("/api/appointments/<int:appt_id>/cancel", methods=["POST"])
@login_required(roles=["client"])
def cancel_appointment(appt_id):
    appt = db.session.get(Appointment, appt_id)
    # Same answer whether it doesn't exist or belongs to someone else.
    if appt is None or appt.client_id != g.current_user.id:
        return jsonify({"error": "Appointment not found."}), 404
    if appt.status not in ACTIVE:
        return jsonify({"error": "This appointment can no longer be cancelled."}), 400
    appt.status = "Cancelled"
    db.session.commit()
    return jsonify(appt.to_dict())


if __name__ == "__main__":
    app.run(debug=True, port=5001)
