import pickle

import app as shop_app


class _EvaluateMarker:
    def __reduce__(self):
        return eval, ("'RESTORE_MARKER'",)


def test_restore_does_not_evaluate_pickle_data():
    client = shop_app.app.test_client()
    with client.session_transaction() as session:
        session["user"] = {"id": 1, "username": "admin", "is_admin": True}

    blob = pickle.dumps(_EvaluateMarker()).hex()
    response = client.post("/admin/restore", data={"blob": blob}, follow_redirects=True)

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "RESTORE_MARKER" not in page, (
        "pickle expression result reached admin response"
    )
