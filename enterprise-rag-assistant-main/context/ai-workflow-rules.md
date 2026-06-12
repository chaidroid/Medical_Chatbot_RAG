# AI workflow rules

## Approach

Build incrementally against **`context/`** specs and **`.cursor/rules/`**. Do not invent product behavior not defined there. Prefer extending existing `step_*` and `core/` modules over new top-level scripts.

## Scoping rules

- One feature unit at a time (e.g. “improve SQL retry”, “add PDF metadata to context”).
- Small, verifiable diffs; run `streamlit run app.py` or import check after changes.
- Do not mix unrelated boundaries (e.g. UI + SQL schema rewrite) in one step.

## When to split work

Split if a change combines:

- UI sidebar step + deep pipeline rewrite
- Multiple new external dependencies
- Behavior not specified in context files

## Missing requirements

- Do not guess new features; add open questions to `progress-tracker.md`.
- Clarify ambiguous behavior in the relevant `context/*.md` file first.

## Protected files

Do not modify unless asked:

- User’s `qdrant_storage/` data
- Committed secrets or real API keys

## Keeping docs in sync

| Change type | Update |
|-------------|--------|
| New module or folder | `architecture.md`, `progress-tracker.md` |
| New user-facing step | `project-overview.md`, `.cursor/rules/project-structure.mdc` |
| Convention change | `code-standards.md` |

## Verification

```bash
python -c "from core.pipeline.orchestrator import get_unified_answer; print('ok')"
streamlit run app.py
```
