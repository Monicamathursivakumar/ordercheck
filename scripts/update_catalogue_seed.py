import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app, db
from app.models.core import Product


CATALOGUE_PROFILES = {
    "Business laptops": ("Business Laptop", 7_800_000, 350_000,
                         "Fictional business laptop configured for everyday office productivity and managed enterprise support."),
    "Engineering workstations": ("Engineering Workstation", 16_500_000, 700_000,
                                "Fictional workstation designed for demanding engineering, rendering and technical workloads."),
    "Desktop computers": ("Desktop Computer", 5_800_000, 250_000,
                          "Fictional desktop system suited to reliable shared-office and professional workloads."),
    "Monitors": ("Monitor", 1_650_000, 100_000,
                 "Fictional business monitor with an adjustable stand and clear, comfortable workspace viewing."),
    "Keyboards": ("Keyboard", 250_000, 25_000,
                  "Fictional durable keyboard designed for comfortable daily office use."),
    "Wireless mice": ("Wireless Mouse", 130_000, 10_000,
                      "Fictional wireless mouse with a compact design for everyday workstation use."),
    "Headsets": ("Business Headset", 550_000, 50_000,
                 "Fictional USB business headset with a noise-reducing microphone for calls and meetings."),
    "Printers": ("Office Printer", 2_450_000, 150_000,
                 "Fictional office printer for routine document printing in a small team workspace."),
    "Networking routers": ("Networking Router", 950_000, 50_000,
                           "Fictional managed networking router for dependable small-office connectivity."),
    "Network switches": ("Network Switch", 2_800_000, 200_000,
                         "Fictional managed network switch for connecting office devices and access points."),
    "Storage devices": ("External Storage Device", 850_000, 50_000,
                        "Fictional portable storage device for approved business file transfer and backup workflows."),
    "Webcams": ("Webcam", 425_000, 25_000,
                "Fictional USB webcam for clear video calls and remote collaboration."),
    "Docking stations": ("Docking Station", 1_750_000, 100_000,
                         "Fictional docking station that connects a laptop to a desk display and common peripherals."),
    "Accessories": ("Accessory", 325_000, 25_000,
                    "Fictional workplace accessory selected to complement compatible business computing equipment."),
}


def apply_catalogue_updates(products):
    updated = 0
    for product in products:
        if not re.fullmatch(r"OC-[A-Z]{3}-\d{4}", product.sku):
            continue
        profile = CATALOGUE_PROFILES.get(product.category.name)
        if profile is None:
            continue
        title, base_price_paise, step_paise, description = profile
        seed_name = re.fullmatch(
            rf"(?:OrderCheck .+|{re.escape(product.brand)} {re.escape(title)} OC-\d+)",
            product.name,
        )
        if not seed_name or product.brand not in {"Nexa", "Orion", "Vertex", "Atlas"}:
            continue
        match = re.search(r"(\d{4})$", product.sku)
        seed_number = int(match.group(1)) - 999
        product.name = f"{product.brand} {title} OC-{seed_number:02d}"
        product.description = description
        product.unit_price_paise = base_price_paise + max(
            0, (seed_number - 1) // len(CATALOGUE_PROFILES)
        ) * step_paise
        updated += 1
    return updated


def main():
    app = create_app()
    with app.app_context():
        updated = apply_catalogue_updates(Product.query.order_by(Product.id).all())
        db.session.commit()
        print(f"Updated {updated} seeded catalogue products; historical order prices were not changed.")


if __name__ == "__main__":
    main()
