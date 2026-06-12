"""Load API keys from .env only — nothing shown in the UI."""

import os


def _load_dotenv_if_present() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass


def load_groq_api_key() -> str | None:
    _load_dotenv_if_present()
    return os.environ.get("GROQ_API_KEY", "").strip() or None


def configure_langsmith_from_env() -> None:
    _load_dotenv_if_present()
    key = os.environ.get("LANGSMITH_API_KEY", "").strip()
    if key:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_API_KEY"] = key
        os.environ["LANGCHAIN_PROJECT"] = "Medical-Assist-AI"
