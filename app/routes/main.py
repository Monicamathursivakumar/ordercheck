from datetime import datetime, timedelta
from io import StringIO
import csv
from flask import Blueprint, render_template, request, jsonify, Response
from flask_login import login_required, current_user
from sqlalchemy import func
from app import db, utcnow
from app.money import format_inr
from app.models.core import (
    PurchaseOrder, PurchaseOrderItem, Product, Notification, AuditLog, Department,
    Category, ApprovalRecord
)

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
@login_required
def dashboard():
    budget = current_user.department.budget
    query = PurchaseOrder.query
    if current_user.role_name == "Employee":
        query = query.filter_by(requester_id=current_user.id)
    elif current_user.role_name == "Manager":
        query = query.filter_by(department_id=current_user.department_id)
    my_orders = query.order_by(PurchaseOrder.created_at.desc()).limit(5).all()
    pending = query.filter(PurchaseOrder.status.in_(["Submitted", "Pending Manager", "Pending Senior"]))
    pending_count = pending.count()
    approved_count = query.filter(PurchaseOrder.status.in_(["Approved", "Automatically Approved"])).count()
    rejected_count = query.filter_by(status="Rejected").count()
    if current_user.role_name == "Administrator":
        all_budgets = [department.budget for department in Department.query.all() if department.budget]
        allocated = sum(item.allocated_paise for item in all_budgets)
        approved_spend = sum(item.approved_paise for item in all_budgets)
        reserved_spend = sum(item.reserved_paise for item in all_budgets)
        budget_label = "Organisation-wide"
    else:
        allocated = budget.allocated_paise if budget else 0
        approved_spend = budget.approved_paise if budget else 0
        reserved_spend = budget.reserved_paise if budget else 0
        budget_label = current_user.department.name
    stats = {
        "budget": allocated - approved_spend - reserved_spend,
        "allocated": allocated,
        "spent": approved_spend,
        "reserved": reserved_spend,
        "utilisation": round((approved_spend + reserved_spend) * 100 / allocated) if allocated else 0,
        "pending": pending_count,
        "approved": approved_count,
        "rejected": rejected_count,
        "total": query.count(),
    }
    recent = Product.query.filter_by(active=True).order_by(Product.id).limit(4).all()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).limit(5).all()
    hour = datetime.now().hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    return render_template("dashboard/index.html", stats=stats, orders=my_orders, recent=recent,
                           notifications=notifications, greeting=greeting, today=datetime.now(),
                           budget_label=budget_label)


@main_bp.route("/search")
@login_required
def search():
    q = request.args.get("q", "").strip()
    products = Product.query.filter(Product.name.ilike(f"%{q}%")).limit(10).all() if q else []
    orders = []
    if current_user.role_name in ("Manager", "Administrator"):
        orders = PurchaseOrder.query.filter(PurchaseOrder.order_number.ilike(f"%{q}%")).limit(10).all() if q else []
    return render_template("dashboard/search.html", q=q, products=products, orders=orders)


@main_bp.route("/notifications")
@login_required
def notifications():
    items = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    return render_template("dashboard/notifications.html", notifications=items)


@main_bp.route("/notifications/read", methods=["POST"])
@login_required
def mark_notifications_read():
    Notification.query.filter_by(user_id=current_user.id, unread=True).update({"unread": False})
    db.session.commit()
    return jsonify({"ok": True})


@main_bp.route("/budget")
@login_required
def budget():
    budgets = Department.query.all() if current_user.role_name == "Administrator" else [current_user.department]
    return render_template("dashboard/budget.html", budgets=budgets)


@main_bp.route("/analytics")
@login_required
def analytics():
    start, end = analytics_range()
    query = accessible_orders()
    query = query.filter(PurchaseOrder.created_at >= start, PurchaseOrder.created_at < end)

    department_id = request.args.get("department", type=int)
    category_id = request.args.get("category", type=int)
    if department_id and current_user.role_name == "Administrator":
        query = query.filter(PurchaseOrder.department_id == department_id)
    if category_id:
        query = query.join(PurchaseOrder.items).join(PurchaseOrderItem.product).filter(Product.category_id == category_id)
    orders = query.distinct().all()
    order_ids = [order.id for order in orders]
    approved_statuses = ("Approved", "Automatically Approved")
    approved_orders = [order for order in orders if order.status in approved_statuses]
    total_spend = sum(order.total_paise for order in approved_orders)
    average = total_spend // len(approved_orders) if approved_orders else 0
    decided = [order for order in orders if order.status in approved_statuses + ("Rejected",)]
    approval_rate = round(len(approved_orders) * 100 / len(decided)) if decided else 0
    durations = []
    for order in approved_orders:
        final_approval = ApprovalRecord.query.filter_by(order_id=order.id, action="approve").order_by(
            ApprovalRecord.created_at.desc()
        ).first()
        if final_approval and final_approval.created_at >= order.created_at:
            durations.append(int((final_approval.created_at - order.created_at).total_seconds() / 60))
    average_minutes = sum(durations) // len(durations) if durations else None

    monthly_rows = db.session.query(
        func.strftime("%Y-%m", PurchaseOrder.created_at),
        func.sum(PurchaseOrder.total_paise)
    ).filter(
        PurchaseOrder.id.in_(order_ids) if order_ids else db.false(),
        PurchaseOrder.status.in_(approved_statuses)
    ).group_by(func.strftime("%Y-%m", PurchaseOrder.created_at)).order_by(
        func.strftime("%Y-%m", PurchaseOrder.created_at)
    ).all()
    departments = Department.query.order_by(Department.name).all()
    department_rows = []
    for department in departments:
        if current_user.role_name == "Employee" and department.id != current_user.department_id:
            continue
        if current_user.role_name == "Manager" and department.id != current_user.department_id:
            continue
        department_spend = sum(o.total_paise for o in approved_orders if o.department_id == department.id)
        department_rows.append({
            "name": department.name,
            "spend": department_spend,
            "allocated": department.budget.allocated_paise if department.budget else 0
        })

    status_counts = {}
    for order in orders:
        status = "Approved" if order.status in approved_statuses else order.status
        status_counts[status] = status_counts.get(status, 0) + 1

    category_rows = []
    if order_ids:
        category_rows = db.session.query(
            Category.name,
            func.sum(PurchaseOrderItem.line_total_paise)
        ).join(Product, Product.category_id == Category.id).join(
            PurchaseOrderItem, PurchaseOrderItem.product_id == Product.id
        ).filter(
            PurchaseOrderItem.order_id.in_(order_ids),
            PurchaseOrderItem.order_id.in_(
                db.session.query(PurchaseOrder.id).filter(PurchaseOrder.status.in_(approved_statuses))
            )
        ).group_by(Category.id).order_by(func.sum(PurchaseOrderItem.line_total_paise).desc()).all()

    risk_counts = {"Low": 0, "Medium": 0, "High": 0, "Critical": 0}
    for order in orders:
        category = "Low" if order.risk_score < 30 else "Medium" if order.risk_score < 60 else "High" if order.risk_score < 80 else "Critical"
        risk_counts[category] += 1

    top_products = []
    if order_ids:
        top_products = db.session.query(
            Product.name, func.sum(PurchaseOrderItem.quantity),
            func.sum(PurchaseOrderItem.line_total_paise)
        ).join(PurchaseOrderItem, PurchaseOrderItem.product_id == Product.id).filter(
            PurchaseOrderItem.order_id.in_(order_ids),
            PurchaseOrderItem.order_id.in_(
                db.session.query(PurchaseOrder.id).filter(PurchaseOrder.status.in_(approved_statuses))
            )
        ).group_by(Product.id).order_by(func.sum(PurchaseOrderItem.quantity).desc()).limit(5).all()

    data = {
        "monthly": [{"month": row[0], "amount": row[1] or 0} for row in monthly_rows],
        "departments": department_rows,
        "statuses": status_counts,
        "categories": [{"name": row[0], "amount": row[1] or 0} for row in category_rows],
        "risks": risk_counts,
        "topProducts": [{"name": row[0], "quantity": row[1], "amount": row[2]} for row in top_products],
    }
    if current_user.role_name == "Administrator":
        selected_department_budgets = [department.budget for department in departments if department.budget]
        budget_total = sum(item.allocated_paise for item in selected_department_budgets)
    else:
        budget_total = current_user.department.budget.allocated_paise if current_user.department.budget else 0
    stats = {
        "spend": total_spend,
        "average": average,
        "requests": len(orders),
        "approval_rate": approval_rate,
        "approval_minutes": average_minutes,
        "budget_utilisation": round(total_spend * 100 / budget_total, 1) if budget_total else 0
    }
    selected_department = str(department_id or "")
    selected_category = str(category_id or "")
    return render_template(
        "analytics/index.html", data=data, stats=stats, departments=departments,
        orders=orders,
        categories=Category.query.order_by(Category.name).all(),
        selected_range=request.args.get("range", "90"),
        selected_department=selected_department, selected_category=selected_category,
        start_date=start.date().isoformat(), end_date=(end - timedelta(days=1)).date().isoformat()
    )


def accessible_orders():
    query = PurchaseOrder.query
    if current_user.role_name == "Employee":
        query = query.filter_by(requester_id=current_user.id)
    elif current_user.role_name == "Manager":
        query = query.filter_by(department_id=current_user.department_id)
    return query


def analytics_range():
    end = utcnow() + timedelta(days=1)
    start_value = request.args.get("start")
    end_value = request.args.get("end")
    if start_value and end_value:
        try:
            start = datetime.strptime(start_value, "%Y-%m-%d")
            end = datetime.strptime(end_value, "%Y-%m-%d") + timedelta(days=1)
            if start < end:
                return start, end
        except ValueError:
            pass
    days = request.args.get("range", "90")
    if days not in ("7", "30", "90"):
        days = "90"
    return end - timedelta(days=int(days)), end


@main_bp.route("/analytics/export.csv")
@login_required
def analytics_export():
    start, end = analytics_range()
    query = accessible_orders().filter(PurchaseOrder.created_at >= start, PurchaseOrder.created_at < end)
    department_id = request.args.get("department", type=int)
    category_id = request.args.get("category", type=int)
    if department_id and current_user.role_name == "Administrator":
        query = query.filter(PurchaseOrder.department_id == department_id)
    if category_id:
        query = query.join(PurchaseOrder.items).join(PurchaseOrderItem.product).filter(Product.category_id == category_id)
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Order", "Department", "Status", "Total (paise)", "Risk score", "Created"])
    for order in query.distinct().order_by(PurchaseOrder.created_at.desc()).all():
        writer.writerow([order.order_number, order.department.name, order.status,
                         order.total_paise, order.risk_score, order.created_at.isoformat()])
    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=ordercheck-analytics.csv"})


@main_bp.route("/simulator", methods=["GET", "POST"])
@login_required
def simulator():
    return render_template("simulator/index.html")


@main_bp.route("/insights", methods=["GET", "POST"])
@login_required
def insights():
    answer = None
    question = request.form.get("question", "").strip() if request.method == "POST" else ""
    if question:
        lower = question.lower()
        if "budget" in lower:
            answer = (
                "Your department currently has "
                f"{format_inr(current_user.department.budget.available_paise)} available."
            )
        elif "low" in lower and "stock" in lower:
            low = Product.query.filter(Product.physical_stock - Product.reserved_stock <= 5).limit(5).all()
            answer = "Low-stock products: " + ", ".join(p.name for p in low) if low else "No products are currently low on stock."
        elif "overdue" in lower:
            answer = "Use the Approval Centre to review requests whose waiting time exceeds the 24-hour target."
        elif "duplicate" in lower:
            answer = "Potential duplicates are identified from matching buyers, products and department activity in the configured review window."
        else:
            answer = "I can answer budget, low-stock, overdue approval and duplicate-purchase questions using local data."
    return render_template("dashboard/insights.html", answer=answer, question=question)
