import re

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models.core import Product, Department, Category, User, PurchasePolicy, AuditLog, PurchaseOrder
from app.services.order_service import add_audit
from app.money import parse_inr_to_paise
from app.services.policy_simulation import (
    PolicySnapshot,
    policy_snapshot,
    simulate_policy_impact,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_only():
    return current_user.is_authenticated and current_user.role_name == "Administrator"


def _positive_integer(form, field, label, maximum=None):
    value = form.get(field, "").strip()
    if not re.fullmatch(r"\d+", value):
        raise ValueError(f"{label} must be a positive whole number.")
    number = int(value)
    if number <= 0 or (maximum is not None and number > maximum):
        raise ValueError(f"{label} is outside its allowed range.")
    return number


def _policy_values(form, version):
    auto_limit = parse_inr_to_paise(form.get("auto_limit"))
    senior_limit = parse_inr_to_paise(form.get("senior_limit"))
    if auto_limit <= 0 or senior_limit < auto_limit:
        raise ValueError(
            "Senior threshold must be positive and greater than or equal to the automatic threshold."
        )
    return PolicySnapshot(
        version=version,
        auto_limit_paise=auto_limit,
        senior_limit_paise=senior_limit,
        split_window_hours=_positive_integer(
            form, "split_window", "Split window", maximum=8760
        ),
        duplicate_window_hours=_positive_integer(
            form, "duplicate_window", "Duplicate window", maximum=8760
        ),
        high_risk_threshold=_positive_integer(
            form, "risk_threshold", "High-risk threshold", maximum=100
        ),
    )


@admin_bp.route("/products", methods=["GET", "POST"])
@login_required
def products():
    if not admin_only():
        flash("Administrator access required.", "danger")
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        try:
            price_paise = parse_inr_to_paise(request.form.get("price"))
            if price_paise <= 0:
                raise ValueError("Product price must be greater than zero.")
        except ValueError as error:
            flash(str(error), "danger")
            return redirect(url_for("admin.products"))
        product = Product(
            name=request.form["name"], sku=request.form["sku"], brand=request.form["brand"],
            category_id=int(request.form["category_id"]), description=request.form["description"],
            unit_price_paise=price_paise,
            physical_stock=int(request.form["stock"]), active=True
        )
        db.session.add(product)
        db.session.flush()
        add_audit(current_user, "PRODUCT_CREATED", "product", product.id)
        db.session.commit()
        flash("Product created.", "success")
    return render_template("admin/products.html", products=Product.query.all(),
                           categories=Category.query.all())


@admin_bp.route("/policies", methods=["GET", "POST"])
@login_required
def policies():
    if not admin_only():
        flash("Administrator access required.", "danger")
        return redirect(url_for("main.dashboard"))
    active = PurchasePolicy.query.filter_by(active=True).first()
    if request.method == "POST":
        try:
            latest = db.session.query(db.func.max(PurchasePolicy.version)).scalar() or 0
            proposal = _policy_values(request.form, latest + 1)
        except ValueError as error:
            flash(str(error), "danger")
            return redirect(url_for("admin.policies"))
        for policy in PurchasePolicy.query.filter_by(active=True).all():
            policy.active = False
        new_policy = PurchasePolicy(
            version=proposal.version,
            auto_limit_paise=proposal.auto_limit_paise,
            senior_limit_paise=proposal.senior_limit_paise,
            split_window_hours=proposal.split_window_hours,
            duplicate_window_hours=proposal.duplicate_window_hours,
            high_risk_threshold=proposal.high_risk_threshold,
            active=True,
        )
        db.session.add(new_policy)
        db.session.flush()
        add_audit(current_user, "POLICY_ACTIVATED", "purchase_policy", new_policy.id,
                  previous=str(active.id if active else None), new=str(new_policy.version),
                  reason="Administrator activated policy.")
        db.session.commit()
        flash("Policy activated.", "success")
        active = new_policy
    history = PurchasePolicy.query.order_by(PurchasePolicy.version.desc()).all()
    current = policy_snapshot(active)
    return render_template(
        "admin/policies.html",
        active=active,
        history=history,
        current=current,
        proposed=current,
    )


@admin_bp.route("/policies/simulate", methods=["POST"])
@login_required
def simulate_policy():
    if not admin_only():
        flash("Administrator access required.", "danger")
        return redirect(url_for("main.dashboard"))
    active = PurchasePolicy.query.filter_by(active=True).first()
    current = policy_snapshot(active)
    try:
        latest = db.session.query(db.func.max(PurchasePolicy.version)).scalar() or 0
        proposed = _policy_values(request.form, latest + 1)
    except ValueError as error:
        history = PurchasePolicy.query.order_by(PurchasePolicy.version.desc()).all()
        return render_template(
            "admin/policies.html",
            active=active,
            history=history,
            current=current,
            proposed=current,
            simulation_error=str(error),
        ), 422
    orders = PurchaseOrder.query.order_by(PurchaseOrder.created_at.desc()).all()
    simulation = simulate_policy_impact(current, proposed, orders)
    history = PurchasePolicy.query.order_by(PurchasePolicy.version.desc()).all()
    return render_template(
        "admin/policies.html",
        active=active,
        history=history,
        current=current,
        proposed=proposed,
        simulation=simulation,
    )


@admin_bp.route("/audit")
@login_required
def audit():
    if not admin_only():
        flash("Administrator access required.", "danger")
        return redirect(url_for("main.dashboard"))
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).all()
    return render_template("admin/audit.html", logs=logs)
