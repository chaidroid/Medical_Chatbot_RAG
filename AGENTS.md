## Workspace (`Repos_51`)

This folder is the **parent workspace**. Cursor rules for Medical Assist AI live in `medical-assist-ai/.cursor/rules/` (folder may still be named `enterprise-rag-assistant-main` until renamed).

| Area | Entry | Context docs |
|------|--------|----------------|
| **Medical Assist AI** (active) | [`medical-assist-ai/AGENTS.md`](medical-assist-ai/AGENTS.md) | `medical-assist-ai/context/` |

### Before non-trivial work

1. Open `medical-assist-ai/AGENTS.md` (or `enterprise-rag-assistant-main/AGENTS.md` if folder not renamed yet).
2. Read the five core files under that project's `context/`.
3. Follow step-folder order (`step_01_authentication` … `step_06_query`) and `core/` modules.

### Root `context/` (separate product)

Root [`context/`](context/) holds **Market Scanner** Go API specs — not Medical Assist AI.

After meaningful changes, update `medical-assist-ai/context/progress-tracker.md`.
