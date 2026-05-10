# ShopSphere Architecture

## System Overview
The system is a Python monorepo-style app with one Streamlit UI entrypoint and multiple agent modules that encapsulate retail support capabilities.

## Runtime Modules
- `streamlit_app.py`: UI shell, session state, error display, token status display, and orchestration entrypoint.
- `llm_factory.py`: LLM initialization abstraction for provider setup.
- `part_a_basic_agent.py`: baseline tools and single-agent execution path.
- `part_b_deep_agent.py`: enhanced agent path with Tavily-based web search.
- `part_c_multi_agent.py`: multi-agent specialization (product/order) and orchestrator routing.
- `error_handler.py`: domain-specific exception mapping and UI-safe formatting.
- `token_monitor.py`: token tracking, budget status, and rate limiting.
- `groq_integration.py`: Groq model integration (with compatibility wrapper in `grok_integration.py`).

## Data And Tooling Characteristics
- Tool functions currently use in-memory/sample datasets for products, orders, and promotions.
- Multi-agent orchestration uses routing keywords and specialized tool sets.
- External dependencies include LangChain ecosystem, Streamlit, and optional live web search.

## Configuration
- Environment variables loaded from `.env`.
- Example configuration file provided in `.env.example`.

## Quality And Operations
- Error classes and UI-friendly failure handling are integrated.
- Quota and rate-limit guidance is documented in project markdown files.
