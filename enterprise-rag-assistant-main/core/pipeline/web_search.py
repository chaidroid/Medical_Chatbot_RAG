"""Supplementary live context from DuckDuckGo."""

import time

from langchain_community.tools import DuckDuckGoSearchRun


def perform_web_search(query: str):
    start_time = time.time()
    try:
        results = DuckDuckGoSearchRun().invoke(query)
        return results, time.time() - start_time
    except Exception as e:
        print(f"Web search failed: {e}")
        return f"Failed to retrieve web context: {e}", time.time() - start_time
