shimmerAI-Shopsphere
Streamlit UI Implementation | Multi-Agent Retail Assistant Platform
Powered by Groq API

Build Status: ✅ Ready for Production
Error Handling: ✅ Comprehensive (429, 401, 500+)
Token Monitoring: ✅ Active
Rate Limiting: ✅ Enforced
LLM: Groq (`llama-3.3-70b-versatile` by default)

Features:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 Product Search      - AI-powered search with filters
💬 Smart Assistant     - Multi-agent routing & orchestration
📦 Order Tracking      - Real-time status & shipments
💳 Coupon Management   - Discount codes & savings
🛒 Shopping Cart       - Cart management (coming soon)
⚙️ Settings Dashboard  - Usage stats & configuration
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Quick Start:
  1. python3 -m venv venv
  2. source venv/bin/activate
  3. pip install -r requirements.txt
  4. cp .env.example .env && edit .env (add GROQ_API_KEY)
  5. streamlit run streamlit_app.py

⚠️ IMPORTANT - Groq Rate Limits:
  If you encounter 429 errors, see: QUICK_FIX_QUOTA.md
  → Includes account checks and mitigation steps

Documentation:
  • README.md                 - Overview & features
  • QUICK_FIX_QUOTA.md        - Fast 429/rate-limit fix
  • QUOTA_RESOLUTION_GUIDE.md - Complete troubleshooting guide
  • GROK_INTEGRATION.md       - Groq integration details

Status: 🟢 Production Ready
