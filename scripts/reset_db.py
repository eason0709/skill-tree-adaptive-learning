from pathlib import Path

DB_PATH = Path("learning_app.db")

if DB_PATH.exists():
    DB_PATH.unlink()
    print(f"Removed {DB_PATH}")
else:
    print(f"No database found at {DB_PATH}")
