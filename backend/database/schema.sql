CREATE TABLE IF NOT EXISTS entries (
    id          INTEGER PRIMARY KEY,
    name        TEXT UNIQUE NOT NULL,
    declaration TEXT NOT NULL,
    type        TEXT NOT NULL CHECK (type IN ('axiom', 'theorem'))
);

CREATE TABLE IF NOT EXISTS proofs (
    id         INTEGER PRIMARY KEY,
    entry_id   INTEGER NOT NULL REFERENCES entries(id),
    proof_text TEXT NOT NULL,
    status     TEXT NOT NULL
);