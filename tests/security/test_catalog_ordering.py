import html
import re
import secrets

import pytest


@pytest.fixture
def customer_client(tmp_path, monkeypatch):
    monkeypatch.setenv("SHOP_DB_PATH", str(tmp_path / "shop.db"))

    from app import app as flask_app, init_db

    init_db()
    flask_app.config.update(TESTING=True)
    client = flask_app.test_client()

    username = "customer_" + secrets.token_hex(8)
    password = secrets.token_urlsafe(24)
    registered = client.post(
        "/register",
        data={"username": username, "password": password, "email": "customer@example.test"},
    )
    assert registered.status_code == 302

    logged_in = client.post("/login", data={"username": username, "password": password})
    assert logged_in.status_code == 302
    return client


def _product_names(response):
    page = response.get_data(as_text=True)
    return [html.unescape(name) for name in re.findall(r"<li><b>(.*?)</b>", page)]


def test_saved_catalog_view_does_not_use_sql_sort_expressions(customer_client):
    benign = customer_client.post(
        "/catalog/views", data={"q": "", "ordering": "name"}, follow_redirects=True
    )
    assert benign.status_code == 200
    safe_order = _product_names(benign)
    assert safe_order == sorted(safe_order)

    expression = "CASE WHEN 1 = 1 THEN name END DESC"
    attacked = customer_client.post(
        "/catalog/views",
        data={"q": "", "ordering": expression},
        follow_redirects=True,
    )

    attacked_order = _product_names(attacked)
    rejected = 400 <= attacked.status_code < 500
    unchanged_or_empty = attacked_order == safe_order or not attacked_order
    assert rejected or (attacked.status_code < 400 and unchanged_or_empty), (
        "saved ordering expression changed the catalog order"
    )
