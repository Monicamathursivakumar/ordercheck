from flask import Blueprint, render_template, request
from flask_login import login_required
from sqlalchemy import or_
from app.models.core import Product, Category

catalogue_bp = Blueprint("catalogue", __name__)


@catalogue_bp.route("/products")
@login_required
def products():
    query = Product.query.filter_by(active=True)
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    brand = request.args.get("brand", "")
    sort = request.args.get("sort", "name")
    if search:
        query = query.filter(or_(Product.name.ilike(f"%{search}%"), Product.description.ilike(f"%{search}%")))
    if category:
        query = query.join(Category).filter(Category.name == category)
    if brand:
        query = query.filter(Product.brand == brand)
    if sort == "price_low":
        query = query.order_by(Product.unit_price_paise.asc())
    elif sort == "price_high":
        query = query.order_by(Product.unit_price_paise.desc())
    elif sort == "stock":
        query = query.order_by(Product.physical_stock - Product.reserved_stock)
    else:
        query = query.order_by(Product.name)
    items = query.all()
    categories = Category.query.order_by(Category.name).all()
    brands = sorted({p.brand for p in Product.query.with_entities(Product.brand).all()})
    return render_template("products/list.html", products=items, categories=categories, brands=brands)


@catalogue_bp.route("/products/<int:product_id>")
@login_required
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    alternatives = Product.query.filter(
        Product.category_id == product.category_id,
        Product.id != product.id,
        Product.active.is_(True)
    ).order_by(Product.unit_price_paise.asc()).limit(4).all()
    return render_template("products/detail.html", product=product, alternatives=alternatives)
