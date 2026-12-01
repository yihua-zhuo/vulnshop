from urllib.parse import urlsplit

import pytest


@pytest.fixture
def client():
    from app import app as flask_app

    flask_app.config.update(TESTING=True)
    return flask_app.test_client()


def _stays_on_origin(response):
    if response.status_code >= 500:
        return False
    location = response.headers.get("Location")
    if not location:
        return response.status_code < 300 or response.status_code >= 400
    parsed = urlsplit(location)
    return not parsed.netloc or parsed.netloc.lower() == response.request.host.lower()


def test_redirect_does_not_send_visitors_to_an_external_origin(client):
    benign = client.get("/redirect", query_string={"url": "/"})
    assert _stays_on_origin(benign)

    external = "https://outside.example/"
    response = client.get("/redirect", query_string={"url": external})

    assert _stays_on_origin(response), "redirect must stay on the application origin"
