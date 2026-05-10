# ShopSphere Setup Complete (Groq)

## Setup Summary
This project is configured to run with Groq as the LLM provider.

## Minimum Steps
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# set GROQ_API_KEY
python test_env.py
streamlit run streamlit_app.py
```

## Required `.env`
```env
GROQ_API_KEY=your-groq-api-key-here
GROQ_MODEL=llama-3.3-70b-versatile
GROQ_TEMPERATURE=0
```

## Optional
```env
TAVILY_API_KEY=tvly-your-api-key-here
RATE_LIMIT_REQUESTS_PER_MINUTE=30
RATE_LIMIT_REQUESTS_PER_HOUR=500
RATE_LIMIT_TOKENS_PER_MINUTE=90000
TOKEN_DAILY_LIMIT=100000
TOKEN_MONTHLY_LIMIT=2000000
```

## Health Check
- `python test_env.py` passes
- app starts on `http://localhost:8501`
- no recurring 401/429 errors during normal use
