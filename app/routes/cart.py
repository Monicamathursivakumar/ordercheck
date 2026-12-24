import json
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models.core import Cart, CartItem, Product
from app.services.order_service import create_order

cart_bp = Blueprint("cart", __name__)


def get_cart():
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    if not cart:
        cart = Cart(user_id=current_user.id)
        db.session.add(cart)
        db.session.commit()
    return cart


@cart_bp.route("/cart")
@login_required
def view_cart():
    cart = get_cart()
    total = sum(item.product.unit_price_paise * item.quantity for item in cart.items)
    budget = current_user.department.budget
    return render_template("cart/index.html", cart=cart, total=total, budget=budget)


@cart_bp.route("/api/cart/items", methods=["POST"])
@login_required
def add_cart_item():
    data = request.get_json(silent=True) or request.form
    product_id = int(data.get("product_id", 0))
    quantity = int(data.get("quantity", 1))
    product = db.session.get(Product, product_id)
    if not product or not product.active:
        return jsonify({"error": "Product unavailable"}), 422
    if quantity <= 0:
        return jsonify({"error": "Quantity must be positive"}), 422
    if quantity > product.available_stock:
        return jsonify({"error": "Quantity exceeds available stock"}), 422
    cart = get_cart()
    item = CartItem.query.filter_by(cart_id=cart.id, product_id=product.id).first()
    if item:
        item.quantity = min(item.quantity + quantity, product.available_stock)
    else:
        db.session.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=quantity))
    db.session.commit()
    return jsonify({"ok": True, "count": sum(i.quantity for i in cart.items)}), 200


@cart_bp.route("/api/cart/items/<int:item_id>", methods=["PATCH", "DELETE"])
@login_required
def update_cart_item(item_id):
    item = db.session.get(CartItem, item_id)
    if not item or item.cart.user_id != current_user.id:
        return jsonify({"error": "Cart item not found"}), 404
    if request.method == "DELETE":
        db.session.delete(item)
        db.session.commit()
        return jsonify({"ok": True})
    quantity = int((request.get_json(silent=True) or {}).get("quantity", 0))
    if quantity <= 0 or quantity > item.product.available_stock:
        return jsonify({"error": "Quantity must be positive and within available stock"}), 422
    item.quantity = quantity
    db.session.commit()
    return jsonify({"ok": True})


@cart_bp.route("/cart/checkout", methods=["POST"])
@login_required
def checkout():
    cart = get_cart()
    if not cart.items:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("cart.view_cart"))
    justification = request.form.get("justification", "").strip()
    if len(justification) < 10:
        flash("Provide a meaningful business justification.", "danger")
        return redirect(url_for("cart.view_cart"))
    items = [{"product": i.product, "quantity": i.quantity} for i in cart.items]
    order, decision, code = create_order(current_user, items, justification, request.form.get("idempotency_key"))
    if code != 201:
        flash(str(decision), "danger")
        return redirect(url_for("cart.view_cart"))
    for item in list(cart.items):
        db.session.delete(item)
    db.session.commit()
    flash(f"Purchase {order.order_number} submitted: {order.status}.", "success")
    return redirect(url_for("orders.detail", order_id=order.id))
