from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import streamlit as st

from app.api_client import ApiClient, ApiError

_LABELS: dict[str, str] = {
    "priorities": "Priorities",
    "severities": "Severities",
    "incident_types": "Incident types",
}
_DEFAULT_RESOURCE = "priorities"


@dataclass(frozen=True)
class _Resource:
    key: str
    ranked: bool
    list_items: Callable[[], list[dict[str, Any]]]
    create: Callable[[dict[str, Any]], dict[str, Any]]
    update: Callable[[int, dict[str, Any]], dict[str, Any]]
    delete: Callable[[int], None]


def render(client: ApiClient) -> None:
    st.subheader("Reference data")
    selected: str | None = st.segmented_control(
        "Resource",
        list(_LABELS),
        default=_DEFAULT_RESOURCE,
        key="ref_resource",
        format_func=lambda option: _LABELS[option],
    )
    resource = _resource(client, selected or _DEFAULT_RESOURCE)

    try:
        items = resource.list_items()
    except ApiError as error:
        st.error(str(error))
        return

    if resource.ranked:
        items = sorted(items, key=lambda item: (item["view_order"], item["id"]))

    _render_table(resource, items)
    _render_create_form(resource)
    if items:
        _render_edit_section(resource, items)


def _resource(client: ApiClient, key: str) -> _Resource:
    if key == "severities":
        return _Resource(
            key=key,
            ranked=True,
            list_items=client.list_severities,
            create=client.create_severity,
            update=client.update_severity,
            delete=client.delete_severity,
        )
    if key == "incident_types":
        return _Resource(
            key=key,
            ranked=False,
            list_items=client.list_incident_types,
            create=client.create_incident_type,
            update=client.update_incident_type,
            delete=client.delete_incident_type,
        )
    return _Resource(
        key=_DEFAULT_RESOURCE,
        ranked=True,
        list_items=client.list_priorities,
        create=client.create_priority,
        update=client.update_priority,
        delete=client.delete_priority,
    )


def _render_table(resource: _Resource, items: list[dict[str, Any]]) -> None:
    if not items:
        st.info("Nothing here yet.")
        return
    st.dataframe(
        [_table_row(resource, item) for item in items],
        hide_index=True,
        alt="Reference data",
    )


def _table_row(resource: _Resource, item: dict[str, Any]) -> dict[str, Any]:
    row: dict[str, Any] = {
        "ID": item["id"],
        "Name": item["name"],
        "Description": item["description"] or "",
        "Enabled": item["enabled"],
    }
    if resource.ranked:
        row["Color"] = item["color"] or ""
        row["Order"] = item["view_order"]
    else:
        row["Slug"] = item["slug"]
    return row


def _render_create_form(resource: _Resource) -> None:
    prefix = resource.key
    with st.form(f"create_ref_form_{prefix}"):
        name = st.text_input("Name", key=f"{prefix}_new_name")
        description = st.text_input("Description", key=f"{prefix}_new_description")
        ranking: dict[str, Any] = {}
        if resource.ranked:
            ranking["color"] = st.text_input("Color", key=f"{prefix}_new_color")
            ranking["view_order"] = int(
                st.number_input(
                    "Order", value=1, min_value=0, step=1, key=f"{prefix}_new_view_order"
                )
            )
        submitted = st.form_submit_button("Add", key=f"{prefix}_create")

    if not submitted:
        return
    stripped = name.strip()
    if not stripped:
        st.error("Name is required.")
        return
    try:
        resource.create({"name": stripped, "description": description, **ranking})
    except ApiError as error:
        st.error(str(error))
    else:
        _finish(f"Created {stripped}.")


def _render_edit_section(resource: _Resource, items: list[dict[str, Any]]) -> None:
    prefix = resource.key
    by_id: dict[int, dict[str, Any]] = {item["id"]: item for item in items}
    item_id: int | None = st.selectbox(
        "Edit entry",
        options=list(by_id),
        key=f"{prefix}_edit_id",
        format_func=lambda option: str(by_id[option]["name"]),
    )
    if item_id is None:
        return
    item = by_id[item_id]

    with st.form(f"edit_ref_form_{prefix}_{item_id}"):
        name = st.text_input("Name", value=item["name"], key=f"{prefix}_edit_name_{item_id}")
        description = st.text_input(
            "Description",
            value=item["description"] or "",
            key=f"{prefix}_edit_description_{item_id}",
        )
        enabled = st.checkbox(
            "Enabled", value=item["enabled"], key=f"{prefix}_edit_enabled_{item_id}"
        )
        confirmed = st.checkbox("Confirm deletion", key=f"{prefix}_confirm_delete_{item_id}")
        save = st.form_submit_button("Save", key=f"{prefix}_save")
        delete = st.form_submit_button("Delete", key=f"{prefix}_delete")

    if save:
        _save(resource, item_id, name.strip(), description, enabled)
    elif delete:
        _delete(resource, item_id, confirmed)


def _save(resource: _Resource, item_id: int, name: str, description: str, enabled: bool) -> None:
    if not name:
        st.error("Name is required.")
        return
    try:
        resource.update(item_id, {"name": name, "description": description, "enabled": enabled})
    except ApiError as error:
        st.error(str(error))
    else:
        _finish(f"Saved {name}.")


def _delete(resource: _Resource, item_id: int, confirmed: bool) -> None:
    if not confirmed:
        st.error("Tick Confirm deletion first.")
        return
    try:
        resource.delete(item_id)
    except ApiError as error:
        st.error(str(error))
    else:
        _finish("Deleted.")


def _finish(message: str) -> None:
    st.session_state["flash"] = message
    st.rerun()