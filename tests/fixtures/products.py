from app import db
from app.models.core import Category, Product


def create_products():
    category = Category(name="QA Equipment")
    db.session.add(category)
    db.session.flush()
    products = {
        "standard": Product(
            name="QA Test Monitor",
            sku="QA-MON-001",
            brand="OrderCheck QA",
            category=category,
            description="Fictional product used only by isolated automated tests.",
            specifications="{}",
            unit_price_paise=100_000,
            physical_stock=20,
        ),
        "secondary": Product(
            name="QA Test Dock",
            sku="QA-DCK-002",
            brand="OrderCheck QA",
            category=category,
            description="Second fictional product used only by isolated tests.",
            specifications="{}",
            unit_price_paise=250_000,
            physical_stock=8,
        ),
        "out_of_stock": Product(
            name="QA Unavailable Product",
            sku="QA-OUT-003",
            brand="OrderCheck QA",
            category=category,
            description="Unavailable product test record.",
            specifications="{}",
            unit_price_paise=500_000,
            physical_stock=0,
        ),
        "inactive": Product(
            name="QA Inactive Product",
            sku="QA-INACTIVE-004",
            brand="OrderCheck QA",
            category=category,
            description="Inactive product test record.",
            specifications="{}",
            unit_price_paise=300_000,
            physical_stock=5,
            active=False,
        ),
    }
    db.session.add_all(products.values())
    db.session.flush()
    return {"category": category, "products": products}
