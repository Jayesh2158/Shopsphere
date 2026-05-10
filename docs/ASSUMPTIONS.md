# ShopSphere Assumptions

## Confirmed Assumptions
- Current project is initialized in install mode for Rosetta docs (not an upgrade migration).
- Existing product/order datasets are example data and not production databases.

## Open Assumptions
- Final deployment target (local-only vs hosted service) is not yet explicitly documented.
- Canonical LLM provider is Groq unless future requirements expand provider scope.
- Test automation scope and CI policy are not yet defined in project docs.

## Follow-up Questions
- Should Rosetta initialization also include `docs/REQUIREMENTS/*` and `docs/PATTERNS/*` starter files now?
