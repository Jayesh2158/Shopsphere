"""
LLM Factory
Initializes Groq-backed chat models via a single interface.
"""

import os
from typing import Optional
from groq_integration import ChatGroq

DEPRECATED_MODEL_MAP = {
    "mixtral-8x7b-32768": "llama-3.3-70b-versatile",
}

RATE_LIMIT_FALLBACK_MODEL = "llama-3.1-8b-instant"


def _normalize_model_name(model: str) -> str:
    """Map deprecated model names to supported Groq models."""
    normalized = DEPRECATED_MODEL_MAP.get(model, model)
    if normalized != model:
        print(
            f"⚠️  Model '{model}' is deprecated. "
            f"Using '{normalized}' instead."
        )
    return normalized


def get_llm_provider() -> str:
    """
    Get the configured LLM provider from environment.
    
    Returns:
        str: Provider name (always 'groq').
    """
    provider = os.getenv("LLM_PROVIDER", "groq").lower().strip()
    if provider in ["grok", "gemini"]:
        return "groq"
    if provider != "groq":
        print(f"⚠️  Unknown LLM_PROVIDER '{provider}', defaulting to 'groq'")
    return "groq"


def initialize_llm(
    provider: Optional[str] = None,
    **kwargs
) -> ChatGroq:
    """
    Initialize and return the configured LLM provider.
    
    Args:
        provider (str, optional): LLM provider (accepted: 'groq' or legacy 'grok').
                                  If None, reads from LLM_PROVIDER env var.
        **kwargs: Provider-specific parameters.
    
    Returns:
        ChatGroq: Initialized LLM client.
    
    Raises:
        ValueError: If provider is not supported or API key is missing.
    
    Example:
        >>> llm = initialize_llm()  # Uses LLM_PROVIDER env var
        >>> llm = initialize_llm(provider="groq")  # Force Groq
        >>> response = llm.invoke("Hello!")
    """

    if provider is None:
        provider = get_llm_provider()

    provider = provider.lower().strip()
    if provider in ["gemini", "grok"]:
        provider = "groq"
    if provider != "groq":
        raise ValueError("Unsupported LLM provider. Supported providers: ['groq']")

    api_key = (
        kwargs.pop("api_key", None)
        or os.getenv("GROQ_API_KEY")
        or os.getenv("GROK_API_KEY")
    )
    if not api_key:
        raise ValueError(
            "Groq API key not found. Set GROQ_API_KEY environment variable."
        )

    model = (
        kwargs.pop("model", None)
        or os.getenv("GROQ_MODEL")
        or os.getenv("GROK_MODEL")
        or "llama-3.3-70b-versatile"
    )
    model = _normalize_model_name(model)
    temperature = kwargs.pop("temperature", None)
    if temperature is None:
        temperature = float(os.getenv("GROQ_TEMPERATURE", os.getenv("GROK_TEMPERATURE", 0)))

    return ChatGroq(
        api_key=api_key,
        model=model,
        temperature=temperature,
        **kwargs
    )


def get_provider_info(provider: Optional[str] = None) -> dict:
    """
    Get information about an LLM provider.
    
    Args:
        provider (str, optional): Provider name. If None, uses configured provider.
    
    Returns:
        dict: Provider information including model, capabilities, etc.
    """
    
    _ = provider  # retained for API compatibility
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
            "tool_use": True,
            "rate_limit": "Account-tier dependent",
            "recommended_primary_model": "llama-3.3-70b-versatile",
            "recommended_rate_limit_fallback_model": RATE_LIMIT_FALLBACK_MODEL,
        }
    }


def list_available_providers() -> list:
    """
    List all available LLM providers.
    
    Returns:
        list: List of provider names.
    """
    return ["groq"]


def switch_provider(new_provider: str) -> str:
    """
    Dynamically switch LLM provider (for testing/debugging).
    
    Args:
        new_provider (str): Provider name ('groq' only).
    
    Returns:
        str: Confirmed provider name.
    
    Raises:
        ValueError: If provider is not supported.
    """
    
    new_provider = new_provider.lower().strip()
    
    if new_provider == "grok":
        new_provider = "groq"

    if new_provider not in list_available_providers():
        raise ValueError(
            f"Unsupported provider: {new_provider}. "
            f"Available: {list_available_providers()}"
        )
    
    # Update environment variable (runtime switch)
    os.environ["LLM_PROVIDER"] = new_provider
    
    return new_provider
