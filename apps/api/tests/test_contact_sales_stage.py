from test_contacts import _portal


def test_sales_stage_is_persistent_and_independent_of_contact_details(authenticated_client):
    client = authenticated_client
    customer = _portal(client)
    base = f"/api/portal/{customer['portal_slug']}/contacts"
    created = client.post(base, json={"name": "Sam", "phone": "573001112233", "notes": "Example"})
    assert created.status_code == 201, created.text
    contact = created.json()
    assert contact["sales_stage"] == "new"
    url = f"{base}/{contact['id']}"
    for stage in ("contacted", "qualified", "proposal", "won", "lost", "new"):
        updated = client.patch(url, json={"sales_stage": stage})
        assert updated.status_code == 200, updated.text
        assert updated.json()["sales_stage"] == stage
        assert client.get(url).json()["sales_stage"] == stage
        assert updated.json()["notes"] == "Example"
    assert client.patch(url, json={"sales_stage": "invalid"}).status_code == 422
    assert client.patch(url, json={"name": "Samuel"}).json()["sales_stage"] == "new"
