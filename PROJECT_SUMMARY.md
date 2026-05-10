# ShopSphere Project Summary

## Current LLM Stack
- Provider: Groq
- Default model: `llama-3.3-70b-versatile`
- API style: OpenAI-compatible endpoint (`https://api.groq.com/openai/v1`)

## Completed Migration Scope
- Legacy non-Groq runtime/config removed from active flow.
- Groq env variables standardized (`GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_TEMPERATURE`).
- Factory and integration modules updated.
- Test/setup docs aligned to Groq.
- Legacy `grok_integration.py` kept as compatibility wrapper.

## Runbook
```bash
python test_env.py
streamlit run streamlit_app.py
```

## Operational Notes
- 429 handling is documented in `QUICK_FIX_QUOTA.md`.
- Error normalization and retry behavior live in `error_handler.py`.
- Token/rate monitoring remains unchanged in `token_monitor.py`.
