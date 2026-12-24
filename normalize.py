import sqlite3
from pathlib import Path

DB_PATH = "dotamarket.db"
MIGRATIONS = [
    "vadimProj/create_table.sql",
    "vadimProj/from_denormalized.sql",
]

def run_migrations():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    for path in MIGRATIONS:
        sql = Path(path).read_text(encoding="utf-8")
        cur.executescript(sql)
        print(f"Применена миграция: {path}")
    conn.commit()
    conn.close()
    print("База данных успешно развернута.")

if __name__ == "__main__":
    run_migrations()
