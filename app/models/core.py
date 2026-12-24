from datetime import datetime
from flask_login import UserMixin
from sqlalchemy import CheckConstraint, UniqueConstraint
from app import db, utcnow


class Role(db.Model):
    __tablename__ = "roles"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(30), unique=True, nullable=False)
    users = db.relationship("User", back_populates="role")


class Department(db.Model):
    __tablename__ = "departments"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    code = db.Column(db.String(10), unique=True, nullable=False)
    users = db.relationship("User", back_populates="department")
    budget = db.relationship("DepartmentBudget", uselist=False, back_populates="department")


class DepartmentBudget(db.Model):
    __tablename__ = "department_budgets"
    id = db.Column(db.Integer, primary_key=True)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), unique=True, nullable=False)
    allocated_paise = db.Column(db.Integer, nullable=False)
    approved_paise = db.Column(db.Integer, nullable=False, default=0)
    reserved_paise = db.Column(db.Integer, nullable=False, default=0)
    department = db.relationship("Department", back_populates="budget")

    @property
    def available_paise(self):
        return max(0, self.allocated_paise - self.approved_paise - self.reserved_paise)


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    active = db.Column(db.Boolean, nullable=False, default=True)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)
    role = db.relationship("Role", back_populates="users")
    department = db.relationship("Department", back_populates="users")

    @property
    def role_name(self):
        return self.role.name if self.role else ""


class Category(db.Model):
    __tablename__ = "categories"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    products = db.relationship("Product", back_populates="category")


class Product(db.Model):
    __tablename__ = "products"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    sku = db.Column(db.String(50), unique=True, nullable=False)
    brand = db.Column(db.String(80), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    description = db.Column(db.Text, nullable=False)
    specifications = db.Column(db.Text, nullable=False, default="{}")
    unit_price_paise = db.Column(db.Integer, nullable=False)
    physical_stock = db.Column(db.Integer, nullable=False, default=0)
    reserved_stock = db.Column(db.Integer, nullable=False, default=0)
    warranty_months = db.Column(db.Integer, nullable=False, default=12)
    active = db.Column(db.Boolean, nullable=False, default=True)
    image_url = db.Column(db.String(255), nullable=True)
    category = db.relationship("Category", back_populates="products")

    @property
    def available_stock(self):
        return max(0, self.physical_stock - self.reserved_stock)


class Cart(db.Model):
    __tablename__ = "carts"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    items = db.relationship("CartItem", back_populates="cart", cascade="all, delete-orphan")


class CartItem(db.Model):
    __tablename__ = "cart_items"
    id = db.Column(db.Integer, primary_key=True)
    cart_id = db.Column(db.Integer, db.ForeignKey("carts.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    cart = db.relationship("Cart", back_populates="items")
    product = db.relationship("Product")
    __table_args__ = (CheckConstraint("quantity > 0", name="ck_cart_quantity_positive"), UniqueConstraint("cart_id", "product_id"))


class Wishlist(db.Model):
    __tablename__ = "wishlists"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)
    __table_args__ = (UniqueConstraint("user_id", "product_id"),)


class PurchasePolicy(db.Model):
    __tablename__ = "purchase_policies"
    id = db.Column(db.Integer, primary_key=True)
    version = db.Column(db.Integer, unique=True, nullable=False)
    auto_limit_paise = db.Column(db.Integer, nullable=False)
    senior_limit_paise = db.Column(db.Integer, nullable=False)
    split_window_hours = db.Column(db.Integer, nullable=False, default=24)
    duplicate_window_hours = db.Column(db.Integer, nullable=False, default=168)
    high_risk_threshold = db.Column(db.Integer, nullable=False, default=60)
    active = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=utcnow)


class PurchaseOrder(db.Model):
    __tablename__ = "purchase_orders"
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(30), unique=True, nullable=False)
    requester_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    status = db.Column(db.String(40), nullable=False, default="Submitted")
    total_paise = db.Column(db.Integer, nullable=False)
    justification = db.Column(db.Text, nullable=False)
    policy_version = db.Column(db.Integer, nullable=False)
    idempotency_key = db.Column(db.String(80), unique=True, nullable=False)
    risk_score = db.Column(db.Integer, nullable=False, default=0)
    manager_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    senior_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    requester = db.relationship("User", foreign_keys=[requester_id])
    department = db.relationship("Department")
    items = db.relationship("PurchaseOrderItem", back_populates="order", cascade="all, delete-orphan")
    approvals = db.relationship("ApprovalRecord", back_populates="order", cascade="all, delete-orphan")
    history = db.relationship("OrderStatusHistory", back_populates="order", cascade="all, delete-orphan")


class PurchaseOrderItem(db.Model):
    __tablename__ = "purchase_order_items"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("purchase_orders.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price_paise = db.Column(db.Integer, nullable=False)
    line_total_paise = db.Column(db.Integer, nullable=False)
    order = db.relationship("PurchaseOrder", back_populates="items")
    product = db.relationship("Product")


class ApprovalRecord(db.Model):
    __tablename__ = "approval_records"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("purchase_orders.id"), nullable=False)
    approver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    stage = db.Column(db.String(30), nullable=False)
    action = db.Column(db.String(30), nullable=False)
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=utcnow)
    order = db.relationship("PurchaseOrder", back_populates="approvals")
    approver = db.relationship("User")


class OrderStatusHistory(db.Model):
    __tablename__ = "order_status_history"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("purchase_orders.id"), nullable=False)
    status = db.Column(db.String(40), nullable=False)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=utcnow)
    order = db.relationship("PurchaseOrder", back_populates="history")


class InventoryReservation(db.Model):
    __tablename__ = "inventory_reservations"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("purchase_orders.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    released = db.Column(db.Boolean, nullable=False, default=False)


class BudgetReservation(db.Model):
    __tablename__ = "budget_reservations"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("purchase_orders.id"), unique=True, nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    amount_paise = db.Column(db.Integer, nullable=False)
    released = db.Column(db.Boolean, nullable=False, default=False)


class RiskAssessment(db.Model):
    __tablename__ = "risk_assessments"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("purchase_orders.id"), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(30), nullable=False)
    factors_json = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)


class Notification(db.Model):
    __tablename__ = "notifications"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    message = db.Column(db.Text, nullable=False)
    link = db.Column(db.String(255))
    unread = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)


class AuditLog(db.Model):
    __tablename__ = "audit_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    role_name = db.Column(db.String(30))
    action = db.Column(db.String(100), nullable=False)
    entity_type = db.Column(db.String(60), nullable=False)
    entity_id = db.Column(db.String(60))
    previous_value = db.Column(db.Text)
    new_value = db.Column(db.Text)
    reason = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=utcnow)
