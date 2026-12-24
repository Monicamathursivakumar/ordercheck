import pytest
import requests


@pytest.mark.api
def test_valid_login_returns_user_and_session(api_factory, base_url):
    session, response = api_factory("employee")

    assert response.status_code == 200
    assert response.json()["user"]["role"] == "Employee"
    assert session.get(f"{base_url}/api/auth/me", timeout=5).status_code == 200


@pytest.mark.api
def test_invalid_password_is_rejected(base_url):
    with requests.Session() as session:
        response = session.post(
            f"{base_url}/api/auth/login",
            json={"email": "employee@example.test", "password": "wrong"},
            timeout=5,
        )
    assert response.status_code == 401
    assert response.json()["error"] == "Invalid credentials"


@pytest.mark.api
def test_missing_credentials_are_rejected(base_url, seeded):
    response = requests.post(
        f"{base_url}/api/auth/login",
        json={},
        timeout=5,
    )
    assert response.status_code == 401
    assert response.json()["error"] == "Invalid credentials"


@pytest.mark.api
def test_unauthenticated_user_cannot_read_current_user(base_url):
    response = requests.get(
        f"{base_url}/api/auth/me", allow_redirects=False, timeout=5
    )
    assert response.status_code in (302, 401)


@pytest.mark.api
def test_logout_invalidates_session(api_factory, base_url):
    session, response = api_factory("employee")
    assert response.status_code == 200

    logout = session.get(f"{base_url}/logout", timeout=5)
    after_logout = session.get(f"{base_url}/api/auth/me", allow_redirects=False, timeout=5)

    assert logout.status_code == 200
    assert after_logout.status_code in (302, 401)


@pytest.mark.api
def test_demo_login_is_disabled_when_configuration_is_false(client, seeded):
    from app import db

    seeded["users"]["employee"].email = "employee@ordercheck.local"
    db.session.commit()
    response = client.get("/demo/employee", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
