# Shopsphere Standalone Project - Complete Setup Guide

## Project Overview

**Shopsphere** is a completely independent, production-ready Streamlit application with:
- ✅ Multi-agent AI orchestration (Product & Order agents)
- ✅ Comprehensive error handling (429, 401, 500+ errors)
- ✅ Token monitoring & rate limiting
- ✅ Real-time usage dashboard
- ✅ Pre-flight validation checks
- ✅ Automatic retry with exponential backoff

**Location:** `/Users/jchoudhary/Applications/Shopsphere`

---

## Quick Start (30 seconds)

```bash
cd /Users/jchoudhary/Applications/Shopsphere
./run.sh
```

Then open: **http://localhost:8501**

---

## Manual Setup

### Step 1: Navigate to Project
```bash
cd /Users/jchoudhary/Applications/Shopsphere
```

### Step 2: Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure API Keys

**Option A: Copy existing .env**
```bash
cp /Users/jchoudhary/Applications/genai-rag-agenticai/Shopsphere/.env .env
```

**Option B: Create new .env**
```bash
cp .env.example .env
# Edit .env with your API keys
```

### Step 5: Verify Configuration
```bash
python test_env.py
```

Expected output:
```
✅ OPENAI_API_KEY | SET
✅ ChatOpenAI initialized successfully
✅ Error handler working
✅ Token monitoring working
```

### Step 6: Run Application
```bash
streamlit run streamlit_app.py
```

App opens at: **http://localhost:8501**

---

## Project Structure

```
/Users/jchoudhary/Applications/Shopsphere/
│
├── 📄 Core Application
│   ├── streamlit_app.py           Main Streamlit app
│   ├── part_a_basic_agent.py      Basic agent (4 tools)
│   ├── part_b_deep_agent.py       Deep agent (Tavily search)
│   └── part_c_multi_agent.py      Multi-agent orchestrator
│
├── 🛡️ Error & Monitoring
│   ├── error_handler.py           Error handling system
│   └── token_monitor.py           Token monitoring & rate limiting
│
├── ⚙️ Configuration
│   ├── .env                       Your configuration (private)
│   ├── .env.example               Configuration template
│   ├── requirements.txt           Python dependencies
│   └── .gitignore                 Git ignore rules
│
├── 🧪 Testing & Setup
│   ├── test_env.py               Configuration test
│   └── run.sh                    Automated setup script
│
├── 📚 Documentation
│   ├── README.md                 Project overview
│   ├── QUICK_START.md            Quick start guide
│   └── setup.md                  This file
│
└── venv/                          Virtual environment (auto-created)
```

---

## Key Features

### 🎯 Multi-Agent System

**Product Agent** (5 tools):
- Search products by keyword, category, price
- Get product details & inventory
- Personalized recommendations
- Apply coupon codes

**Order Agent** (4 tools):
- Track orders in real-time
- Cancel orders
- Get shipment status
- Process returns

**Router**:
- Auto-classifies user queries
- Routes to appropriate agent
- Handles complex multi-turn conversations

### 🛡️ Error Handling

All 429 quota errors are now handled:

| Error | Handling |
|-------|----------|
| 429 Quota Exceeded | Block with billing link |
| 429 Rate Limited | Auto-retry (up to 3x) |
| 401 Invalid Key | Block with setup guide |
| 500/502/503 Server Error | Auto-retry with backoff |
| Token Limit | Pre-flight block |

### 📊 Monitoring Dashboard

**Settings page shows:**
- Daily token budget usage (%)
- Requests per minute
- Tokens per minute
- Real-time statistics

**Warnings:**
- 🟢 < 60%: OK
- 🟡 60-80%: Info
- 🟠 80-95%: Warning
- 🔴 > 95%: Critical

### ⚡ Auto-Retry Logic

Rate-limited requests automatically retry:
- 1st attempt: Immediate
- 2nd attempt: Wait 2-3 seconds
- 3rd attempt: Wait 4-6 seconds
- With ±20% random jitter

---

## Configuration Guide

### Required (.env)

```env
OPENAI_API_KEY=sk-your-api-key-here
```

Get from: https://platform.openai.com/api-keys

### Optional but Recommended

```env
# Rate Limiting
RATE_LIMIT_REQUESTS_PER_MINUTE=30
RATE_LIMIT_REQUESTS_PER_HOUR=500
RATE_LIMIT_TOKENS_PER_MINUTE=90000

# Token Budget
TOKEN_DAILY_LIMIT=100000
TOKEN_MONTHLY_LIMIT=2000000

# Error Recovery
MAX_RETRIES=3
DEBUG_MODE=false
```

### Optional (Web Search)

```env
TAVILY_API_KEY=tvly-your-api-key-here
```

Get from: https://app.tavily.com (free tier)

---

## Usage

### Start Application

**Using the run script (recommended):**
```bash
./run.sh
```

**Manual start:**
```bash
source venv/bin/activate
streamlit run streamlit_app.py
```

### Navigate Pages

1. **🏠 Home** - Overview & metrics
2. **🔍 Product Search** - Search & browse
3. **📦 Orders** - Track & manage
4. **💬 AI Assistant** - Chat interface
5. **⚙️ Settings** - Configuration & stats

### Using AI Assistant

1. Ask questions naturally
2. Examples:
   - "Find me wireless headphones under $100"
   - "Track my order ORD-12345"
   - "Apply coupon code SAVE20"

### Monitor Usage

1. Go to **Settings** page
2. View **Usage Statistics**
3. Check daily budget %
4. Monitor requests/minute

---

## Troubleshooting

### Virtual Environment Issues

**Problem:** `ModuleNotFoundError`

**Solution:**
```bash
source venv/bin/activate
pip install -r requirements.txt
```

### API Key Errors

**Problem:** `401 Unauthorized`

**Solution:**
```bash
# Verify key in .env
grep OPENAI_API_KEY .env

# Get new key: https://platform.openai.com/api-keys
# Copy full key (starts with sk-)
```

### Port Already In Use

**Problem:** `Port 8501 already in use`

**Solution:**
```bash
streamlit run streamlit_app.py --server.port 8502
```

### Rate Limiting (429)

**Problem:** Frequent 429 errors

**Solution:**
```env
# In .env, make limits more conservative:
RATE_LIMIT_REQUESTS_PER_MINUTE=20
RATE_LIMIT_TOKENS_PER_MINUTE=60000
```

### Out of Quota

**Problem:** `429 You exceeded your current quota`

**Solution:**
1. Check billing: https://platform.openai.com/account/billing/overview
2. Add payment method if expired
3. Wait for billing cycle reset
4. Set lower `TOKEN_DAILY_LIMIT` in .env

---

## Testing

### Test Configuration

```bash
python test_env.py
```

### Test Error Handling

**Simulate rate limit:**
```bash
python -c "from error_handler import RateLimitError; raise RateLimitError()"
```

**Simulate quota exceeded:**
```bash
python -c "from error_handler import QuotaExceededError; raise QuotaExceededError()"
```

**Check error history:**
```bash
python -c "from error_handler import error_handler; print(error_handler.get_error_report())"
```

---

## Development

### Adding New Features

**For new agent tools:**
1. Edit `part_c_multi_agent.py`
2. Add `@tool` decorated function
3. Register in agent definition

**For new pages:**
1. Edit `streamlit_app.py`
2. Add new `elif page ==` section
3. Use existing error handling pattern

### Running Tests

```bash
pytest tests/  # If tests exist
```

### Code Quality

```bash
black .        # Format code
flake8 .       # Lint
mypy .         # Type check
```

---

## Deployment

### Local Development
```bash
./run.sh
```

### Server Deployment
```bash
pip install -r requirements.txt
export OPENAI_API_KEY="sk-..."
streamlit run streamlit_app.py --server.address 0.0.0.0 --server.port 8501
```

### Docker Deployment
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8501
CMD ["streamlit", "run", "streamlit_app.py"]
```

```bash
docker build -t shopsphere .
docker run -p 8501:8501 -e OPENAI_API_KEY=sk-... shopsphere
```

---

## Performance Tips

1. **Reduce Token Usage**
   - Ask specific questions
   - Use shorter messages
   - Clear chat history periodically

2. **Avoid Rate Limiting**
   - Space out requests
   - Don't send rapid queries
   - Use longer, complete queries

3. **Monitor Budget**
   - Check Settings daily
   - Set conservative `TOKEN_DAILY_LIMIT`
   - Watch for usage spikes

4. **Optimize Models**
   - Use `gpt-4o-mini` for cost-efficiency
   - Avoid larger models unless needed
   - Check pricing regularly

---

## Support & Resources

### Official Documentation
- **OpenAI Status**: https://status.openai.com
- **API Docs**: https://platform.openai.com/docs
- **Pricing**: https://platform.openai.com/pricing
- **Billing**: https://platform.openai.com/account/billing/overview

### Error Codes
- **429**: Rate limited or quota exceeded
- **401**: Invalid API key
- **500/502/503**: Server issues
- **context_length_exceeded**: Message too long

### Getting Help
1. Run `test_env.py` for diagnostics
2. Check `.env` configuration
3. Review error messages in Settings
4. Check OpenAI status page

---

## Maintenance

### Regular Tasks

**Daily:**
- Check Settings → Usage Statistics
- Monitor for errors

**Weekly:**
- Review error logs
- Check API status
- Verify budget usage

**Monthly:**
- Check OpenAI billing
- Review token consumption patterns
- Update dependencies: `pip list --outdated`

### Updating Dependencies

```bash
source venv/bin/activate
pip install --upgrade -r requirements.txt
```

---

## Summary

✅ **Shopsphere is:**
- Completely standalone
- Independently configured
- Production-ready
- Fully error-handled
- Actively monitoring
- Automatically retrying
- User-friendly
- Well-documented

✅ **Ready to use immediately**

```bash
cd /Users/jchoudhary/Applications/Shopsphere
./run.sh
```

---

**Status: 🟢 Production Ready**

All systems tested and operational. Ready for immediate use.
