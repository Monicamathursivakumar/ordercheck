from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user, login_user
from werkzeug.security import check_password_hash
from app.models.core import Product, Category, PurchaseOrder
from app.services.approval_service import evaluate
from app import db

api_bp = Blueprint("api", __name__, url_prefix="/api")


def json_error(message, code=400):
    return jsonify({"error": message}), code


@api_bp.route("/auth/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    from app.models.core import User
    user = User.query.filter_by(email=data.get("email", "").lower(), active=True).first()
    if not user or not check_password_hash(user.password_hash, data.get("password", "")):
        return json_error("Invalid credentials", 401)
    login_user(user)
    return jsonify({"ok": True, "user": {"id": user.id, "name": user.name, "role": user.role_name}})


@api_bp.route("/auth/me")
@login_required
def me():
    return jsonify({"id": current_user.id, "name": current_user.name,
                    "role": current_user.role_name, "department": current_user.department.name})


@api_bp.route("/products")
@login_required
def products():
    items = Product.query.filter_by(active=True).all()
    return jsonify([{"id": p.id, "name": p.name, "sku": p.sku, "brand": p.brand,
                     "price_paise": p.unit_price_paise, "available_stock": p.available_stock}
                    for p in items])


@api_bp.route("/products/<int:product_id>")
@login_required
def product(product_id):
    p = db.session.get(Product, product_id)
    if not p or not p.active:
        return json_error("Product not found", 404)
    return jsonify({"id": p.id, "name": p.name, "sku": p.sku, "brand": p.brand,
                    "price_paise": p.unit_price_paise, "available_stock": p.available_stock,
                    "warranty_months": p.warranty_months, "description": p.description})


@api_bp.route("/categories")
@login_required
def categories():
    return jsonify([{"id": c.id, "name": c.name} for c in Category.query.order_by(Category.name).all()])


@api_bp.route("/orders")
@login_required
def orders():
    query = PurchaseOrder.query
    if current_user.role_name == "Employee":
        query = query.filter_by(requester_id=current_user.id)
    elif current_user.role_name == "Manager":
        query = query.filter_by(department_id=current_user.department_id)
    return jsonify([{"id": o.id, "order_number": o.order_number, "status": o.status,
                     "total_paise": o.total_paise, "policy_version": o.policy_version}
                    for o in query.order_by(PurchaseOrder.created_at.desc()).all()])


@api_bp.route("/orders/<int:order_id>")
@login_required
def order_detail(order_id):
    o = db.session.get(PurchaseOrder, order_id)
    if not o:
        return json_error("Order not found", 404)
    if current_user.role_name == "Employee" and o.requester_id != current_user.id:
        return json_error("Permission denied", 403)
    if current_user.role_name == "Manager" and o.department_id != current_user.department_id:
        return json_error("Permission denied", 403)
    return jsonify({"id": o.id, "order_number": o.order_number, "status": o.status,
                    "total_paise": o.total_paise, "risk_score": o.risk_score,
                    "policy_version": o.policy_version})


@api_bp.route("/simulator/preview", methods=["POST"])
@login_required
def simulator_preview():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return json_error("A JSON object with amount_paise is required", 422)
    amount = data.get("amount_paise")
    if type(amount) is not int:
        return json_error("amount_paise must be an integer number of paise", 422)
    if amount <= 0:
        if amount < 0:
            return json_error("Amount cannot be negative", 422)
        return json_error("Purchase amount must be greater than zero", 422)
    risk_score = data.get("risk_score", 0)
    if type(risk_score) is not int or not 0 <= risk_score <= 100:
        return json_error("risk_score must be an integer from 0 to 100", 422)
    if not isinstance(data.get("split", False), bool) or not isinstance(
        data.get("duplicate", False), bool
    ):
        return json_error("split and duplicate must be booleans", 422)
    budget = current_user.department.budget
    result = evaluate(
        amount,
        bool(data.get("duplicate")),
        bool(data.get("split")),
        risk_score,
        available_budget_paise=budget.available_paise,
    )
    projected_remaining = max(0, budget.available_paise - amount)
    return jsonify({
        "mode": "Simulation",
        "amount_paise": amount,
        "available_budget_paise": budget.available_paise,
        "projected_remaining_paise": projected_remaining,
        **result,
    })


@api_bp.route("/analytics")
@login_required
def analytics():
    approved = PurchaseOrder.query.filter(PurchaseOrder.status.in_(["Approved", "Automatically Approved"])).count()
    rejected = PurchaseOrder.query.filter_by(status="Rejected").count()
    expenditure = db.session.query(db.func.sum(PurchaseOrder.total_paise)).filter(
        PurchaseOrder.status.in_(["Approved", "Automatically Approved"])
    ).scalar() or 0
    return jsonify({"approved": approved, "rejected": rejected, "expenditure_paise": expenditure})
