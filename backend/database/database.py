# IMPORtS
import sqlite3
from pathlib import Path

# CONSTANTS
HERE = Path(__file__).parent # Get current directory

conn = sqlite3.connect(HERE / "database.db")
conn.row_factory = sqlite3.Row
conn.execute("PRAGMA foreign_keys = ON")
conn.executescript((HERE.parent / "schema.sql").read_text())