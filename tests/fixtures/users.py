from werkzeug.security import generate_password_hash

from app import db
from app.models.core import Department, DepartmentBudget, Role, User


TEST_PASSWORD = "OrderCheck-Test-Password!"


def create_users():
    roles = {name: Role(name=name) for name in ("Employee", "Manager", "Administrator")}
    departments = {
        "IT": Department(name="Quality Engineering", code="QA"),
        "Finance": Department(name="Quality Finance", code="QF"),
    }
    db.session.add_all([*roles.values(), *departments.values()])
    db.session.flush()

    for department in departments.values():
        db.session.add(DepartmentBudget(
            department_id=department.id,
            allocated_paise=100_000_000,
            approved_paise=0,
            reserved_paise=0,
        ))

    password_hash = generate_password_hash(TEST_PASSWORD)
    users = {
        "employee": User(
            name="QA Employee",
            email="employee@example.test",
            password_hash=password_hash,
            role=roles["Employee"],
            department=departments["IT"],
        ),
        "employee_peer": User(
            name="QA Employee Peer",
            email="peer@example.test",
            password_hash=password_hash,
            role=roles["Employee"],
            department=departments["IT"],
        ),
        "manager": User(
            name="QA Manager",
            email="manager@example.test",
            password_hash=password_hash,
            role=roles["Manager"],
            department=departments["IT"],
        ),
        "manager_other": User(
            name="QA Other Manager",
            email="manager.other@example.test",
            password_hash=password_hash,
            role=roles["Manager"],
            department=departments["Finance"],
        ),
        "administrator": User(
            name="QA Administrator",
            email="administrator@example.test",
            password_hash=password_hash,
            role=roles["Administrator"],
            department=departments["IT"],
        ),
        "outsider": User(
            name="QA Finance Employee",
            email="outsider@example.test",
            password_hash=password_hash,
            role=roles["Employee"],
            department=departments["Finance"],
        ),
    }
    db.session.add_all(users.values())
    db.session.flush()
    return {"roles": roles, "departments": departments, "users": users}
