"""Process RAM usage for the Streamlit app."""

import psutil


def get_memory_usage() -> tuple[float, float]:
    process = psutil.Process()
    ram_mb = process.memory_info().rss / (1024 * 1024)
    percent = psutil.virtual_memory().percent
    return ram_mb, percent
