import os
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, get_jwt_identity, jwt_required
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///farm2home.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET_KEY"] = "farm2home-change-me"
app.config["JSON_SORT_KEYS"] = False

CORS(app)
db = SQLAlchemy(app)
jwt = JWTManager(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(40), default="buyer")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    products = db.relationship("Product", backref="seller", lazy=True, cascade="all, delete-orphan")
    orders = db.relationship("Order", backref="buyer", lazy=True, cascade="all, delete-orphan")


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, nullable=False)
    description = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    seller_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    orders = db.relationship("Order", backref="product", lazy=True, cascade="all, delete-orphan")


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    quantity = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(30), default="Placed")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    buyer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)


def user_payload(user):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


def product_payload(product):
    return {
        "id": product.id,
        "name": product.name,
        "category": product.category,
        "price": product.price,
        "stock": product.stock,
        "description": product.description,
        "seller_id": product.seller_id,
        "created_at": product.created_at.isoformat(),
    }


def order_payload(order):
    return {
        "id": order.id,
        "quantity": order.quantity,
        "status": order.status,
        "buyer_id": order.buyer_id,
        "product_id": order.product_id,
        "created_at": order.created_at.isoformat(),
    }


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "app": "Farm2Home"})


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
        role=data.get("role", "buyer"),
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


@app.route("/api/products", methods=["GET", "POST"])
@jwt_required()
def products():
    user_id = int(get_jwt_identity())
    if request.method == "POST":
        data = request.get_json(force=True)
        if any(not data.get(field) for field in ["name", "category", "price", "stock"]):
            return jsonify({"message": "name, category, price and stock are required"}), 400
        product = Product(
            name=data["name"],
            category=data["category"],
            price=float(data["price"]),
            stock=int(data["stock"]),
            description=data.get("description", ""),
            seller_id=user_id,
        )
        db.session.add(product)
        db.session.commit()
        return jsonify({"product": product_payload(product)}), 201

    items = Product.query.order_by(Product.created_at.desc()).all()
    return jsonify({"products": [product_payload(item) for item in items]})


@app.route("/api/products/<int:product_id>", methods=["PUT", "DELETE"])
@jwt_required()
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    if product.seller_id != int(get_jwt_identity()):
        return jsonify({"message": "Only the seller can change this product"}), 403
    if request.method == "PUT":
        data = request.get_json(force=True)
        product.name = data.get("name", product.name)
        product.category = data.get("category", product.category)
        product.price = float(data.get("price", product.price))
        product.stock = int(data.get("stock", product.stock))
        product.description = data.get("description", product.description)
        db.session.commit()
        return jsonify({"product": product_payload(product)})
    db.session.delete(product)
    db.session.commit()
    return jsonify({"message": "Deleted"})


@app.route("/api/orders", methods=["GET", "POST"])
@jwt_required()
def orders():
    buyer_id = int(get_jwt_identity())
    if request.method == "POST":
        data = request.get_json(force=True)
        product = Product.query.get_or_404(int(data.get("product_id", 0)))
        quantity = int(data.get("quantity", 1))
        if quantity < 1:
            return jsonify({"message": "quantity must be at least 1"}), 400
        if product.stock < quantity:
            return jsonify({"message": "Not enough stock"}), 400
        product.stock -= quantity
        order = Order(buyer_id=buyer_id, product_id=product.id, quantity=quantity)
        db.session.add(order)
        db.session.commit()
        return jsonify({"order": order_payload(order)}), 201

    items = Order.query.filter_by(buyer_id=buyer_id).order_by(Order.created_at.desc()).all()
    return jsonify({"orders": [order_payload(item) for item in items]})


@app.route("/api/orders/<int:order_id>", methods=["PUT", "DELETE"])
@jwt_required()
def order_detail(order_id):
    order = Order.query.get_or_404(order_id)
    if order.buyer_id != int(get_jwt_identity()):
        return jsonify({"message": "Forbidden"}), 403
    if request.method == "PUT":
        data = request.get_json(force=True)
        order.status = data.get("status", order.status)
        db.session.commit()
        return jsonify({"order": order_payload(order)})
    db.session.delete(order)
    db.session.commit()
    return jsonify({"message": "Deleted"})


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5004)), debug=True)
