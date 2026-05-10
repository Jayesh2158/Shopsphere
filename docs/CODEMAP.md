# ShopSphere Code Map

## Entry Points
- `streamlit_app.py`: main UI application.
- `test_env.py`: environment validation helper.

## Agent Layers
- `part_a_basic_agent.py`: baseline tools and agent setup.
- `part_b_deep_agent.py`: deep agent with web search.
- `part_c_multi_agent.py`: product agent, order agent, and orchestrator.

## Reliability And Platform Modules
- `error_handler.py`: exception normalization and presentation formatting.
- `token_monitor.py`: token counting, budget checks, and rate limiting.
- `llm_factory.py`: model/provider setup.
- `groq_integration.py`: Groq integration adapter.
- `grok_integration.py`: compatibility import shim.

## Project Documentation
- Root-level docs include quota handling, setup checklists, and provider integration notes.
