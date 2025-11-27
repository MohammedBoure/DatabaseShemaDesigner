import sqlite3
from pathlib import Path

def inspect_database(db_path: str | Path) -> None:
    """
    Quick forensic / debugging utility to display structure and sample data
    of every user table in a SQLite database.
    """
    db_path = Path(db_path)
    if not db_path.exists():
        print(f"Database file not found: {db_path}")
        return

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # Enables column name access
    cur = conn.cursor()

    print(f"\nConnected to: {db_path.resolve()}\n")
    print("=" * 60)

    # List user tables
    cur.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")
    tables = [row[0] for row in cur.fetchall()]

    if not tables:
        print("No user tables found.")
        conn.close()
        return

    for table in tables:
        print(f"\nTable → {table}")

        # Schema
        cur.execute(f"PRAGMA table_info({table})")
        print("   Columns:")
        for col in cur.fetchall():
            pk = " (PK)" if col[5] else ""
            default = f" | DEFAULT {col[4]!r}" if col[4] is not None else ""
            print(f"   • {col[1]} → {col[2]}{pk}{default}")

        # Row count
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        print(f"   Rows: {cur.fetchone()[0]}")

        # Sample data (max 10 rows)
        cur.execute(f"SELECT * FROM {table} LIMIT 10")
        rows = cur.fetchall()
        if rows:
            print("   Sample rows:")
            for row in rows:
                print(f"      {dict(row)}")  # Human-readable dict output
        else:
            print("   (empty)")

        print("   " + "─" * 50)

    conn.close()
    print("\nInspection complete.\n")


# Run only when executed directly
if __name__ == "__main__":
    inspect_database("database.db")