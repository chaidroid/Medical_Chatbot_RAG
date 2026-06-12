"""Step 5: Vector map sidebar."""

import streamlit as st

from step_05_visualization.tsne_map import build_tsne_figure


def render_visualization_sidebar(db_client) -> None:
    st.sidebar.header("4. Vector Visualization")
    if st.sidebar.button("Generate t-SNE Map"):
        with st.spinner("Reducing dimensions..."):
            fig = build_tsne_figure(db_client)
            if fig:
                st.sidebar.plotly_chart(fig, use_container_width=True)
            else:
                st.sidebar.error("No vectors found. Process documents first.")
