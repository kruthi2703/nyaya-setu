from datetime import datetime, timezone

from extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(15), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False, default="client")  # client, lawyer or admin
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "role": self.role,
        }


class LawyerProfile(db.Model):
    __tablename__ = "lawyer_profiles"

    id = db.Column(db.Integer, primary_key=True)
    # Linked to a lawyer's login account. Empty for the sample lawyers.
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=True)
    name = db.Column(db.String(100), nullable=False)
    specialization = db.Column(db.String(50), nullable=False)
    city = db.Column(db.String(60), nullable=False)
    experience = db.Column(db.Integer, nullable=False, default=0)
    fee = db.Column(db.Integer, nullable=False, default=0)
    languages = db.Column(db.String(200), nullable=False, default="")
    verified = db.Column(db.Boolean, nullable=False, default=False)
    available = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "specialization": self.specialization,
            "city": self.city,
            "experience": self.experience,
            "fee": self.fee,
            "languages": [x.strip() for x in self.languages.split(",") if x.strip()],
            "verified": self.verified,
            "available": self.available,
        }


class Appointment(db.Model):
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(12), unique=True)
    lawyer_id = db.Column(db.Integer, db.ForeignKey("lawyer_profiles.id"), nullable=False, index=True)
    client_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    date = db.Column(db.Date, nullable=False)
    slot = db.Column(db.String(12), nullable=False)
    issue = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(12), nullable=False, default="Pending")  # Pending, Confirmed, Declined, Cancelled
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    lawyer = db.relationship("LawyerProfile")

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "lawyer_id": self.lawyer_id,
            "lawyer_name": self.lawyer.name,
            "specialization": self.lawyer.specialization,
            "date": self.date.isoformat(),
            "slot": self.slot,
            "issue": self.issue,
            "status": self.status,
        }


class Complaint(db.Model):
    __tablename__ = "complaints"

    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id"), unique=True, nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    lawyer_id = db.Column(db.Integer, db.ForeignKey("lawyer_profiles.id"), nullable=False)
    details = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(10), nullable=False, default="Open")  # Open, Resolved, Dismissed
    admin_note = db.Column(db.String(300), nullable=False, default="")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class Message(db.Model):
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id"), nullable=False, index=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self, viewer_id):
        stamp = self.created_at.replace(tzinfo=None).isoformat() + "Z"  # stored in UTC
        return {
            "id": self.id,
            "mine": self.sender_id == viewer_id,
            "body": self.body,
            "created_at": stamp,
        }
