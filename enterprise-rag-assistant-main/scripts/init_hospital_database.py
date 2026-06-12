"""
Download (optional) and import Kaggle hospital Excel data into SQLite.

Dataset: https://www.kaggle.com/datasets/t0ut0u/hospital-excel-dataset
Uses sheet `finished_hospital_dataset` (55,500 rows, cleaned columns).

Usage:
  python scripts/init_hospital_database.py
  python scripts/init_hospital_database.py --skip-download
"""

from __future__ import annotations

import argparse
import os
import re
import sqlite3
import subprocess
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "hospital_raw")
EXCEL_PATH = os.path.join(RAW_DIR, "hospital-dataset.xlsx")
DB_PATH = os.path.join(ROOT, "hospital_data.db")
SHEET = "finished_hospital_dataset"
TABLE = "patients"
KAGGLE_SLUG = "t0ut0u/hospital-excel-dataset"


def _snake(name: str) -> str:
    name = re.sub(r"[^\w\s]", "", name.strip())
    return re.sub(r"\s+", "_", name).lower()


def download_dataset() -> None:
    os.makedirs(RAW_DIR, exist_ok=True)
    if os.path.isfile(EXCEL_PATH):
        print(f"Excel already present: {EXCEL_PATH}")
        return
    print(f"Downloading {KAGGLE_SLUG} ...")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "kaggle",
            "datasets",
            "download",
            "-d",
            KAGGLE_SLUG,
            "-p",
            RAW_DIR,
            "--unzip",
        ],
        check=True,
        cwd=ROOT,
    )


def _normalize_dates(df: pd.DataFrame) -> pd.DataFrame:
    for col in ("date_of_admission", "discharge_date"):
        if col not in df.columns:
            continue
        if pd.api.types.is_numeric_dtype(df[col]):
            df[col] = pd.to_datetime(df[col], unit="D", origin="1899-12-30")
        else:
            df[col] = pd.to_datetime(df[col], errors="coerce")
        df[col] = df[col].dt.strftime("%Y-%m-%d")
    return df


def import_to_sqlite(db_path: str = DB_PATH, excel_path: str = EXCEL_PATH) -> None:
    if not os.path.isfile(excel_path):
        raise FileNotFoundError(
            f"Missing {excel_path}. Run without --skip-download or place the Excel file there."
        )

    df = pd.read_excel(excel_path, sheet_name=SHEET)
    df.columns = [_snake(c) for c in df.columns]

    if "patient_name" not in df.columns and "name" in df.columns:
        df = df.rename(columns={"name": "patient_name"})

    df = _normalize_dates(df)

    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    df.to_sql(TABLE, conn, if_exists="replace", index=False)

    cursor = conn.cursor()
    cursor.execute(
        f"CREATE INDEX IF NOT EXISTS idx_patients_medical_condition ON {TABLE}(medical_condition)"
    )
    cursor.execute(
        f"CREATE INDEX IF NOT EXISTS idx_patients_hospital ON {TABLE}(hospital)"
    )
    cursor.execute(
        f"CREATE INDEX IF NOT EXISTS idx_patients_insurance ON {TABLE}(insurance_provider)"
    )
    conn.commit()

    cursor.execute(f"SELECT COUNT(*) FROM {TABLE}")
    count = cursor.fetchone()[0]
    conn.close()

    print(f"Created {db_path} — table `{TABLE}` with {count:,} rows.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build hospital_data.db from Kaggle Excel")
    parser.add_argument(
        "--skip-download",
        action="store_true",
        help="Use existing data/hospital_raw/hospital-dataset.xlsx",
    )
    args = parser.parse_args()

    if not args.skip_download:
        download_dataset()
    import_to_sqlite()


if __name__ == "__main__":
    main()
