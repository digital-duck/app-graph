from __future__ import annotations

from streamlit.testing.v1 import AppTest

SCRIPT = """
from app import api_client, incidents_view
incidents_view.render(api_client.get_client())
"""


def run() -> AppTest:
    at = AppTest.from_string(SCRIPT, default_timeout=30).run()
    assert not at.exception
    return at


def test_empty_state_without_reference_data(use_fake):
    at = run()
    assert at.info[0].value == "No incidents found."
    assert "Reference data" in at.warning[0].value
    assert len(at.button) == 0


def test_create_incident(use_fake):
    ids = use_fake.seed()
    at = run()
    at.text_input(key="new_title").input("  DB breach  ")
    at.button(key="create_incident_submit").click().run()
    assert not at.exception
    method, path, body = use_fake.changes()[-1]
    assert (method, path) == ("POST", "/api/v1/incidents")
    assert body == {"title": "DB breach", "description": "", "status": "Active", **ids}
    assert at.session_state["flash"] == "Incident created."
    assert list(at.dataframe[0].value["Title"]) == ["DB breach"]


def test_empty_title_sends_nothing(use_fake):
    use_fake.seed()
    at = run()
    at.button(key="create_incident_submit").click().run()
    assert at.error[0].value == "Title is required."
    assert use_fake.changes() == []


def test_status_filter(use_fake):
    ids = use_fake.seed()
    use_fake.add("incidents", title="open one", **ids)
    use_fake.add("incidents", title="done one", status="Closed", **ids)
    at = run()
    assert len(at.dataframe[0].value) == 2
    at.selectbox(key="status_filter").select("Closed").run()
    table = at.dataframe[0].value
    assert list(table["Title"]) == ["done one"]
    assert list(table.columns) == ["ID", "Title", "Status", "Type", "Priority", "Severity", "Description"]
    assert table.iloc[0]["Type"] == "Security"


def test_update_status(use_fake):
    ids = use_fake.seed()
    row = use_fake.add("incidents", title="outage", **ids)
    at = run()
    at.selectbox(key=f"edit_status_{row['id']}").select("Stable")
    at.button(key="save_incident").click().run()
    assert not at.exception
    method, path, body = use_fake.changes()[-1]
    assert (method, path) == ("PUT", f"/api/v1/incidents/{row['id']}")
    assert body == {"title": "outage", "description": "", "status": "Stable", **ids}


def test_delete_needs_confirmation(use_fake):
    ids = use_fake.seed()
    row = use_fake.add("incidents", title="outage", **ids)
    at = run()
    at.button(key="delete_incident").click().run()
    assert at.error[0].value == "Tick Confirm deletion first."
    assert use_fake.changes() == []
    at.checkbox(key=f"confirm_delete_incident_{row['id']}").check()
    at.button(key="delete_incident").click().run()
    assert not at.exception
    assert use_fake.data["incidents"] == {}
