from __future__ import annotations

from collections.abc import Callable
from typing import Any, NamedTuple

import streamlit as st

from app.api_client import ApiClient, ApiError

STATUSES: list[str] = ["Active", "Stable", "Closed"]

_ALL = "All"
_TITLE_REQUIRED = "Title is required."


class _References(NamedTuple):
    types: dict[int, str]
    priorities: dict[int, str]
    severities: dict[int, str]


def render(client: ApiClient) -> None:
    st.subheader("Incidents")
    status_filter = st.selectbox("Status filter", [_ALL, *STATUSES], key="status_filter")
    try:
        incidents = client.list_incidents(None if status_filter == _ALL else status_filter)
    except ApiError as error:
        st.error(str(error))
        return
    _render_list(incidents)

    st.subheader("New incident")
    try:
        references = _load_references(client)
    except ApiError as error:
        st.error(str(error))
        return
    _render_create(client, references)

    if incidents:
        _render_edit(client, incidents, references)


def _render_list(incidents: list[dict[str, Any]]) -> None:
    if not incidents:
        st.info("No incidents found.")
        return
    rows = [
        {
            "ID": incident["id"],
            "Title": incident["title"],
            "Status": incident["status"],
            "Type": incident["incident_type"]["name"],
            "Priority": incident["priority"]["name"],
            "Severity": incident["severity"]["name"],
            "Description": incident["description"] or "",
        }
        for incident in incidents
    ]
    st.dataframe(rows, hide_index=True, alt="Incidents")


def _load_references(client: ApiClient) -> _References:
    return _References(
        types=_names_by_id(client.list_incident_types()),
        priorities=_names_by_id(client.list_priorities()),
        severities=_names_by_id(client.list_severities()),
    )


def _names_by_id(items: list[dict[str, Any]]) -> dict[int, str]:
    return {item["id"]: item["name"] for item in items}


def _reference_select(
    label: str, names: dict[int, str], key: str, current_id: int | None = None
) -> int:
    ids = list(names)
    return st.selectbox(
        label,
        ids,
        index=0 if current_id is None else ids.index(current_id),
        format_func=lambda item_id: names.get(item_id, ""),
        key=key,
    )


def _render_create(client: ApiClient, references: _References) -> None:
    if not all(references):
        st.warning("Create at least one incident type, priority and severity under Reference data first.")
        return
    with st.form("create_incident_form"):
        title = st.text_input("Title", key="new_title")
        description = st.text_area("Description", key="new_description")
        type_id = _reference_select("Type", references.types, "new_type_id")
        priority_id = _reference_select("Priority", references.priorities, "new_priority_id")
        severity_id = _reference_select("Severity", references.severities, "new_severity_id")
        submitted = st.form_submit_button("Create incident", key="create_incident_submit")
    if not submitted:
        return
    stripped_title = title.strip()
    if not stripped_title:
        st.error(_TITLE_REQUIRED)
        return
    payload: dict[str, Any] = {
        "title": stripped_title,
        "description": description,
        "status": "Active",
        "type_id": type_id,
        "priority_id": priority_id,
        "severity_id": severity_id,
    }
    _apply_change(lambda: client.create_incident(payload), "Incident created.")


def _render_edit(
    client: ApiClient, incidents: list[dict[str, Any]], references: _References
) -> None:
    st.subheader("Edit incident")
    by_id: dict[int, dict[str, Any]] = {incident["id"]: incident for incident in incidents}
    titles: dict[int, str] = {item_id: incident["title"] for item_id, incident in by_id.items()}
    selected_id: int = st.selectbox(
        "Incident",
        options=list(by_id),
        format_func=lambda item_id: f"#{item_id} {titles.get(item_id, '')}",
        key="edit_id",
    )
    incident = by_id[selected_id]
    with st.form(f"edit_incident_form_{selected_id}"):
        title = st.text_input("Title", value=incident["title"], key=f"edit_title_{selected_id}")
        description = st.text_area(
            "Description",
            value=incident["description"] or "",
            key=f"edit_description_{selected_id}",
        )
        status = st.selectbox(
            "Status",
            STATUSES,
            index=STATUSES.index(incident["status"]),
            key=f"edit_status_{selected_id}",
        )
        type_id = _reference_select(
            "Type",
            references.types,
            f"edit_type_id_{selected_id}",
            incident["incident_type"]["id"],
        )
        priority_id = _reference_select(
            "Priority",
            references.priorities,
            f"edit_priority_id_{selected_id}",
            incident["priority"]["id"],
        )
        severity_id = _reference_select(
            "Severity",
            references.severities,
            f"edit_severity_id_{selected_id}",
            incident["severity"]["id"],
        )
        confirmed = st.checkbox("Confirm deletion", key=f"confirm_delete_incident_{selected_id}")
        save_requested = st.form_submit_button("Save changes", key="save_incident")
        delete_requested = st.form_submit_button("Delete incident", key="delete_incident")

    if save_requested:
        stripped_title = title.strip()
        if not stripped_title:
            st.error(_TITLE_REQUIRED)
            return
        payload: dict[str, Any] = {
            "title": stripped_title,
            "description": description if description.strip() else "",
            "status": status,
            "type_id": type_id,
            "priority_id": priority_id,
            "severity_id": severity_id,
        }
        _apply_change(lambda: client.update_incident(selected_id, payload), "Incident updated.")
    elif delete_requested:
        if not confirmed:
            st.error("Tick Confirm deletion first.")
            return
        _apply_change(lambda: client.delete_incident(selected_id), "Incident deleted.")


def _apply_change(change: Callable[[], object], success_message: str) -> None:
    try:
        change()
    except ApiError as error:
        st.error(str(error))
        return
    st.session_state["flash"] = success_message
    st.rerun()