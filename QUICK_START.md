# ShopSphere Quick Start (Groq)

## Fast Start
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# set GROQ_API_KEY in .env
python test_env.py
streamlit run streamlit_app.py
```

App URL: `http://localhost:8501`

## Required Env
```env
GROQ_API_KEY=your-groq-api-key-here
GROQ_MODEL=llama-3.3-70b-versatile
GROQ_TEMPERATURE=0
```

## Optional Env
```env
TAVILY_API_KEY=tvly-your-api-key-here
RATE_LIMIT_REQUESTS_PER_MINUTE=30
RATE_LIMIT_TOKENS_PER_MINUTE=90000
TOKEN_DAILY_LIMIT=100000
TOKEN_MONTHLY_LIMIT=2000000
```

## If you hit 429
- check `QUICK_FIX_QUOTA.md`
- verify usage limits in [Groq Console](https://console.groq.com)
