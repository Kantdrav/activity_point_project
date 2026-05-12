import os
from datetime import datetime, timedelta, timezone

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, get_jwt_identity, jwt_required
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///skillbridge.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET_KEY"] = "skillbridge-change-me"
app.config["JSON_SORT_KEYS"] = False

CORS(app)
db = SQLAlchemy(app)
jwt = JWTManager(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    applications = db.relationship("Application", backref="user", lazy=True, cascade="all, delete-orphan")


class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(40), default="Applied")
    deadline = db.Column(db.String(40), nullable=True)
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)


def user_payload(user):
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
    }


def application_payload(application):
    return {
        "id": application.id,
        "company": application.company,
        "role": application.role,
        "status": application.status,
        "deadline": application.deadline,
        "notes": application.notes,
        "created_at": application.created_at.isoformat(),
    }


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "app": "SkillBridge"})


@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.get_json(force=True)
    required = ["name", "email", "password"]
    if any(not data.get(field) for field in required):
        return jsonify({"message": "name, email and password are required"}), 400
    if User.query.filter_by(email=data["email"]).first():
        return jsonify({"message": "Email already registered"}), 409

    user = User(
        name=data["name"],
        email=data["email"],
        password_hash=generate_password_hash(data["password"]),
    )
    db.session.add(user)
    db.session.commit()
    token = create_access_token(identity=str(user.id), expires_delta=timedelta(days=1))
    return jsonify({"user": user_payload(user), "access_token": token}), 201


@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json(force=True)
    user = User.query.filter_by(email=data.get("email", "")).first()
    if not user or not check_password_hash(user.password_hash, data.get("password", "")):
        return jsonify({"message": "Invalid credentials"}), 401
    token = create_access_token(identity=str(user.id), expires_delta=timedelta(days=1))
    return jsonify({"user": user_payload(user), "access_token": token})


@app.route("/api/me")
@jwt_required()
def me():
    user = User.query.get_or_404(int(get_jwt_identity()))
    return jsonify({"user": user_payload(user)})


@app.route("/api/applications", methods=["GET", "POST"])
@jwt_required()
def applications():
    user_id = int(get_jwt_identity())
    if request.method == "POST":
        data = request.get_json(force=True)
        if not data.get("company") or not data.get("role"):
            return jsonify({"message": "company and role are required"}), 400
        application = Application(
            company=data["company"],
            role=data["role"],
            status=data.get("status", "Applied"),
            deadline=data.get("deadline", ""),
            notes=data.get("notes", ""),
            user_id=user_id,
        )
        db.session.add(application)
        db.session.commit()
        return jsonify({"application": application_payload(application)}), 201

    items = Application.query.filter_by(user_id=user_id).order_by(Application.created_at.desc()).all()
    return jsonify({"applications": [application_payload(item) for item in items]})


@app.route("/api/applications/<int:application_id>", methods=["PUT", "DELETE"])
@jwt_required()
def application_detail(application_id):
    application = Application.query.get_or_404(application_id)
    if application.user_id != int(get_jwt_identity()):
        return jsonify({"message": "Forbidden"}), 403

    if request.method == "PUT":
        data = request.get_json(force=True)
        application.company = data.get("company", application.company)
        application.role = data.get("role", application.role)
        application.status = data.get("status", application.status)
        application.deadline = data.get("deadline", application.deadline)
        application.notes = data.get("notes", application.notes)
        db.session.commit()
        return jsonify({"application": application_payload(application)})

    db.session.delete(application)
    db.session.commit()
    return jsonify({"message": "Deleted"})


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5001)), debug=True)
