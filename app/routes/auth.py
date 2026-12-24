from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash
from app.models.core import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email, active=True).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash("Welcome back.", "success")
            return redirect(url_for("main.dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("auth/login.html")


@auth_bp.route("/demo/<role>")
def demo(role):
    if not current_app.config.get("DEMO_LOGIN_ENABLED", False):
        flash("Demo login is disabled.", "warning")
        return redirect(url_for("auth.login"))
    if role not in ("employee", "manager", "administrator"):
        return redirect(url_for("auth.login"))
    user = User.query.filter_by(email=f"{role}@ordercheck.local").first()
    if not user:
        flash("Demo account is not seeded.", "danger")
        return redirect(url_for("auth.login"))
    login_user(user)
    return redirect(url_for("main.dashboard"))


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))
