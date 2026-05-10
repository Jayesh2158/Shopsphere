"""
Backward compatibility wrapper for old imports.
Use `groq_integration.py` for all new integration code.
"""

from groq_integration import (  # noqa: F401
    ChatGroq as ChatGrok,
    get_groq_model_info as get_grok_model_info,
    initialize_groq_client as initialize_grok_client,
)
