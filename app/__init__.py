from flask import Flask
from flask_login import LoginManager, current_user
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from datetime import datetime, timezone
from app.money import format_inr, format_rupees_input

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def create_app(config_object="config.Config"):
    app = Flask(__name__)
    app.config.from_object(config_object)
    app.jinja_env.filters["inr"] = format_inr
    app.jinja_env.filters["rupees_input"] = format_rupees_input

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.catalogue import catalogue_bp
    from app.routes.cart import cart_bp
    from app.routes.orders import orders_bp
    from app.routes.approvals import approvals_bp
    from app.routes.admin import admin_bp
    from app.routes.api import api_bp
    from app.routes.qa_dashboard import qa_dashboard_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(catalogue_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(approvals_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(qa_dashboard_bp)
    app.register_blueprint(api_bp)
    csrf.exempt(api_bp)
    csrf.exempt(cart_bp)

    @app.context_processor
    def navigation_counts():
        if not current_user.is_authenticated:
            return {"cart_count": 0, "unread_count": 0}
        from app.models.core import Cart, CartItem, Notification
        cart = Cart.query.filter_by(user_id=current_user.id).first()
        cart_count = (
            db.session.query(db.func.coalesce(db.func.sum(CartItem.quantity), 0))
            .filter(CartItem.cart_id == cart.id).scalar()
            if cart else 0
        )
        unread_count = Notification.query.filter_by(user_id=current_user.id, unread=True).count()
        return {"cart_count": cart_count, "unread_count": unread_count}

    with app.app_context():
        db.create_all()

    return app
