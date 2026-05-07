# ShopSphere Standalone Project - Quick Start Guide

## 🚀 30-Second Setup

```bash
cd /Users/jchoudhary/Applications/Shopsphere
./run.sh
```

Done! App opens at http://localhost:8501

---

## 📋 Manual Setup (5 minutes)

### 1. Create Virtual Environment
```bash
cd /Users/jchoudhary/Applications/Shopsphere
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure API Keys
```bash
cp .env.example .env
# Edit .env and add your keys:
# OPENAI_API_KEY=sk-...
# TAVILY_API_KEY=tvly-... (optional)
```

### 4. Test Configuration
```bash
python test_env.py
```

**Expected output:**
```
✅ OPENAI_API_KEY | SET
✅ ChatOpenAI initialized successfully
✅ Error handler working
✅ Token monitoring working
```

### 5. Run the App
```bash
streamlit run streamlit_app.py
```

App opens at: **http://localhost:8501**

---

## 📁 Project Structure

```
Shopsphere/
├── streamlit_app.py              ← Main application
├── part_a_basic_agent.py         ← Basic agent (4 tools)
├── part_b_deep_agent.py          ← Deep agent (with web search)
├── part_c_multi_agent.py         ← Multi-agent orchestration
├── error_handler.py              ← Error handling system
├── token_monitor.py              ← Token & rate limiting
├── test_env.py                   ← Configuration test
├── run.sh                        ← Automated setup script
├── requirements.txt              ← Python dependencies
├── .env.example                  ← Configuration template
├── .env                          ← Your configuration (create from .env.example)
├── .gitignore                    ← Git ignore rules
└── README.md                     ← This file
```

---

## 🎯 Features

### Core Capabilities
- 🔍 **Product Search** - AI-powered search with filters
- 💬 **Smart Assistant** - Multi-agent routing & orchestration
- 📦 **Order Tracking** - Real-time status updates
- 💳 **Coupon Management** - Discount codes
- 📊 **Usage Dashboard** - Real-time statistics

### Error Handling
- ✅ **Quota Protection** - 429 error handling
- ✅ **Rate Limiting** - Auto-retry with backoff
- ✅ **Token Budget** - Daily/monthly limits
- ✅ **Pre-flight Checks** - Prevent over-quota requests
- ✅ **Error History** - Track last 100 errors

### Monitoring
- 📈 **Real-time Stats** - Requests/min, tokens/min
- 🎚️ **Budget Tracking** - Daily & monthly usage
- ⚠️ **Smart Warnings** - Alerts at 60%, 80%, 95%
- 🔍 **Error Reporting** - Detailed error logs

---

## ⚙️ Configuration

### Required
```env
OPENAI_API_KEY=sk-your-api-key-here
```

### Optional but Recommended
```env
# Rate Limiting
RATE_LIMIT_REQUESTS_PER_MINUTE=30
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

---

## 🧪 Testing

### Quick Environment Test
```bash
python test_env.py
```

### Test Error Handling
```bash
# Simulate rate limit error
python -c "from error_handler import RateLimitError; raise RateLimitError()"

# Simulate quota exceeded error
python -c "from error_handler import QuotaExceededError; raise QuotaExceededError()"
```

### Monitor Usage in App
1. Run the app: `streamlit run streamlit_app.py`
2. Navigate to **Settings** page
3. View **Usage Statistics** dashboard

---

## 🆘 Troubleshooting

### Module Not Found
```bash
# Ensure venv is activated
source venv/bin/activate

# Reinstall requirements
pip install -r requirements.txt
```

### API Key Errors
```bash
# Verify key is in .env
grep OPENAI_API_KEY .env

# Test key loading
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print(os.getenv('OPENAI_API_KEY')[:10] + '...')"
```

### Port Already In Use (8501)
```bash
# Use different port
streamlit run streamlit_app.py --server.port 8502
```

### Out of Memory with Large Models
```bash
# Use lighter model in .env
OPENAI_MODEL=gpt-4o-mini
```

---

## 📚 Documentation Files

- **README.md** - This file
- **error_handler.py** - Error handling system (docstrings)
- **token_monitor.py** - Token monitoring system (docstrings)
- **.env.example** - Configuration reference

---

## 🔗 External Resources

- **OpenAI API Status**: https://status.openai.com
- **API Keys**: https://platform.openai.com/api-keys
- **Billing**: https://platform.openai.com/account/billing/overview
- **Error Codes**: https://platform.openai.com/docs/guides/error-codes/api-errors
- **Tavily API**: https://app.tavily.com

---

## 💡 Pro Tips

1. **Start Conservative**
   - Set `TOKEN_DAILY_LIMIT=50000` initially
   - Increase based on usage

2. **Monitor Regularly**
   - Check Settings → Usage Statistics daily
   - Watch for trends

3. **Use Specific Queries**
   - Shorter queries = fewer tokens
   - More specific = fewer retries

4. **Clear Chat History**
   - Periodic cleanup reduces overhead
   - Keeps context window fresh

5. **Test Locally First**
   - Verify setup with `test_env.py`
   - Test error handling manually
   - Check usage dashboard

---

## 🚀 Deployment

### Local Deployment (Development)
```bash
./run.sh
```

### Server Deployment
```bash
# Install via pip
pip install -r requirements.txt

# Set environment variables
export OPENAI_API_KEY="sk-..."
export RATE_LIMIT_REQUESTS_PER_MINUTE=20  # More conservative

# Run app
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

---

## 📞 Support

### Issues?
1. Run `test_env.py` to verify setup
2. Check `.env` configuration
3. Review error messages in Settings → Usage Statistics
4. Check OpenAI API status: https://status.openai.com

### Documentation
- Full error handling guide in `error_handler.py`
- Token system documentation in `token_monitor.py`
- Configuration options in `.env.example`

---

## ✅ Status: Production Ready

All systems tested and verified:
- ✅ Error handling active
- ✅ Token monitoring enabled
- ✅ Rate limiting enforced
- ✅ Pre-flight checks operational
- ✅ User guidance comprehensive

**Ready for Production** 🎉
