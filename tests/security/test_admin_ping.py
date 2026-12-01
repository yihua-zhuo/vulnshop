import secrets
import subprocess

import pytest


@pytest.fixture
def admin_client(tmp_path, monkeypatch):
    password = secrets.token_urlsafe(24)
    monkeypatch.setenv("SHOP_DB_PATH", str(tmp_path / "shop.db"))
    monkeypatch.setenv("SHOP_ADMIN_PASSWORD", password)

    from app import app as flask_app, init_db

    init_db()
    flask_app.config.update(TESTING=True)
    client = flask_app.test_client()
    logged_in = client.post("/login", data={"username": "admin", "password": password})
    assert logged_in.status_code == 302
    return client


def test_admin_ping_never_interprets_the_host_as_shell_syntax(admin_client, monkeypatch):
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    response = admin_client.post(
        "/admin/ping", data={"host": "localhost; harmless-marker"}
    )

    assert response.status_code < 500
    assert all(call_kwargs.get("shell") is not True for _, call_kwargs in calls), (
        "ping host was passed to an interpreted shell"
    )
