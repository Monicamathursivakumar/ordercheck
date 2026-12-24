from flask import Blueprint, render_template, request, redirect, url_for, flash, Response
from flask_login import login_required, current_user
from app import db
from app.models.core import PurchaseOrder, BudgetReservation, InventoryReservation
from app.services.order_service import add_audit, notify

orders_bp = Blueprint("orders", __name__)


def can_view(order):
    if current_user.role_name == "Administrator":
        return True
    if current_user.role_name == "Manager":
        return order.department_id == current_user.department_id
    return order.requester_id == current_user.id


@orders_bp.route("/orders")
@login_required
def list_orders():
    query = PurchaseOrder.query
    if current_user.role_name == "Employee":
        query = query.filter_by(requester_id=current_user.id)
    elif current_user.role_name == "Manager":
        query = query.filter_by(department_id=current_user.department_id)
    status = request.args.get("status")
    if status:
        query = query.filter_by(status=status)
    items = query.order_by(PurchaseOrder.created_at.desc()).all()
    return render_template("orders/list.html", orders=items)


@orders_bp.route("/orders/<int:order_id>")
@login_required
def detail(order_id):
    order = db.session.get(PurchaseOrder, order_id)
    if not order or not can_view(order):
        flash("You do not have permission to view this purchase.", "danger")
        return redirect(url_for("orders.list_orders"))
    return render_template("orders/detail.html", order=order)


@orders_bp.route("/orders/<int:order_id>/cancel", methods=["POST"])
@login_required
def cancel(order_id):
    order = db.session.get(PurchaseOrder, order_id)
    if not order or order.requester_id != current_user.id:
        flash("Only the requester may cancel this order.", "danger")
        return redirect(url_for("orders.list_orders"))
    if order.status not in ("Submitted", "Pending Manager", "Pending Senior"):
        flash("This order can no longer be cancelled.", "danger")
        return redirect(url_for("orders.detail", order_id=order.id))
    order.status = "Cancelled"
    from app.services.order_service import utcnow
    for reservation in InventoryReservation.query.filter_by(order_id=order.id, released=False).all():
        product = reservation.product_id
        from app.models.core import Product
        item = db.session.get(Product, product)
        item.reserved_stock = max(0, item.reserved_stock - reservation.quantity)
        reservation.released = True
    for reservation in BudgetReservation.query.filter_by(order_id=order.id, released=False).all():
        budget = current_user.department.budget
        budget.reserved_paise = max(0, budget.reserved_paise - reservation.amount_paise)
        reservation.released = True
    from app.models.core import OrderStatusHistory
    db.session.add(OrderStatusHistory(order_id=order.id, status="Cancelled", actor_id=current_user.id,
                                      comment=request.form.get("reason", "Cancelled by requester")))
    add_audit(current_user, "PURCHASE_CANCELLED", "purchase_order", order.id,
              previous="Pending", new="Cancelled", reason=request.form.get("reason"))
    notify(order.requester_id, "Purchase cancelled", f"{order.order_number} was cancelled.",
           f"/orders/{order.id}")
    db.session.commit()
    flash("Purchase cancelled and reservations released.", "success")
    return redirect(url_for("orders.detail", order_id=order.id))
