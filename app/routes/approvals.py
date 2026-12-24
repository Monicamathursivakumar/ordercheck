from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models.core import PurchaseOrder, ApprovalRecord, OrderStatusHistory, BudgetReservation, InventoryReservation, Product
from app.services.order_service import add_audit, notify
from app.services.approval_service import active_policy

approvals_bp = Blueprint("approvals", __name__, url_prefix="/approvals")


@approvals_bp.route("")
@login_required
def queue():
    if current_user.role_name not in ("Manager", "Administrator"):
        flash("Approval access is restricted.", "danger")
        return redirect(url_for("main.dashboard"))
    statuses = ["Pending Manager", "Pending Senior"]
    query = PurchaseOrder.query.filter(PurchaseOrder.status.in_(statuses))
    if current_user.role_name == "Manager":
        query = query.filter_by(department_id=current_user.department_id)
    return render_template("approvals/index.html", orders=query.order_by(PurchaseOrder.created_at.asc()).all())


def release_pending_reservation(order):
    for reservation in InventoryReservation.query.filter_by(order_id=order.id, released=False).all():
        product = db.session.get(Product, reservation.product_id)
        product.reserved_stock = max(0, product.reserved_stock - reservation.quantity)
        product.physical_stock = max(0, product.physical_stock - reservation.quantity)
        reservation.released = True
    budget_reservation = BudgetReservation.query.filter_by(order_id=order.id, released=False).first()
    if budget_reservation:
        budget = order.department.budget
        budget.reserved_paise = max(0, budget.reserved_paise - budget_reservation.amount_paise)
        budget.approved_paise += budget_reservation.amount_paise
        budget_reservation.released = True


@approvals_bp.route("/<int:order_id>/<action>", methods=["POST"])
@login_required
def decide(order_id, action):
    if current_user.role_name not in ("Manager", "Administrator"):
        flash("Permission denied.", "danger")
        return redirect(url_for("approvals.queue"))
    order = db.session.get(PurchaseOrder, order_id)
    if not order:
        flash("Purchase request not found.", "danger")
        return redirect(url_for("approvals.queue"))
    if order.requester_id == current_user.id:
        flash("You cannot approve or reject your own purchase.", "danger")
        return redirect(url_for("approvals.queue"))
    if order.status not in ("Pending Manager", "Pending Senior"):
        flash("Only eligible pending requests can be reviewed.", "danger")
        return redirect(url_for("approvals.queue"))
    if action not in ("approve", "reject", "request-info"):
        flash("Unknown approval action.", "danger")
        return redirect(url_for("approvals.queue"))
    if order.status == "Pending Senior":
        if current_user.role_name != "Administrator":
            flash("Senior approval must be completed by an administrator.", "danger")
            return redirect(url_for("approvals.queue"))
        if order.manager_id is None:
            flash("Manager approval must be completed before senior approval.", "danger")
            return redirect(url_for("approvals.queue"))
        if order.manager_id == current_user.id:
            flash("A different administrator must complete senior approval.", "danger")
            return redirect(url_for("approvals.queue"))

    comment = request.form.get("reason", "").strip()
    if action == "reject" and len(comment) < 5:
        flash("A meaningful rejection reason is required.", "danger")
        return redirect(url_for("approvals.queue"))

    stage = "Senior" if order.status == "Pending Senior" else "Manager"
    if action == "reject":
        order.status = "Rejected"
        for reservation in InventoryReservation.query.filter_by(order_id=order.id, released=False).all():
            product = db.session.get(Product, reservation.product_id)
            product.reserved_stock = max(0, product.reserved_stock - reservation.quantity)
            reservation.released = True
        for reservation in BudgetReservation.query.filter_by(order_id=order.id, released=False).all():
            budget = order.department.budget
            budget.reserved_paise = max(0, budget.reserved_paise - reservation.amount_paise)
            reservation.released = True
    elif action == "approve":
        if order.status == "Pending Manager":
            policy = active_policy()
            senior_limit = policy.senior_limit_paise if policy else 10000000
            if order.total_paise > senior_limit:
                order.status = "Pending Senior"
                stage = "Manager"
                order.manager_id = current_user.id
            else:
                order.status = "Approved"
                stage = "Manager"
                order.manager_id = current_user.id
                release_pending_reservation(order)
        else:
            order.status = "Approved"
            stage = "Senior"
            order.senior_id = current_user.id
            release_pending_reservation(order)
    elif action == "request-info":
        order.status = "Additional Information"

    db.session.add(ApprovalRecord(order_id=order.id, approver_id=current_user.id,
                                  stage=stage,
                                  action=action, comment=comment))
    db.session.add(OrderStatusHistory(order_id=order.id, status=order.status,
                                      actor_id=current_user.id, comment=comment))
    add_audit(current_user, f"PURCHASE_{action.upper()}", "purchase_order", order.id,
              previous="Pending", new=order.status, reason=comment)
    notify(order.requester_id, f"Purchase {order.status.lower()}",
           f"{order.order_number}: {order.status}.", f"/orders/{order.id}")
    db.session.commit()
    flash(f"Purchase {order.status.lower()}.", "success")
    return redirect(url_for("approvals.queue"))
