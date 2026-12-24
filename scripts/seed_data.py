import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from werkzeug.security import generate_password_hash
from app import create_app, db, utcnow
from app.models.core import *
from scripts.update_catalogue_seed import apply_catalogue_updates
from datetime import timedelta
from random import Random


def seed_demo_data(application=None):
    application = application or create_app()
    random = Random(2026)

    with application.app_context():
        if User.query.first():
            return False

        role_names = ["Employee", "Manager", "Administrator"]
        roles = {name: Role(name=name) for name in role_names}
        db.session.add_all(roles.values())

        department_specs = [
            ("Information Technology", "IT", 500000000),
            ("Human Resources", "HR", 180000000),
            ("Finance", "FIN", 220000000),
            ("Engineering", "ENG", 650000000),
            ("Operations", "OPS", 300000000),
            ("Marketing", "MKT", 250000000),
        ]
        departments = {}
        for name, code, amount in department_specs:
            dept = Department(name=name, code=code)
            db.session.add(dept)
            db.session.flush()
            db.session.add(DepartmentBudget(department_id=dept.id, allocated_paise=amount,
                                            approved_paise=random.randint(1000000, 50000000)))
            departments[name] = dept

        categories = {}
        category_names = ["Business laptops", "Engineering workstations", "Desktop computers", "Monitors",
                          "Keyboards", "Wireless mice", "Headsets", "Printers", "Networking routers",
                          "Network switches", "Storage devices", "Webcams", "Docking stations", "Accessories"]
        for name in category_names:
            category = Category(name=name)
            db.session.add(category)
            categories[name] = category

        db.session.flush()
        products = []
        for i in range(30):
            cat_name = category_names[i % len(category_names)]
            category = categories[cat_name]
            price = (3500 + i * 8500) * 100
            product = Product(
                name=f"OrderCheck {cat_name[:-1].title()} OC-{i + 1:02d}",
                sku=f"OC-{cat_name[:3].upper()}-{1000 + i}",
                brand=["Nexa", "Orion", "Vertex", "Atlas"][i % 4],
                category=category,
                description=f"Reliable fictional {cat_name.lower()} for enterprise teams.",
                specifications='{"warranty": "1-3 years", "support": "Business"}',
                unit_price_paise=price,
                physical_stock=20 + (i % 7),
                reserved_stock=0,
                warranty_months=12 + (i % 3) * 12,
                active=True,
                image_url=f"/static/images/products/{i % 14 + 1}.svg"
            )
            products.append(product)
        apply_catalogue_updates(products)
        db.session.add_all(products)

        policy = PurchasePolicy(version=1, auto_limit_paise=5000000,
                                senior_limit_paise=10000000, split_window_hours=24,
                                duplicate_window_hours=168, high_risk_threshold=60, active=True)
        db.session.add(policy)

        password = generate_password_hash("OrderCheck123!")
        users = []
        dept_list = list(departments.values())
        employee_names = ["Aarav Shah", "Diya Patel", "Kabir Rao", "Meera Iyer", "Rohan Das",
                          "Anika Verma", "Vivaan Singh", "Ishita Nair", "Arjun Gupta", "Saanvi Bose",
                          "Reyansh Jain", "Nisha Kumar"]
        for i, name in enumerate(employee_names):
            user = User(name=name, email=f"employee{i+1}@ordercheck.local",
                        password_hash=password, role=roles["Employee"],
                        department=dept_list[i % len(dept_list)])
            users.append(user)
        db.session.add_all(users)

        managers = []
        manager_names = ["Maya Kapoor", "Dev Menon", "Priya Sen", "Kunal Bhat", "Tara Joshi", "Vikram Reddy"]
        for i, name in enumerate(manager_names):
            manager = User(name=name, email=f"manager{i+1}@ordercheck.local",
                           password_hash=password, role=roles["Manager"], department=dept_list[i])
            managers.append(manager)
        db.session.add_all(managers)

        demo_users = [
            User(name="Employee Demo", email="employee@ordercheck.local", password_hash=password,
                 role=roles["Employee"], department=departments["Information Technology"]),
            User(name="Manager Demo", email="manager@ordercheck.local", password_hash=password,
                 role=roles["Manager"], department=departments["Information Technology"]),
            User(name="Administrator Demo", email="administrator@ordercheck.local", password_hash=password,
                 role=roles["Administrator"], department=departments["Information Technology"]),
        ]
        db.session.add_all(demo_users)

        db.session.flush()
        statuses = ["Approved", "Rejected", "Cancelled", "Automatically Approved",
                    "Pending Manager", "Pending Senior"]
        for i in range(60):
            requester = users[i % len(users)]
            product = products[(i * 7) % len(products)]
            quantity = 1 + (i % 3)
            status = statuses[i % len(statuses)]
            total = product.unit_price_paise * quantity
            if i % 11 == 0:
                total = 4999000
            elif i % 13 == 0:
                total = 10001000
            order = PurchaseOrder(
                order_number=f"OC-HIST-{i+1:04d}",
                requester_id=requester.id,
                department_id=requester.department_id,
                status=status,
                total_paise=total,
                justification="Historical demonstration purchase with documented business need.",
                policy_version=1,
                idempotency_key=f"history-{i+1}",
                risk_score=(i * 9) % 85,
                manager_id=managers[i % len(managers)].id if status == "Pending Senior" else None,
                created_at=utcnow() - timedelta(days=60-i)
            )
            db.session.add(order)
            db.session.flush()
            db.session.add(PurchaseOrderItem(order_id=order.id, product_id=product.id,
                                             quantity=quantity, unit_price_paise=product.unit_price_paise,
                                             line_total_paise=product.unit_price_paise * quantity))
            db.session.add(OrderStatusHistory(order_id=order.id, status=status,
                                              actor_id=requester.id, comment="Historical seeded status"))
            if status in ("Approved", "Automatically Approved"):
                requester.department.budget.approved_paise += total
                product.physical_stock = max(0, product.physical_stock - quantity)
            if i % 17 == 0:
                db.session.add(Notification(user_id=requester.id, title="Approval overdue",
                                            message=f"{order.order_number} requires timely review.",
                                            link=f"/orders/{order.id}",
                                            unread=True))

        db.session.add(AuditLog(user_id=demo_users[2].id, role_name="Administrator",
                                action="SYSTEM_SEED", entity_type="database", entity_id="ordercheck",
                                new_value="Demonstration seed completed",
                                reason="Initial repeatable local dataset"))
        db.session.commit()
        return True


if __name__ == "__main__":
    if seed_demo_data():
        print("Seeded 6 departments, 19 users, 30 products, 60 historical orders.")
    else:
        print("Database already seeded.")
