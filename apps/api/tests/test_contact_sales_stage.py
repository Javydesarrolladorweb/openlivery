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


def test_sales_stage_cannot_be_changed_by_agent_or_another_client(authenticated_client):
    from test_portal_roles import _business, _open_portal, _person, _sign_in

    client = authenticated_client
    business = _business(client, "Pipeline Co")
    other = _business(client, "Other Co")
    _person(client, business, "owner@pipeline.example.com")
    _person(client, business, "helper@pipeline.example.com")
    _person(client, other, "owner@other.example.com")
    _open_portal(client, business)
    _open_portal(client, other)
    base = f"/api/portal/{business['portal_slug']}/contacts"
    _sign_in(client, business, "owner@pipeline.example.com")
    created = client.post(base, json={"name": "Sam", "phone": "573001112233"})
    assert created.status_code == 201, created.text
    contact_id = created.json()["id"]
    url = f"{base}/{contact_id}"
    _sign_in(client, business, "helper@pipeline.example.com")
    assert client.patch(url, json={"sales_stage": "qualified"}).status_code == 403
    _sign_in(client, other, "owner@other.example.com")
    other_url = f"/api/portal/{other['portal_slug']}/contacts/{contact_id}"
    assert client.patch(other_url, json={"sales_stage": "qualified"}).status_code == 404
    _sign_in(client, business, "owner@pipeline.example.com")
    changed = client.patch(url, json={"sales_stage": "qualified"})
    assert changed.status_code == 200, changed.text
    assert changed.json()["sales_stage"] == "qualified"
