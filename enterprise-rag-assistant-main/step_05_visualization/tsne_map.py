"""2D t-SNE plot of document vectors in Qdrant."""

import numpy as np
import plotly.express as px
import streamlit as st
from sklearn.manifold import TSNE


def build_tsne_figure(qdrant_client, collection_name: str = "my_documents"):
    try:
        points, _ = qdrant_client.scroll(
            collection_name=collection_name,
            limit=500,
            with_vectors=True,
            with_payload=True,
        )
        if not points:
            return None

        vectors = np.array([p.vector for p in points])
        labels = [
            p.payload.get("page_content", "Unknown")[:100] + "..."
            for p in points
        ]

        tsne = TSNE(
            n_components=2,
            random_state=42,
            perplexity=min(30, len(vectors) - 1),
        )
        reduced = tsne.fit_transform(vectors)

        return px.scatter(
            x=reduced[:, 0],
            y=reduced[:, 1],
            hover_name=labels,
            title="2D Vector Map (t-SNE)",
            labels={"x": "Dimension 1", "y": "Dimension 2"},
            template="plotly_dark",
        )
    except Exception as e:
        st.error(f"Visualization error: {e}")
        return None
