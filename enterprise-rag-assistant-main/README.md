# Medical Assist AI

Medical assistant: **Streamlit** UI, **Qdrant** vector DB, **Groq** LLM, hospital patient SQL, hybrid document retrieval.

## Folder structure

```
.cursor/rules/          # Cursor agent rules (structure + Python standards)
context/                # Docs you add for AI context (see context/README.md)
step_01_authentication/ # API keys (first user step)
step_02_engine/         # Embeddings, Qdrant, LLM bootstrap
step_03_knowledge_base/ # Upload docs & structured data
step_04_monitoring/     # RAM metrics
step_05_visualization/  # t-SNE vector map
step_06_query/          # Ask questions (text)
core/
  security/             # PII scan, locate, redact (pre-chunk)
  retrieval/            # Hybrid search + rerank
  pipeline/             # Safety, tool router, web, orchestrator
  sql/                  # Text-to-SQL
  evaluation/           # Faithfulness critic
  scripts/                # init_hospital_database.py
data/hospital_raw/      # Kaggle Excel (gitignored)
app.py                  # Streamlit entry
```

## Setup

```bash
cd medical-assist-ai
pip install -r requirements.txt kaggle
python scripts/init_hospital_database.py   # Kaggle hospital Excel → hospital_data.db
streamlit run app.py
```

Kaggle API: place `kaggle.json` in `~/.kaggle/` (or `%USERPROFILE%\.kaggle\` on Windows).  
Dataset: [hospital-excel-dataset](https://www.kaggle.com/datasets/t0ut0u/hospital-excel-dataset)

Or on Windows: `run.bat`

## Usage

1. Set **Groq API key** in sidebar or `.env` (`GROQ_API_KEY`).
2. **Upload documents** → **Scan for PII** → **Crop & ingest** (optional).
3. Ask via **text** or **microphone** — e.g. *"How many patients have Cancer?"* queries `hospital_data.db`.

Optional: LangSmith key for tracing. Add notes under `context/`.
