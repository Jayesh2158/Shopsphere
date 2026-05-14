"""
Groq Integration Module
Provides ChatGroq class compatible with LangChain via Groq's OpenAI-compatible endpoint.
"""

import os
from typing import Optional
from langchain_openai import ChatOpenAI


def initialize_groq_client(
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    temperature: Optional[float] = None
) -> ChatOpenAI:
    """Initialize and return a Groq-compatible LangChain chat model."""
    if api_key is None:
        api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "Groq API key not found. "
            "Set GROQ_API_KEY environment variable or pass api_key parameter."
        )

    if model is None:
        model = os.getenv("GROQ_MODEL") or os.getenv("GROK_MODEL") or "llama-3.3-70b-versatile"

    if temperature is None:
        temperature = float(os.getenv("GROQ_TEMPERATURE", 0))

    return ChatOpenAI(
        api_key=api_key,
        model=model,
        temperature=temperature,
        base_url="https://api.groq.com/openai/v1",
        max_retries=2,
        timeout=60.0
    )


class ChatGroq(ChatOpenAI):
    """Extended ChatOpenAI class specifically configured for Groq."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "llama-3.3-70b-versatile",
        temperature: float = 0,
        **kwargs
    ):
        if api_key is None:
            api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise ValueError(
                "Groq API key required. Set GROQ_API_KEY environment variable."
            )

        super().__init__(
            api_key=api_key,
            model=model,
            temperature=temperature,
            base_url="https://api.groq.com/openai/v1",
            **kwargs
        )

    @property
    def _llm_type(self) -> str:
        return "groq"


def get_groq_model_info() -> dict:
    """Get Groq model information and capabilities."""
    return {
        "name": "Groq",
        "provider": "Groq",
        "default_model": "llama-3.3-70b-versatile",
        "api_endpoint": "https://api.groq.com/openai/v1",
        "models": [
            {
                "name": "llama-3.3-70b-versatile",
                "context_window": 131072,
                "description": "High quality general-purpose model"
            },
            {
                "name": "llama-3.1-8b-instant",
                "context_window": 131072,
                "description": "Low-latency lightweight model"
            }
        ],
        "features": {
            "streaming": True,
            "vision": False,
            "function_calling": True,
            "tool_use": True
        }
    }
