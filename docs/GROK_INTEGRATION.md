# Groq Integration Guide

## Overview
ShopSphere is configured to use Groq as the LLM backend.

## Required Configuration
```env
GROQ_API_KEY=your-groq-api-key-here
GROQ_MODEL=llama-3.3-70b-versatile
GROQ_TEMPERATURE=0
```

## Runtime Integration
- `llm_factory.py` initializes Groq models through `initialize_llm()`.
- `groq_integration.py` provides direct Groq client setup.
- `grok_integration.py` remains as a compatibility shim for older imports.

## Validate Setup
```bash
python test_env.py
```

## Typical Usage
```bash
python part_a_basic_agent.py
python part_b_deep_agent.py
python part_c_multi_agent.py
streamlit run streamlit_app.py
```

## Troubleshooting
- Missing key: ensure `GROQ_API_KEY` is present in `.env`.
- 429 errors: reduce burst traffic and check account limits in [Groq Console](https://console.groq.com).
- Dependency issues: run `pip install -r requirements.txt`.
