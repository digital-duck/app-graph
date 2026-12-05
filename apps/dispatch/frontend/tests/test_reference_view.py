from __future__ import annotations

from streamlit.testing.v1 import AppTest

SCRIPT = """
from app import api_client, reference_view
reference_view.render(api_client.get_client())
"""


def run() -> AppTest:
    at = AppTest.from_string(SCRIPT, default_timeout=30).run()
    assert not at.exception
    return at


def test_create_priority(use_fake):
    at = run()
    assert at.info[0].value == "Nothing here yet."
    at.text_input(key="priorities_new_name").input(" High ")
    at.text_input(key="priorities_new_color").input("red")
    at.button(key="priorities_create").click().run()
    assert not at.exception
    assert use_fake.changes()[-1] == ("POST", "/api/v1/priorities", {"name": "High", "description": "", "color": "red", "view_order": 1})
    assert at.session_state["flash"] == "Created High."
    assert list(at.dataframe[0].value["Name"]) == ["High"]


def test_empty_name_sends_nothing(use_fake):
    at = run()
    at.button(key="priorities_create").click().run()
    assert at.error[0].value == "Name is required."
    assert use_fake.changes() == []


def test_duplicate_name_is_reported(use_fake):
    use_fake.add("priorities", name="High")
    at = run()
    at.text_input(key="priorities_new_name").input("High")
    at.button(key="priorities_create").click().run()
    assert not at.exception
    assert at.error[0].value == "Request failed (409): An entry with this name or slug already exists."


def test_incident_types_create(use_fake):
    at = run()
    at.segmented_control(key="ref_resource").set_value("incident_types").run()
    at.text_input(key="incident_types_new_name").input("Security")
    at.button(key="incident_types_create").click().run()
    assert not at.exception
    assert use_fake.changes()[-1] == ("POST", "/api/v1/incident-types", {"name": "Security", "description": ""})
    assert "Slug" in at.dataframe[0].value.columns


def test_update_and_delete(use_fake):
    row = use_fake.add("priorities", name="Low")
    at = run()
    at.text_input(key=f"priorities_edit_name_{row['id']}").input("Lowest")
    at.button(key="priorities_save").click().run()
    assert not at.exception
    assert use_fake.changes()[-1] == ("PUT", f"/api/v1/priorities/{row['id']}", {"name": "Lowest", "description": "", "enabled": True})
    at.checkbox(key=f"priorities_confirm_delete_{row['id']}").check()
    at.button(key="priorities_delete").click().run()
    assert not at.exception
    assert use_fake.data["priorities"] == {}
