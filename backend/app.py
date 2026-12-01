import os
from datetime import date

from flask import Flask, g, jsonify, request
from flask_cors import CORS
from werkzeug.security import generate_password_hash

from auth import auth_bp, login_required
from extensions import db
from models import Appointment, Complaint, LawyerProfile, Message, User

app = Flask(__name__)
# On the live site, only your own frontend may call the API (set FRONTEND_ORIGIN, no trailing slash).
FRONTEND_ORIGIN = os.environ.get("FRONTEND_ORIGIN", "").rstrip("/")
CORS(app, origins=[FRONTEND_ORIGIN] if FRONTEND_ORIGIN else "*")

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
# Set SECRET_KEY as an environment variable when you deploy. This default is for local development only.
IS_LIVE = bool(os.environ.get("DATABASE_URL"))  # the live site always sets DATABASE_URL
SECRET_KEY = os.environ.get("SECRET_KEY")
if IS_LIVE and not SECRET_KEY:
    raise RuntimeError("Set the SECRET_KEY environment variable before running the live site.")
app.config["SECRET_KEY"] = SECRET_KEY or "dev-only-change-me-before-deploying"
DATABASE_URL = os.environ.get("DATABASE_URL", "")
for prefix in ("postgres://", "postgresql://"):
    if DATABASE_URL.startswith(prefix):  # use the psycopg2 driver we install in requirements.txt
        DATABASE_URL = "postgresql+psycopg2://" + DATABASE_URL[len(prefix):]
        break
app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL or "sqlite:///" + os.path.join(BASE_DIR, "nyayasetu.db")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}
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


def bootstrap_admin():
    """Create the first admin from ADMIN_EMAIL and ADMIN_PASSWORD, if set and no such user exists."""
    email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    password = os.environ.get("ADMIN_PASSWORD", "")
    if not email or len(password) < 8:
        return
    if User.query.filter_by(email=email).first():
        return
    db.session.add(User(
        full_name=os.environ.get("ADMIN_NAME", "Administrator"),
        email=email,
        phone="9000000000",
        password_hash=generate_password_hash(password),
        role="admin",
    ))
    db.session.commit()


with app.app_context():
    db.create_all()
    seed_lawyers()
    bootstrap_admin()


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


SPECIALIZATIONS = [
    "Criminal", "Family and Divorce", "Property and Land", "Civil",
    "Corporate and Business", "Labour and Employment",
    "Consumer Protection", "Cybercrime and IT",
]


def _to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _my_profile():
    return LawyerProfile.query.filter_by(user_id=g.current_user.id).first()


@app.route("/api/lawyer/profile")
@login_required(roles=["lawyer"])
def get_my_profile():
    profile = _my_profile()
    return jsonify(profile.to_dict() if profile else None)


@app.route("/api/lawyer/profile", methods=["PUT"])
@login_required(roles=["lawyer"])
def save_my_profile():
    data = request.get_json(silent=True) or {}
    errors = {}

    name = str(data.get("name", "")).strip()
    if not 2 <= len(name) <= 90:
        errors["name"] = "Please enter your name (2 to 90 characters)."

    specialization = data.get("specialization", "")
    if specialization not in SPECIALIZATIONS:
        errors["specialization"] = "Please choose your main practice area."

    city = str(data.get("city", "")).strip()
    if not 2 <= len(city) <= 60:
        errors["city"] = "Please enter your city."

    experience = _to_int(data.get("experience"))
    if experience is None or not 0 <= experience <= 60:
        errors["experience"] = "Enter your years of experience (0 to 60)."

    fee = _to_int(data.get("fee"))
    if fee is None or not 0 <= fee <= 100000:
        errors["fee"] = "Enter your consultation fee in rupees (0 to 100000)."

    languages = [x.strip() for x in str(data.get("languages", "")).split(",") if x.strip()]
    if not languages or len(", ".join(languages)) > 200:
        errors["languages"] = "Enter at least one language, separated by commas."

    available = data.get("available", True) is True

    if errors:
        return jsonify({"errors": errors}), 400

    if not name.lower().startswith("adv"):
        name = "Adv. " + name

    profile = _my_profile()
    created = profile is None
    if created:
        # New profiles always start unverified. Only an admin can change that.
        profile = LawyerProfile(user_id=g.current_user.id, verified=False)
        db.session.add(profile)

    profile.name = name
    profile.specialization = specialization
    profile.city = city
    profile.experience = experience
    profile.fee = fee
    profile.languages = ", ".join(languages)
    profile.available = available
    db.session.commit()

    return jsonify(profile.to_dict()), (201 if created else 200)


@app.route("/api/lawyer/appointments")
@login_required(roles=["lawyer"])
def lawyer_appointments():
    profile = _my_profile()
    if profile is None:
        return jsonify([])

    rows = (
        Appointment.query.filter_by(lawyer_id=profile.id)
        .order_by(Appointment.date.asc(), Appointment.id.asc())
        .all()
    )
    client_ids = {r.client_id for r in rows}
    clients = {u.id: u for u in User.query.filter(User.id.in_(client_ids)).all()} if client_ids else {}

    out = []
    for r in rows:
        client = clients.get(r.client_id)
        item = {
            "id": r.id,
            "reference": r.reference,
            "date": r.date.isoformat(),
            "slot": r.slot,
            "issue": r.issue,
            "status": r.status,
            "client_name": client.full_name if client else "Client",
        }
        # Contact details are shared only after the lawyer accepts.
        if r.status == "Confirmed" and client:
            item["client_phone"] = client.phone
            item["client_email"] = client.email
        out.append(item)
    return jsonify(out)


@app.route("/api/lawyer/appointments/<int:appt_id>/respond", methods=["POST"])
@login_required(roles=["lawyer"])
def respond_to_appointment(appt_id):
    profile = _my_profile()
    appt = db.session.get(Appointment, appt_id)
    # Same answer whether it doesn't exist or belongs to another lawyer.
    if profile is None or appt is None or appt.lawyer_id != profile.id:
        return jsonify({"error": "Appointment not found."}), 404

    action = (request.get_json(silent=True) or {}).get("action")
    if action not in ("confirm", "decline"):
        return jsonify({"error": "Invalid action."}), 400
    if appt.status != "Pending":
        return jsonify({"error": "This request has already been answered or cancelled."}), 400

    appt.status = "Confirmed" if action == "confirm" else "Declined"
    db.session.commit()
    return jsonify({"id": appt.id, "status": appt.status})


@app.route("/api/complaints", methods=["POST"])
@login_required(roles=["client"])
def file_complaint():
    data = request.get_json(silent=True) or {}

    appt_id = data.get("appointment_id")
    appt = db.session.get(Appointment, appt_id) if isinstance(appt_id, int) else None
    if appt is None or appt.client_id != g.current_user.id:
        return jsonify({"error": "Appointment not found."}), 404
    if appt.status != "Confirmed":
        return jsonify({"error": "You can report a lawyer only after they have accepted your appointment."}), 400

    details = str(data.get("details", "")).strip()
    if len(details) < 20:
        return jsonify({"errors": {"details": "Please describe the problem in at least 20 characters."}}), 400
    if len(details) > 1000:
        return jsonify({"errors": {"details": "Please keep it under 1000 characters."}}), 400

    if Complaint.query.filter_by(appointment_id=appt.id).first():
        return jsonify({"error": "You have already reported this appointment."}), 409

    db.session.add(Complaint(
        appointment_id=appt.id,
        client_id=g.current_user.id,
        lawyer_id=appt.lawyer_id,
        details=details,
    ))
    db.session.commit()
    return jsonify({"ok": True}), 201


@app.route("/api/admin/stats")
@login_required(roles=["admin"])
def admin_stats():
    users = {role: User.query.filter_by(role=role).count() for role in ("client", "lawyer", "admin")}
    total = LawyerProfile.query.count()
    verified = LawyerProfile.query.filter_by(verified=True).count()
    appts = {s: Appointment.query.filter_by(status=s).count() for s in ("Pending", "Confirmed", "Declined", "Cancelled")}
    return jsonify({
        "users": users,
        "lawyers": {"total": total, "verified": verified, "pending": total - verified},
        "appointments": {**appts, "total": sum(appts.values())},
        "open_complaints": Complaint.query.filter_by(status="Open").count(),
    })


@app.route("/api/admin/lawyers")
@login_required(roles=["admin"])
def admin_lawyers():
    rows = LawyerProfile.query.order_by(LawyerProfile.verified.asc(), LawyerProfile.id.asc()).all()
    user_ids = {r.user_id for r in rows if r.user_id}
    emails = {u.id: u.email for u in User.query.filter(User.id.in_(user_ids)).all()} if user_ids else {}
    out = []
    for r in rows:
        item = r.to_dict()
        item["account_email"] = emails.get(r.user_id) if r.user_id else None
        out.append(item)
    return jsonify(out)


@app.route("/api/admin/lawyers/<int:lawyer_id>/verify", methods=["POST"])
@login_required(roles=["admin"])
def admin_verify_lawyer(lawyer_id):
    lawyer = db.session.get(LawyerProfile, lawyer_id)
    if lawyer is None:
        return jsonify({"error": "Lawyer not found."}), 404
    flag = (request.get_json(silent=True) or {}).get("verified")
    if not isinstance(flag, bool):
        return jsonify({"error": "Invalid request."}), 400
    lawyer.verified = flag
    db.session.commit()
    return jsonify(lawyer.to_dict())


@app.route("/api/admin/users")
@login_required(roles=["admin"])
def admin_users():
    rows = User.query.order_by(User.id.desc()).all()
    return jsonify([
        {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        }
        for u in rows
    ])


@app.route("/api/admin/complaints")
@login_required(roles=["admin"])
def admin_complaints():
    rows = Complaint.query.order_by(Complaint.id.desc()).all()
    rows.sort(key=lambda c: 0 if c.status == "Open" else 1)

    clients = {u.id: u.full_name for u in User.query.filter(User.id.in_({c.client_id for c in rows})).all()} if rows else {}
    lawyers = {l.id: l.name for l in LawyerProfile.query.filter(LawyerProfile.id.in_({c.lawyer_id for c in rows})).all()} if rows else {}
    appts = {a.id: a.reference for a in Appointment.query.filter(Appointment.id.in_({c.appointment_id for c in rows})).all()} if rows else {}

    return jsonify([
        {
            "id": c.id,
            "status": c.status,
            "details": c.details,
            "admin_note": c.admin_note,
            "client_name": clients.get(c.client_id, "Client"),
            "lawyer_name": lawyers.get(c.lawyer_id, "Lawyer"),
            "reference": appts.get(c.appointment_id, ""),
            "created_at": c.created_at.isoformat() if c.created_at else None,
        }
        for c in rows
    ])


@app.route("/api/admin/complaints/<int:complaint_id>/resolve", methods=["POST"])
@login_required(roles=["admin"])
def admin_resolve_complaint(complaint_id):
    complaint = db.session.get(Complaint, complaint_id)
    if complaint is None:
        return jsonify({"error": "Complaint not found."}), 404
    if complaint.status != "Open":
        return jsonify({"error": "This complaint has already been closed."}), 400

    data = request.get_json(silent=True) or {}
    action = data.get("action")
    if action not in ("resolve", "dismiss"):
        return jsonify({"error": "Invalid action."}), 400

    complaint.status = "Resolved" if action == "resolve" else "Dismissed"
    complaint.admin_note = str(data.get("note", "")).strip()[:300]
    db.session.commit()
    return jsonify({"id": complaint.id, "status": complaint.status})


MAX_MESSAGES_PER_APPOINTMENT = 500


def _chat_appointment(appt_id):
    """Return the appointment only if the logged-in user is the client or the lawyer on it."""
    appt = db.session.get(Appointment, appt_id)
    if appt is None:
        return None
    if appt.client_id == g.current_user.id:
        return appt
    lawyer = db.session.get(LawyerProfile, appt.lawyer_id)
    if lawyer is not None and lawyer.user_id == g.current_user.id:
        return appt
    return None


@app.route("/api/appointments/<int:appt_id>/messages")
@login_required(roles=["client", "lawyer"])
def get_messages(appt_id):
    appt = _chat_appointment(appt_id)
    if appt is None:
        return jsonify({"error": "Conversation not found."}), 404

    after = request.args.get("after", default=0, type=int)
    rows = (
        Message.query.filter(Message.appointment_id == appt.id, Message.id > after)
        .order_by(Message.id.asc())
        .all()
    )

    if g.current_user.role == "client":
        other_name = appt.lawyer.name
    else:
        client = db.session.get(User, appt.client_id)
        other_name = client.full_name if client else "Client"

    return jsonify({
        "messages": [m.to_dict(g.current_user.id) for m in rows],
        "can_send": appt.status == "Confirmed",
        "other_name": other_name,
        "reference": appt.reference,
        "date": appt.date.isoformat(),
        "slot": appt.slot,
        "status": appt.status,
    })


@app.route("/api/appointments/<int:appt_id>/messages", methods=["POST"])
@login_required(roles=["client", "lawyer"])
def send_message(appt_id):
    appt = _chat_appointment(appt_id)
    if appt is None:
        return jsonify({"error": "Conversation not found."}), 404
    if appt.status != "Confirmed":
        return jsonify({"error": "Messaging is open only for confirmed appointments."}), 400

    body = str((request.get_json(silent=True) or {}).get("body", "")).strip()
    if not body:
        return jsonify({"errors": {"body": "Please type a message."}}), 400
    if len(body) > 1000:
        return jsonify({"errors": {"body": "Please keep messages under 1000 characters."}}), 400
    if Message.query.filter_by(appointment_id=appt.id).count() >= MAX_MESSAGES_PER_APPOINTMENT:
        return jsonify({"error": "This conversation has reached its message limit."}), 400

    msg = Message(appointment_id=appt.id, sender_id=g.current_user.id, body=body)
    db.session.add(msg)
    db.session.commit()
    return jsonify(msg.to_dict(g.current_user.id)), 201


if __name__ == "__main__":
    app.run(debug=True, port=5001)
