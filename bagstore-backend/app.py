import os
from datetime import datetime

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
CORS(app)

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///bagstore.db")

if DATABASE_URL.startswith("mysql://"):
    DATABASE_URL = DATABASE_URL.replace("mysql://", "mysql+pymysql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Product(db.Model):
    id = db.Column(db.String(20), primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, nullable=False)
    image = db.Column(db.String(255), nullable=False)


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.String(20), nullable=False)
    product_name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    payment_method = db.Column(db.String(50), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    order_date = db.Column(db.String(50), nullable=False)


DEFAULT_PRODUCTS = [
    {
        "id": "B001",
        "name": "Leather Handbag",
        "price": 1200,
        "stock": 10,
        "image": "images/leather_handbag.jpg",
    },
    {
        "id": "B002",
        "name": "School Backpack",
        "price": 850,
        "stock": 15,
        "image": "images/school_backpack.jpg",
    },
    {
        "id": "B003",
        "name": "Sling Bag",
        "price": 650,
        "stock": 20,
        "image": "images/sling_bag.jpg",
    },
    {
        "id": "B004",
        "name": "Travel Bag",
        "price": 1800,
        "stock": 8,
        "image": "images/travel_bag.jpg",
    },
]


def seed_products():
    if Product.query.count() == 0:
        for item in DEFAULT_PRODUCTS:
            product = Product(
                id=item["id"],
                name=item["name"],
                price=item["price"],
                stock=item["stock"],
                image=item["image"],
            )
            db.session.add(product)

        db.session.commit()


@app.route("/")
def home():
    return jsonify({
        "status": "success",
        "message": "Bag Store Backend is running"
    })


@app.route("/products", methods=["GET"])
def get_products():
    products = Product.query.all()

    result = []

    for product in products:
        result.append({
            "id": product.id,
            "name": product.name,
            "price": product.price,
            "stock": product.stock,
            "image": product.image,
        })

    return jsonify(result)


@app.route("/orders", methods=["GET"])
def get_orders():
    orders = Order.query.order_by(Order.id.desc()).all()

    result = []

    for order in orders:
        result.append({
            "id": order.id,
            "product_id": order.product_id,
            "product_name": order.product_name,
            "quantity": order.quantity,
            "payment_method": order.payment_method,
            "total_amount": order.total_amount,
            "order_date": order.order_date,
        })

    return jsonify(result)


@app.route("/order", methods=["POST"])
def place_order():
    data = request.get_json()

    if not data:
        return jsonify({
            "status": "error",
            "message": "No data received"
        }), 400

    product_id = data.get("product_id")
    quantity = data.get("quantity")
    payment_method = data.get("payment_method", "Cash")

    try:
        quantity = int(quantity)

        if quantity <= 0:
            return jsonify({
                "status": "error",
                "message": "Quantity must be greater than 0"
            }), 400

    except Exception:
        return jsonify({
            "status": "error",
            "message": "Invalid quantity"
        }), 400

    product = db.session.get(Product, product_id)

    if not product:
        return jsonify({
            "status": "error",
            "message": "Product not found"
        }), 404

    if quantity > product.stock:
        return jsonify({
            "status": "error",
            "message": "Not enough stock"
        }), 400

    total_amount = product.price * quantity

    product.stock -= quantity

    order = Order(
        product_id=product.id,
        product_name=product.name,
        quantity=quantity,
        payment_method=payment_method,
        total_amount=total_amount,
        order_date=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )

    db.session.add(order)
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Order placed successfully",
        "total_amount": total_amount
    })


@app.route("/admin/update", methods=["POST"])
def admin_update():
    data = request.get_json()

    if not data:
        return jsonify({
            "status": "error",
            "message": "No data received"
        }), 400

    product_id = data.get("product_id")
    product = db.session.get(Product, product_id)

    if not product:
        return jsonify({
            "status": "error",
            "message": "Item not found"
        }), 404

    try:
        if data.get("new_price") not in [None, ""]:
            product.price = float(data.get("new_price"))

        if data.get("add_stock") not in [None, ""]:
            product.stock += int(data.get("add_stock"))

        if data.get("new_image") not in [None, ""]:
            product.image = data.get("new_image")

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": f"Updated {product.name}!"
        }), 200

    except Exception as e:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": f"Server error: {str(e)}"
        }), 500


@app.route("/admin/set-stock", methods=["POST"])
def admin_set_stock():
    data = request.get_json()

    if not data:
        return jsonify({
            "status": "error",
            "message": "No data received"
        }), 400

    product_id = data.get("product_id")
    new_stock = data.get("new_stock")

    product = db.session.get(Product, product_id)

    if not product:
        return jsonify({
            "status": "error",
            "message": "Product not found"
        }), 404

    try:
        product.stock = int(new_stock)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": f"Stock updated for {product.name}"
        })

    except Exception as e:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


with app.app_context():
    db.create_all()
    seed_products()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
    # 