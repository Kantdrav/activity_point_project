import os
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, get_jwt_identity, jwt_required
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///civicconnect.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET_KEY"] = "civicconnect-change-me"
app.config["JSON_SORT_KEYS"] = False

CORS(app)
db = SQLAlchemy(app)
jwt = JWTManager(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(40), default="member")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    events = db.relationship("Event", backref="organizer", lazy=True, cascade="all, delete-orphan")
    registrations = db.relationship("Registration", backref="user", lazy=True, cascade="all, delete-orphan")


class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(140), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    venue = db.Column(db.String(140), nullable=False)
    starts_at = db.Column(db.String(40), nullable=False)
    description = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    organizer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    registrations = db.relationship("Registration", backref="event", lazy=True, cascade="all, delete-orphan")


class Registration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    status = db.Column(db.String(30), default="Registered")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey("event.id"), nullable=False)


def user_payload(user):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


def event_payload(event):
    return {
        "id": event.id,
        "title": event.title,
        "category": event.category,
        "venue": event.venue,
        "starts_at": event.starts_at,
        "description": event.description,
        "organizer_id": event.organizer_id,
        "created_at": event.created_at.isoformat(),
    }


def registration_payload(registration):
    return {
        "id": registration.id,
        "status": registration.status,
        "event_id": registration.event_id,
        "user_id": registration.user_id,
        "created_at": registration.created_at.isoformat(),
    }


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "app": "CivicConnect"})


@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.get_json(force=True)
    if any(not data.get(field) for field in ["name", "email", "password"]):
        return jsonify({"message": "name, email and password are required"}), 400
    if User.query.filter_by(email=data["email"]).first():
        return jsonify({"message": "Email already registered"}), 409
    user = User(
        name=data["name"],
        email=data["email"],
        password_hash=generate_password_hash(data["password"]),
        role=data.get("role", "member"),
    )
    db.session.add(user)
    db.session.commit()
    token = create_access_token(identity=str(user.id))
    return jsonify({"user": user_payload(user), "access_token": token}), 201


@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json(force=True)
    user = User.query.filter_by(email=data.get("email", "")).first()
    if not user or not check_password_hash(user.password_hash, data.get("password", "")):
        return jsonify({"message": "Invalid credentials"}), 401
    token = create_access_token(identity=str(user.id))
    return jsonify({"user": user_payload(user), "access_token": token})


@app.route("/api/me")
@jwt_required()
def me():
    user = User.query.get_or_404(int(get_jwt_identity()))
    return jsonify({"user": user_payload(user)})


@app.route("/api/events", methods=["GET", "POST"])
@jwt_required()
def events():
    user_id = int(get_jwt_identity())
    if request.method == "POST":
        data = request.get_json(force=True)
        if any(not data.get(field) for field in ["title", "category", "venue", "starts_at"]):
            return jsonify({"message": "title, category, venue and starts_at are required"}), 400
        event = Event(
            title=data["title"],
            category=data["category"],
            venue=data["venue"],
            starts_at=data["starts_at"],
            description=data.get("description", ""),
            organizer_id=user_id,
        )
        db.session.add(event)
        db.session.commit()
        return jsonify({"event": event_payload(event)}), 201

    items = Event.query.order_by(Event.created_at.desc()).all()
    return jsonify({"events": [event_payload(item) for item in items]})


@app.route("/api/events/<int:event_id>", methods=["PUT", "DELETE"])
@jwt_required()
def event_detail(event_id):
    event = Event.query.get_or_404(event_id)
    if event.organizer_id != int(get_jwt_identity()):
        return jsonify({"message": "Only the organizer can change this event"}), 403
    if request.method == "PUT":
        data = request.get_json(force=True)
        event.title = data.get("title", event.title)
        event.category = data.get("category", event.category)
        event.venue = data.get("venue", event.venue)
        event.starts_at = data.get("starts_at", event.starts_at)
        event.description = data.get("description", event.description)
        db.session.commit()
        return jsonify({"event": event_payload(event)})
    db.session.delete(event)
    db.session.commit()
    return jsonify({"message": "Deleted"})


@app.route("/api/registrations", methods=["GET", "POST"])
@jwt_required()
def registrations():
    user_id = int(get_jwt_identity())
    if request.method == "POST":
        data = request.get_json(force=True)
        event = Event.query.get_or_404(int(data.get("event_id", 0)))
        existing = Registration.query.filter_by(user_id=user_id, event_id=event.id).first()
        if existing:
            return jsonify({"message": "Already registered"}), 409
        registration = Registration(user_id=user_id, event_id=event.id)
        db.session.add(registration)
        db.session.commit()
        return jsonify({"registration": registration_payload(registration)}), 201

    items = Registration.query.filter_by(user_id=user_id).order_by(Registration.created_at.desc()).all()
    return jsonify({"registrations": [registration_payload(item) for item in items]})


@app.route("/api/registrations/<int:registration_id>", methods=["DELETE"])
@jwt_required()
def registration_detail(registration_id):
    registration = Registration.query.get_or_404(registration_id)
    if registration.user_id != int(get_jwt_identity()):
        return jsonify({"message": "Forbidden"}), 403
    db.session.delete(registration)
    db.session.commit()
    return jsonify({"message": "Deleted"})


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5003)), debug=True)
