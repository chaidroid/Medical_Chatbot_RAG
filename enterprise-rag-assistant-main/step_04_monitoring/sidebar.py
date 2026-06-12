"""Step 4: System footprint sidebar."""

import streamlit as st

from step_04_monitoring.memory_usage import get_memory_usage


def render_monitoring_sidebar() -> None:
    st.sidebar.header("3. System Footprint")
    if st.sidebar.button("Check Memory Footprint"):
        ram_mb, ram_percent = get_memory_usage()
        st.sidebar.metric("RAM Usage", f"{ram_mb:.2f} MB", f"{ram_percent}%")
