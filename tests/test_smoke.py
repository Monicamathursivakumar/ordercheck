import pytest

from app import format_inr


@pytest.mark.integration
def test_login_page_renders_without_demo_database(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert b"Sign in to OrderCheck" in response.data


@pytest.mark.integration
def test_valid_api_login_establishes_a_session(client, seeded):
    response = client.post(
        "/api/auth/login",
        json={
            "email": seeded["users"]["employee"].email,
            "password": seeded["password"],
        },
    )

    assert response.status_code == 200
    assert client.get("/api/auth/me").get_json()["role"] == "Employee"


@pytest.mark.integration
def test_product_catalogue_requires_a_session(client, seeded):
    response = client.get("/products", follow_redirects=False)
    assert response.status_code == 302

    client.post(
        "/api/auth/login",
        json={
            "email": seeded["users"]["employee"].email,
            "password": seeded["password"],
        },
    )
    page = client.get("/products")
    assert page.status_code == 200
    assert b"Technology catalogue" in page.data


@pytest.mark.integration
def test_simulator_boundary_uses_default_policy(client, seeded):
    client.post(
        "/api/auth/login",
        json={
            "email": seeded["users"]["employee"].email,
            "password": seeded["password"],
        },
    )

    automatic = client.post(
        "/api/simulator/preview",
        json={"amount_paise": 5_000_000},
    )
    manager = client.post(
        "/api/simulator/preview",
        json={"amount_paise": 5_000_100},
    )

    assert automatic.status_code == 200
    assert automatic.get_json()["level"] == "automatic"
    assert manager.status_code == 200
    assert manager.get_json()["level"] == "manager"


@pytest.mark.integration
def test_analytics_and_csv_are_available_to_authenticated_admin(
    client, seeded
):
    client.post(
        "/api/auth/login",
        json={
            "email": seeded["users"]["administrator"].email,
            "password": seeded["password"],
        },
    )
    page = client.get("/analytics")
    export = client.get("/analytics/export.csv")

    assert page.status_code == 200
    assert b"DEPARTMENT SPEND" in page.data
    assert export.status_code == 200
    assert "text/csv" in export.content_type
    assert b"Order,Department,Status" in export.data


@pytest.mark.unit
def test_indian_currency_grouping():
    assert format_inr(358_057_000) == "₹35,80,570"
