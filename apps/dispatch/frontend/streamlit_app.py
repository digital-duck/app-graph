from __future__ import annotations

import streamlit as st

from app import api_client, incidents_view, reference_view

_INCIDENTS_SECTION = "Incidents"
_REFERENCE_SECTION = "Reference data"


def main() -> None:
    st.set_page_config(page_title="Dispatch", page_icon=":material/emergency:", layout="wide")
    st.title("Dispatch incident management")

    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))

    section: str | None = st.segmented_control(
        "Section",
        [_INCIDENTS_SECTION, _REFERENCE_SECTION],
        default=_INCIDENTS_SECTION,
        key="section",
    )
    client = api_client.get_client()
    if section == _REFERENCE_SECTION:
        reference_view.render(client)
    else:
        incidents_view.render(client)


main()