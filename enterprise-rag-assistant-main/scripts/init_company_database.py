"""Create sample company_data.db with employees and sales tables."""

import os
import sqlite3


def init_db(db_path: str = "company_data.db") -> None:
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE employees (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            department TEXT,
            salary REAL
        )
    """)
    cursor.execute("""
        CREATE TABLE sales (
            id INTEGER PRIMARY KEY,
            employee_id INTEGER,
            amount REAL,
            date TEXT,
            FOREIGN KEY (employee_id) REFERENCES employees(id)
        )
    """)

    cursor.executemany(
        "INSERT INTO employees VALUES (?,?,?,?)",
        [
            (1, "Alice Smith", "Engineering", 120000),
            (2, "Bob Johnson", "Sales", 85000),
            (3, "Charlie Brown", "Sales", 90000),
            (4, "Diana Prince", "Management", 150000),
        ],
    )
    cursor.executemany(
        "INSERT INTO sales VALUES (?,?,?,?)",
        [
            (1, 2, 5000, "2023-01-15"),
            (2, 2, 7500, "2023-02-20"),
            (3, 3, 6200, "2023-01-18"),
            (4, 3, 8900, "2023-03-05"),
        ],
    )

    conn.commit()
    conn.close()
    print(f"Created {db_path} with sample data.")


if __name__ == "__main__":
    init_db()
