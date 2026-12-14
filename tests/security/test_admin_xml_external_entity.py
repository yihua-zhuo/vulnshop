import app as shop_app


def test_xml_import_does_not_disclose_external_file_entity(tmp_path):
    client = shop_app.app.test_client()
    with client.session_transaction() as session:
        session["user"] = {"id": 1, "username": "admin", "is_admin": True}

    benign_xml = "<order><note>ordinary note</note></order>"
    benign_response = client.post(
        "/admin/import-xml", data={"xml": benign_xml}, follow_redirects=True
    )
    assert benign_response.status_code == 200
    assert "ordinary note" in benign_response.get_data(as_text=True)

    marker = "XML_ENTITY_MARKER"
    marker_file = tmp_path / "entity-content.txt"
    marker_file.write_text(marker, encoding="utf-8")
    attack_xml = (
        '<!DOCTYPE order [<!ENTITY note SYSTEM "'
        + marker_file.as_uri()
        + '">]><order><note>&note;</note></order>'
    )
    response = client.post(
        "/admin/import-xml", data={"xml": attack_xml}, follow_redirects=True
    )

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert f"Imported order with note: {marker}" not in page, (
        "external entity content reached admin response"
    )
