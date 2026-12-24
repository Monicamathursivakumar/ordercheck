import pytest

from app.models.core import Product


@pytest.mark.api
def test_products_endpoint_returns_active_product_records(
    authenticated_api, base_url, seeded
):
    response = authenticated_api.get(f"{base_url}/api/products", timeout=5)

    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert any(p["id"] == seeded["products"]["standard"].id for p in response.json())
    assert all("price_paise" in product for product in response.json())
    assert all(
        product["id"] != seeded["products"]["inactive"].id
        for product in response.json()
    )


@pytest.mark.api
def test_product_detail_returns_price_stock_and_warranty(
    authenticated_api, base_url, seeded
):
    product = seeded["products"]["standard"]
    response = authenticated_api.get(
        f"{base_url}/api/products/{product.id}", timeout=5
    )

    assert response.status_code == 200
    assert response.json()["price_paise"] == product.unit_price_paise
    assert response.json()["available_stock"] == product.available_stock
    assert response.json()["warranty_months"] == product.warranty_months


@pytest.mark.api
def test_unknown_product_id_returns_not_found(authenticated_api, base_url):
    response = authenticated_api.get(f"{base_url}/api/products/999999", timeout=5)

    assert response.status_code == 404
    assert response.json()["error"] == "Product not found"


@pytest.mark.api
def test_categories_endpoint_returns_sorted_category_names(
    authenticated_api, base_url, seeded
):
    response = authenticated_api.get(f"{base_url}/api/categories", timeout=5)

    assert response.status_code == 200
    names = [category["name"] for category in response.json()]
    assert names == sorted(names)
    assert seeded["category"].name in names


@pytest.mark.api
def test_product_endpoints_require_authentication(base_url):
    import requests

    response = requests.get(
        f"{base_url}/api/products", allow_redirects=False, timeout=5
    )

    assert response.status_code in (302, 401)


@pytest.mark.api
def test_inactive_product_is_not_available_by_direct_id(
    authenticated_api, base_url, seeded
):
    response = authenticated_api.get(
        f"{base_url}/api/products/{seeded['products']['inactive'].id}",
        timeout=5,
    )
    assert response.status_code == 404


@pytest.mark.api
def test_out_of_stock_product_reports_zero_available_stock(
    authenticated_api, base_url, seeded
):
    response = authenticated_api.get(
        f"{base_url}/api/products/{seeded['products']['out_of_stock'].id}",
        timeout=5,
    )
    assert response.status_code == 200
    assert response.json()["available_stock"] == 0
