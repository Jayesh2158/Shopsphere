# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

All commands assume the venv at the **project root** (one level above `app/`) is active.

```bash
# One-shot setup + launch (creates venv, installs deps, loads .env, runs Streamlit)
bash app/run.sh

# Manual setup
python3 -m venv venv && source venv/bin/activate
pip install -r app/requirements.txt

# Validate .env and core subsystems (no LLM call until initialize_llm)
python app/test_env.py

# Launch the UI (must `cd app/` first — modules use sibling imports)
cd app && streamlit run streamlit_app.py
cd app && streamlit run streamlit_app.py --server.port 8502  # alt port

# Run an individual agent stage end-to-end (each has its own __main__ demo)
cd app && python part_a_basic_agent.py
cd app && python part_b_deep_agent.py     # needs TAVILY_API_KEY
cd app && python part_c_multi_agent.py

# Code quality (declared in requirements.txt; no config files present)
cd app && black *.py && flake8 *.py && mypy *.py
cd app && pytest -v                       # no test_*.py files exist yet besides test_env.py (not a pytest module)
```

## Architecture

ShopSphere is a Streamlit-fronted, Groq-backed retail assistant built as a **layered progression** of three agent designs (Parts A → B → C). `streamlit_app.py` is the production entrypoint and consumes only Part C; Parts A and B remain as standalone, runnable reference implementations of earlier stages.

**Agent layering (in `app/`):**
- `part_a_basic_agent.py` — single ReAct agent with 4 catalog tools. Baseline.
- `part_b_deep_agent.py` — Part A's tools + Tavily web search for live market data.
- `part_c_multi_agent.py` — production design: splits the 9-tool monolith into two specialized ReAct agents (5 product tools, 4 order tools) coordinated by `orchestrate()` and `keyword_router()`. Tools are inlined per file (duplicated rather than shared) so each part runs standalone.

**Routing:** `keyword_router()` in part_c uses regex + keyword sets to dispatch to `product_agent` or `order_agent`. Order-ID/tracking-number patterns are strong signals; ties and zero-match queries default to product. There is no LLM-based supervisor — see the `REFLECTION_C5` block in part_c for the documented evolution path.

**LLM stack:** `llm_factory.initialize_llm()` returns a `ChatGroq` (subclass of `ChatOpenAI` pointed at `https://api.groq.com/openai/v1`). The provider name normalizes `grok`/`gemini` → `groq` and deprecated `mixtral-8x7b-32768` → `llama-3.3-70b-versatile`. Env var names also normalize: `GROQ_API_KEY` is preferred but legacy `GROK_API_KEY`/`GROK_MODEL`/`GROK_TEMPERATURE` are still read as fallbacks — keep both branches when touching this code.

**Cross-cutting modules** (imported by `streamlit_app.py`):
- `error_handler.py` — domain exceptions (`QuotaExceededError`, `RateLimitError`, `InvalidAPIKeyError`) with user-facing messages, plus `format_error_for_ui()` and an `error_handler` singleton.
- `token_monitor.py` — `token_counter` (tiktoken with char/4 fallback), `rate_limiter` (per-minute/hour), `token_budget` (daily/monthly). Limits come from `RATE_LIMIT_*` and `TOKEN_*` env vars.
- `guardrails.py` — `InputValidator` (prompt-injection / SQLi / XSS pattern matching, length caps), `OutputFilter`, `APIKeyValidator`, three `SafetyLevel`s.

When adding a new tool, decide which part(s) it belongs to. If it's order- or product-specific, add it to the matching list in part_c's `build_product_agent` / `build_order_agent` **and** update the keyword sets (`PRODUCT_KEYWORDS` / `ORDER_KEYWORDS`) so the router can find it.

## Configuration notes

- `.env` lives at the **project root**, not in `app/`. `streamlit_app.py` looks for `app/.env` first, then falls back to CWD-based `load_dotenv()`; `test_env.py` resolves `script_dir.parent / ".env"`. If you add a new entrypoint, mirror this lookup.
- `LLM_PROVIDER` accepts `groq` (or legacy `grok`/`gemini` which silently remap). Only Groq is actually supported — `initialize_llm()` raises on anything else.
- The README's "Configuration Guide" section still shows the legacy `GROK_*` variable names. The current `.env.example` and code path prefer `GROQ_*` — treat `.env.example` as the source of truth.
