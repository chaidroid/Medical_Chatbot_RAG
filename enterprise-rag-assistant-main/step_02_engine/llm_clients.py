"""Groq LLM (LangChain) and raw Groq client for chat completions."""

from langchain_groq import ChatGroq
from groq import Groq


def create_llm_clients(groq_api_key: str):
    llm = ChatGroq(
        groq_api_key=groq_api_key,
        model_name="llama-3.1-8b-instant",
        temperature=0,
    )
    groq_client = Groq(api_key=groq_api_key)
    return llm, groq_client
