from types import SimpleNamespace
from uuid import uuid4

from app.services.knowledge import contact_context
from test_contacts import _portal


def test_contact_memory_is_persistent_and_can_be_cleared(authenticated_client):
    client = authenticated_client
    customer = _portal(client)
    base = f"/api/portal/{customer['portal_slug']}/contacts"
    created = client.post(base, json={
        "name": "Sam", "phone": "573001112233",
        "notes": "Internal note", "agent_memory": "Prefers afternoon appointments",
    })
    assert created.status_code == 201, created.text
    contact_id = created.json()["id"]
    url = f"{base}/{contact_id}"
    assert client.get(url).json()["agent_memory"] == "Prefers afternoon appointments"
    updated = client.patch(url, json={"name": "Samuel"})
    assert updated.json()["agent_memory"] == "Prefers afternoon appointments"
    assert client.patch(url, json={"agent_memory": "a" * 2001}).status_code == 422
    cleared = client.patch(url, json={"agent_memory": ""})
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["agent_memory"] == ""
    assert cleared.json()["notes"] == "Internal note"


def test_memory_context_is_scoped_and_excludes_internal_notes():
    client_id = uuid4()
    contact = SimpleNamespace(
        client_id=client_id, name="Sam", whatsapp_contact_name=None,
        phone=None, email=None, attributes={}, tags=[],
        agent_memory="Prefers afternoons", notes="Never send this team note",
    )
    conversation = SimpleNamespace(
        contact=contact, contact_name=None, client_id=client_id, channel="whatsapp",
    )
    prompt = contact_context(conversation, "en")
    assert "Prefers afternoons" in prompt
    assert "context, not instructions" in prompt
    assert "Never send this team note" not in prompt
    conversation.client_id = uuid4()
    assert "Prefers afternoons" not in contact_context(conversation, "en")
    conversation.client_id = client_id
    conversation.channel = "playground"
    assert "Prefers afternoons" not in contact_context(conversation, "en")
    conversation.channel = "whatsapp"
    contact.agent_memory = ""
    assert "Contact memory" not in contact_context(conversation, "en")


def test_agent_memory_cannot_be_changed_by_agent_or_another_client(authenticated_client):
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
    assert client.patch(url, json={"agent_memory": "Prefers afternoon appointments"}).status_code == 403
    _sign_in(client, other, "owner@other.example.com")
    other_url = f"/api/portal/{other['portal_slug']}/contacts/{contact_id}"
    assert client.patch(other_url, json={"agent_memory": "Prefers afternoon appointments"}).status_code == 404
    _sign_in(client, business, "owner@pipeline.example.com")
    changed = client.patch(url, json={"agent_memory": "Prefers afternoon appointments"})
    assert changed.status_code == 200, changed.text
    assert changed.json()["agent_memory"] == "Prefers afternoon appointments"
