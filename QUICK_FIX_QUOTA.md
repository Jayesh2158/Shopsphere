# QUICK FIX: Resolve Groq 429 Errors

## Problem
You may see:

```text
429 Too Many Requests
```

## Fast Resolution
1. Verify your `GROQ_API_KEY` is set in `.env`.
2. Check account limits and usage in [Groq Console](https://console.groq.com).
3. Reduce request burst rate and retry.
4. Run `python test_env.py` to validate config.

## Recommended `.env`
```env
GROQ_API_KEY=your-groq-api-key-here
GROQ_MODEL=llama-3.3-70b-versatile
GROQ_TEMPERATURE=0
RATE_LIMIT_REQUESTS_PER_MINUTE=20
RATE_LIMIT_TOKENS_PER_MINUTE=60000
# Optional lower-cost/lower-latency fallback during heavy usage:
# GROQ_MODEL=llama-3.1-8b-instant
```

## Verify
```bash
python test_env.py
```

Expected highlights:
- `GROQ_API_KEY` configured
- Groq LLM initialized successfully

## Notes
- 429 errors are usually burst/rate-limit issues, not necessarily invalid credentials.
- Keep retries spaced and prefer fewer concurrent requests during development.
