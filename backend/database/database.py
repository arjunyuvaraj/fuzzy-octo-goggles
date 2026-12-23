import sqlite3
from pathlib import Path

# DATABASE: Create
conn = sqlite3.connect(Path(__file__).parent / "database.db")

# DATABASE: State that we can use the row names
conn.row_factory = sqlite3.Row
conn.execute("PRAGMA foreign_keys = ON")

# DATABASE: Create the ENTIRES table
conn.execute("""
    CREATE TABLE IF NOT EXISTS entries (
        id        INTEGER PRIMARY KEY,
        name      TEXT UNIQUE NOT NULL,
        statement TEXT NOT NULL,
        type      TEXT NOT NULL CHECK (type IN ('axiom', 'theorem'))
    )
""")
conn.commit()

# DATABASE: Create the PROOFS table
conn.execute("""
    CREATE TABLE IF NOT EXISTS proofs (
        id         INTEGER PRIMARY KEY,
        entry_id   INTEGER NOT NULL REFERENCES entries(id),
        proof_text TEXT NOT NULL,
        status     TEXT NOT NULL
    )
""")
conn.commit()
