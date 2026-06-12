# Data sources

## SQLite — hospital patients (default)

| Item | Value |
|------|--------|
| File | `hospital_data.db` |
| Source | [Kaggle hospital-excel-dataset](https://www.kaggle.com/datasets/t0ut0u/hospital-excel-dataset) |
| Table | `patients` (~55,500 rows) |
| Build | `python scripts/init_hospital_database.py` |

Columns: `patient_name`, `age`, `gender`, `blood_type`, `medical_condition`, `date_of_admission`, `doctor`, `hospital`, `insurance_provider`, `billing_amount`, `room_number`, `admission_type`, `discharge_date`, `medication`, `test_results`, `length_of_stay`, `total_cost_per_day`.

## SQLite — sample company (optional)

| File | `company_data.db` |
| Tables | `employees`, `sales` |
| Build | `python scripts/init_company_database.py` |

## SQLite — user upload

| File | `custom_data.db` |
| Source | CSV/Excel via sidebar “Process Structured Data” |

## Vector DB (Qdrant)

| Collection | Purpose |
|------------|---------|
| `my_documents` | Uploaded PDF/DOCX/TXT/PPTX chunks |
| `past_queries` | Successful past questions for fallback |

## API keys (not in source code)

| Variable | Where |
|----------|--------|
| `GROQ_API_KEY` | Sidebar or `.env` (see `.env.example`) |
| `LANGSMITH_API_KEY` | Optional sidebar or `.env` |

`.env` is gitignored — never commit real keys.

## Query routing

The tool router reads live schema from the active DB (`core/sql/schema_reader.py`) and chooses SQL when the question needs counts, filters, or aggregates on patient data.
