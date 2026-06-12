"""Simple status while reading uploaded documents."""

import streamlit as st

SOURCE_META = {
    "docs": {"label": "Your document", "icon": "📄"},
    "llm": {"label": "Medical Assist AI", "icon": "💬"},
}

STATUS_STYLE = {
    "idle": "⚪",
    "running": "🟡",
    "ok": "🟢",
    "error": "🔴",
}


def init_feed_state() -> None:
    if "connection_feed" not in st.session_state:
        st.session_state.connection_feed = {
            k: {"status": "idle", "detail": ""} for k in SOURCE_META
        }


def reset_feed() -> None:
    st.session_state.connection_feed = {
        k: {"status": "idle", "detail": ""} for k in SOURCE_META
    }


def update_feed(phase: str, status: str, detail: str = "") -> None:
    init_feed_state()
    if phase in st.session_state.connection_feed:
        st.session_state.connection_feed[phase] = {"status": status, "detail": detail}


def render_status_panel() -> None:
    init_feed_state()
    for key, meta in SOURCE_META.items():
        entry = st.session_state.connection_feed.get(key, {"status": "idle", "detail": ""})
        dot = STATUS_STYLE.get(entry["status"], "⚪")
        line = f"{dot} {meta['icon']} **{meta['label']}**"
        if entry["status"] == "running":
            line += " — *working…*"
        elif entry["status"] == "ok":
            line += " — *ready*"
        st.markdown(line)
        if entry.get("detail"):
            st.caption(entry["detail"][:160])


def make_event_handler(slot):
    def on_event(phase: str, status: str, detail: str = "") -> None:
        update_feed(phase, status, detail)
        with slot.container():
            render_status_panel()

    return on_event
