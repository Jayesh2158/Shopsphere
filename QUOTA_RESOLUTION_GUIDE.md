# Groq 429 / Quota Resolution Guide

## Symptoms
- `429 Too Many Requests`
- intermittent request failures during traffic bursts

## Root Causes
- account tier rate caps exceeded
- too many concurrent requests
- token/request ceilings reached in a short window

## Resolution Steps
1. Confirm `.env` contains `GROQ_API_KEY`.
2. Validate key and usage limits in [Groq Console](https://console.groq.com).
3. Lower local request pressure:
   - reduce `RATE_LIMIT_REQUESTS_PER_MINUTE`
   - reduce `RATE_LIMIT_TOKENS_PER_MINUTE`
4. Retry with backoff (already handled by `error_handler.py`).
5. Re-run `python test_env.py` and relaunch app.

## Suggested Limits for Development
```env
RATE_LIMIT_REQUESTS_PER_MINUTE=20
RATE_LIMIT_REQUESTS_PER_HOUR=400
RATE_LIMIT_TOKENS_PER_MINUTE=60000
TOKEN_DAILY_LIMIT=100000
TOKEN_MONTHLY_LIMIT=2000000
```

## Validation Checklist
- [ ] `GROQ_API_KEY` present in `.env`
- [ ] `python test_env.py` passes
- [ ] No repeated 429s during normal usage
- [ ] Streamlit app responds consistently

## Related Files
- `error_handler.py`
- `token_monitor.py`
- `QUICK_FIX_QUOTA.md`
