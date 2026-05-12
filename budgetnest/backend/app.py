import os
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, get_jwt_identity, jwt_required
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///budgetnest.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET_KEY"] = "budgetnest-change-me"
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

    transactions = db.relationship("Transaction", backref="user", lazy=True, cascade="all, delete-orphan")
    budgets = db.relationship("Budget", backref="user", lazy=True, cascade="all, delete-orphan")


class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    kind = db.Column(db.String(20), nullable=False)
    transaction_date = db.Column(db.String(40), default="")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)


class Budget(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(80), nullable=False)
    limit_amount = db.Column(db.Float, nullable=False)
    month = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)


def user_payload(user):
    return {"id": user.id, "name": user.name, "email": user.email}


def transaction_payload(transaction):
    return {
        "id": transaction.id,
        "title": transaction.title,
        "category": transaction.category,
        "amount": transaction.amount,
        "kind": transaction.kind,
        "transaction_date": transaction.transaction_date,
        "created_at": transaction.created_at.isoformat(),
    }


def budget_payload(budget):
    return {
        "id": budget.id,
        "category": budget.category,
        "limit_amount": budget.limit_amount,
        "month": budget.month,
        "created_at": budget.created_at.isoformat(),
    }


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "app": "BudgetNest"})


@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.get_json(force=True)
    if any(not data.get(field) for field in ["name", "email", "password"]):
        return jsonify({"message": "name, email and password are required"}), 400
    if User.query.filter_by(email=data["email"]).first():
        return jsonify({"message": "Email already registered"}), 409
    user = User(name=data["name"], email=data["email"], password_hash=generate_password_hash(data["password"]))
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


@app.route("/api/transactions", methods=["GET", "POST"])
@jwt_required()
def transactions():
    user_id = int(get_jwt_identity())
    if request.method == "POST":
        data = request.get_json(force=True)
        if any(not data.get(field) for field in ["title", "category", "amount", "kind"]):
            return jsonify({"message": "title, category, amount and kind are required"}), 400
        transaction = Transaction(
            title=data["title"],
            category=data["category"],
            amount=float(data["amount"]),
            kind=data["kind"],
            transaction_date=data.get("transaction_date", ""),
            user_id=user_id,
        )
        db.session.add(transaction)
        db.session.commit()
        return jsonify({"transaction": transaction_payload(transaction)}), 201

    items = Transaction.query.filter_by(user_id=user_id).order_by(Transaction.created_at.desc()).all()
    return jsonify({"transactions": [transaction_payload(item) for item in items]})


@app.route("/api/transactions/<int:transaction_id>", methods=["PUT", "DELETE"])
@jwt_required()
def transaction_detail(transaction_id):
    transaction = Transaction.query.get_or_404(transaction_id)
    if transaction.user_id != int(get_jwt_identity()):
        return jsonify({"message": "Forbidden"}), 403
    if request.method == "PUT":
        data = request.get_json(force=True)
        transaction.title = data.get("title", transaction.title)
        transaction.category = data.get("category", transaction.category)
        transaction.amount = float(data.get("amount", transaction.amount))
        transaction.kind = data.get("kind", transaction.kind)
        transaction.transaction_date = data.get("transaction_date", transaction.transaction_date)
        db.session.commit()
        return jsonify({"transaction": transaction_payload(transaction)})
    db.session.delete(transaction)
    db.session.commit()
    return jsonify({"message": "Deleted"})


@app.route("/api/budgets", methods=["GET", "POST"])
@jwt_required()
def budgets():
    user_id = int(get_jwt_identity())
    if request.method == "POST":
        data = request.get_json(force=True)
        if any(not data.get(field) for field in ["category", "limit_amount", "month"]):
            return jsonify({"message": "category, limit_amount and month are required"}), 400
        budget = Budget(
            category=data["category"],
            limit_amount=float(data["limit_amount"]),
            month=data["month"],
            user_id=user_id,
        )
        db.session.add(budget)
        db.session.commit()
        return jsonify({"budget": budget_payload(budget)}), 201

    items = Budget.query.filter_by(user_id=user_id).order_by(Budget.created_at.desc()).all()
    return jsonify({"budgets": [budget_payload(item) for item in items]})


@app.route("/api/budgets/<int:budget_id>", methods=["PUT", "DELETE"])
@jwt_required()
def budget_detail(budget_id):
    budget = Budget.query.get_or_404(budget_id)
    if budget.user_id != int(get_jwt_identity()):
        return jsonify({"message": "Forbidden"}), 403
    if request.method == "PUT":
        data = request.get_json(force=True)
        budget.category = data.get("category", budget.category)
        budget.limit_amount = float(data.get("limit_amount", budget.limit_amount))
        budget.month = data.get("month", budget.month)
        db.session.commit()
        return jsonify({"budget": budget_payload(budget)})
    db.session.delete(budget)
    db.session.commit()
    return jsonify({"message": "Deleted"})


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5002)), debug=True)
