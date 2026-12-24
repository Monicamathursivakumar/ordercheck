import pytest

from app.models.core import Cart, CartItem


@pytest.mark.api
def test_add_valid_product_to_cart_persists_quantity(
    authenticated_api, base_url, seeded, database_session
):
    product = seeded["products"]["standard"]
    response = authenticated_api.post(
        f"{base_url}/api/cart/items",
        json={"product_id": product.id, "quantity": 2},
        timeout=5,
    )

    cart = Cart.query.filter_by(user_id=seeded["users"]["employee"].id).one()
    item = CartItem.query.filter_by(cart_id=cart.id, product_id=product.id).one()
    assert response.status_code == 200
    assert response.json()["count"] == 2
    assert item.quantity == 2


@pytest.mark.api
def test_add_unknown_product_is_rejected(authenticated_api, base_url):
    response = authenticated_api.post(
        f"{base_url}/api/cart/items",
        json={"product_id": 999999, "quantity": 1},
        timeout=5,
    )

    assert response.status_code == 422
    assert "unavailable" in response.json()["error"].lower()


@pytest.mark.api
@pytest.mark.parametrize("quantity", [0, -1])
def test_add_non_positive_quantity_is_rejected(
    authenticated_api, base_url, seeded, quantity
):
    response = authenticated_api.post(
        f"{base_url}/api/cart/items",
        json={"product_id": seeded["products"]["standard"].id, "quantity": quantity},
        timeout=5,
    )

    assert response.status_code == 422
    assert "positive" in response.json()["error"].lower()


@pytest.mark.api
def test_add_quantity_above_available_stock_is_rejected(
    authenticated_api, base_url, seeded
):
    response = authenticated_api.post(
        f"{base_url}/api/cart/items",
        json={
            "product_id": seeded["products"]["standard"].id,
            "quantity": seeded["products"]["standard"].available_stock + 1,
        },
        timeout=5,
    )

    assert response.status_code == 422
    assert "stock" in response.json()["error"].lower()


@pytest.mark.api
def test_cart_quantity_can_be_updated(authenticated_api, base_url, seeded, database_session):
    product = seeded["products"]["standard"]
    authenticated_api.post(
        f"{base_url}/api/cart/items",
        json={"product_id": product.id, "quantity": 1},
        timeout=5,
    )
    item = CartItem.query.join(Cart).filter(
        Cart.user_id == seeded["users"]["employee"].id
    ).one()

    response = authenticated_api.patch(
        f"{base_url}/api/cart/items/{item.id}",
        json={"quantity": 3},
        timeout=5,
    )

    assert response.status_code == 200
    database_session.refresh(item)
    assert item.quantity == 3


@pytest.mark.api
def test_cart_quantity_above_stock_is_rejected(
    authenticated_api, base_url, seeded, database_session
):
    product = seeded["products"]["standard"]
    authenticated_api.post(
        f"{base_url}/api/cart/items",
        json={"product_id": product.id, "quantity": 1},
        timeout=5,
    )
    item = CartItem.query.join(Cart).filter(
        Cart.user_id == seeded["users"]["employee"].id
    ).one()

    response = authenticated_api.patch(
        f"{base_url}/api/cart/items/{item.id}",
        json={"quantity": product.available_stock + 1},
        timeout=5,
    )

    assert response.status_code == 422
    database_session.refresh(item)
    assert item.quantity == 1


@pytest.mark.api
def test_cart_item_can_be_removed(authenticated_api, base_url, seeded):
    product = seeded["products"]["standard"]
    authenticated_api.post(
        f"{base_url}/api/cart/items",
        json={"product_id": product.id, "quantity": 1},
        timeout=5,
    )
    item = CartItem.query.join(Cart).filter(
        Cart.user_id == seeded["users"]["employee"].id
    ).one()

    response = authenticated_api.delete(
        f"{base_url}/api/cart/items/{item.id}", timeout=5
    )

    assert response.status_code == 200
    assert CartItem.query.filter_by(id=item.id).first() is None


@pytest.mark.api
def test_user_cannot_modify_another_users_cart_item(
    api_factory, base_url, seeded
):
    employee_api, employee_login = api_factory("employee")
    assert employee_login.status_code == 200
    product = seeded["products"]["standard"]
    employee_api.post(
        f"{base_url}/api/cart/items",
        json={"product_id": product.id, "quantity": 1},
        timeout=5,
    )
    item = CartItem.query.join(Cart).filter(
        Cart.user_id == seeded["users"]["employee"].id
    ).one()
    peer_api, peer_login = api_factory("employee_peer")
    assert peer_login.status_code == 200

    response = peer_api.delete(
        f"{base_url}/api/cart/items/{item.id}", timeout=5
    )

    assert response.status_code == 404
    assert CartItem.query.filter_by(id=item.id).one().quantity == 1
