#!/usr/bin/env python3
"""
Quick test script for Shopsphere standalone project
Verifies .env configuration and all error handling systems
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

print("=" * 70)
print("🧪 Shopsphere Standalone Project - Configuration Test")
print("=" * 70)

# Get the script directory
script_dir = Path(__file__).parent
project_root = script_dir.parent
env_path = project_root / ".env"

print(f"\n📁 Project location: {script_dir}")
print(f"📁 Project root: {project_root}")
print(f"🔍 Looking for .env at: {env_path}")
print(f"✅ .env exists: {env_path.exists()}")

if env_path.exists():
    print(f"📄 .env file size: {env_path.stat().st_size} bytes")
    
# Load environment variables
print("\n⏳ Loading environment variables...")
load_dotenv(env_path, override=False)

# Check for required keys
print("\n🔑 Checking environment variables:")
print("-" * 70)

required_vars = {
    "GROQ_API_KEY": "Groq API Key (REQUIRED, legacy GROK_API_KEY accepted)",
    "TAVILY_API_KEY": "Tavily API Key (Optional)",
}

results = {}
for var_name, description in required_vars.items():
    value = os.getenv(var_name)
    if var_name == "GROQ_API_KEY" and not value:
        # Backward compatibility with older env naming
        value = os.getenv("GROK_API_KEY")
    is_set = value is not None and value.strip() != ""
    
    if is_set:
        # Mask the key for security
        masked_value = value[:10] + "..." if len(value) > 10 else value
        status = "✅ SET"
        results[var_name] = True
    else:
        masked_value = "NOT SET"
        status = "⚠️  MISSING"
        results[var_name] = False
    
    print(f"{var_name:20} | {status:12} | {description}")
    if is_set:
        print(f"{'':20} | Value starts with: {masked_value}")

print("-" * 70)

# Test Groq initialization
print("\n🤖 Testing Groq initialization...")
try:
    from llm_factory import initialize_llm

    llm = initialize_llm()
    print(f"✅ Groq LLM initialized successfully")
    print(f"   Model: {getattr(llm, 'model_name', 'configured-by-env')}")
    print(f"   Temperature: 0")
    
except Exception as e:
    print(f"❌ Failed to initialize Groq LLM: {str(e)}")

# Test error handler
print("\n🛡️ Testing Error Handling System...")
try:
    from error_handler import (
        error_handler,
        QuotaExceededError,
        RateLimitError,
        InvalidAPIKeyError,
        format_error_for_ui,
    )
    
    print("✅ Error handler imported successfully")
    
    # Test error creation
    quota_error = QuotaExceededError()
    print(f"✅ QuotaExceededError: {quota_error.error_code}")
    
    rate_error = RateLimitError()
    print(f"✅ RateLimitError: {rate_error.error_code}")
    
    key_error = InvalidAPIKeyError()
    print(f"✅ InvalidAPIKeyError: {key_error.error_code}")
    
    # Test error formatting
    formatted = format_error_for_ui(quota_error)
    print(f"✅ Error UI formatting: {formatted['emoji']}")
    
except Exception as e:
    print(f"❌ Error handler test failed: {str(e)}")

# Test token monitoring
print("\n📊 Testing Token Monitoring System...")
try:
    from token_monitor import (
        token_counter,
        rate_limiter,
        token_budget,
    )
    
    print("✅ Token monitoring imported successfully")
    
    # Test token counting
    sample_text = "Tell me about your products"
    tokens = token_counter.count_tokens(sample_text)
    print(f"✅ Token counter: '{sample_text}' = {tokens} tokens")
    
    # Test rate limiter
    rate_check = rate_limiter.can_make_request(tokens=500)
    print(f"✅ Rate limiter: allowed={rate_check['allowed']}")
    
    # Test token budget
    budget_status = token_budget.get_budget_status()
    print(f"✅ Token budget: daily_limit={budget_status['daily']['limit']}")
    
except Exception as e:
    print(f"❌ Token monitoring test failed: {str(e)}")

# Summary
print("\n" + "=" * 70)
print("📊 Summary:")
print("=" * 70)

openai_set = results.get("GROQ_API_KEY", False)
tavily_set = results.get("TAVILY_API_KEY", False)

if openai_set:
    print("✅ GROQ_API_KEY is configured")
    print("   → Streamlit app can run")
    print("   → Part A, B, C agents can run")
    print("   → Error handling active")
    print("   → Token monitoring active")
else:
    print("⚠️  GROQ_API_KEY is NOT configured")
    print("   → Add it to .env: GROQ_API_KEY=...")

if tavily_set:
    print("\n✅ TAVILY_API_KEY is configured")
    print("   → Part B (Deep Agent) web search enabled")
else:
    print("\n⚠️  TAVILY_API_KEY is NOT configured")
    print("   → Optional: https://app.tavily.com")

print("\n" + "=" * 70)
print("🚀 Ready to Launch:")
print("=" * 70)
print("  1. Ensure GROQ_API_KEY is in .env")
print("  2. Run: ./run.sh")
print("  3. Or manually:")
print("     source venv/bin/activate")
print("     streamlit run streamlit_app.py")
print("=" * 70)
