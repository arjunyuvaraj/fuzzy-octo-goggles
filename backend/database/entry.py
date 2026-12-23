# TODO: Change statement to formal_problem_declaration
import sqlite3

from .database import conn

NAME_LEN = 100
STATEMENT_LEN = 2000
TYPES = ["theorem", "axiom"]


class Entry:
    @staticmethod
    def _normalize(name):
        return name.lower().strip()

    @staticmethod
    def _verify(name, statement, type):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Name must be a valid string")
        if not isinstance(statement, str) or not statement.strip():
            raise ValueError("Statement must be a valid string")
        if type not in TYPES:
            raise ValueError(f"Type must be one of {TYPES}")

        if len(name.strip()) > NAME_LEN:
            raise ValueError(f"name is longer than {NAME_LEN} characters")
        # TODO: Delete plz
        if len(statement) > STATEMENT_LEN:
            raise ValueError(f"statement is longer than {STATEMENT_LEN} characters")

        return Entry._normalize(name), statement, type

    def __init__(self, name, statement, type, id=None):
        self.name, self.statement, self.type = self._verify(name, statement, type)

        if id is not None:
            self.id = id
            return

        try:
            c = conn.execute(
                "INSERT INTO entries (name, statement, type) VALUES (?, ?, ?)",
                (self.name, self.statement, self.type),
            )
        except sqlite3.IntegrityError:
            raise ValueError(f"An entry named '{self.name}' already exists")

        self.id = c.lastrowid  # Update the ID

        conn.commit()

    # TOSTRING
    def __str__(self):
        return f"{self.name} ({self.type})"

    # REPRESENTATION
    def __repr__(self):
        return f"Entry({self.name!r}, {self.type})"

    # GET: Given the ID, fetch the respective row
    @staticmethod
    def get(id):
        if id is None:
            return None

        r = conn.execute("SELECT * FROM entries WHERE id = ?", (id,)).fetchone()

        if r is None:
            return None

        return Entry(r["name"], r["statement"], r["type"], r["id"])

    # GET_NAME: Finds the matching name
    @staticmethod
    def get_name(name):
        if not isinstance(name, str):
            return None

        r = conn.execute(
            "SELECT id, name, statement, type FROM entries WHERE name = ?",
            (Entry._normalize(name),),
        ).fetchone()

        if r is None:
            return None

        return Entry(r["name"], r["statement"], r["type"], r["id"])

    # GET_ALL: Get all entries, or filter by type
    @staticmethod
    def get_all(type=None):
        if type is None:
            rows = conn.execute(
                "SELECT id, name, statement, type FROM entries ORDER BY id"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, name, statement, type FROM entries WHERE type = ? ORDER BY id",
                (type,),
            ).fetchall()

        return [Entry(r["name"], r["statement"], r["type"], r["id"]) for r in rows]

    # UPDATE: Update the entry to the new values
    def update(self):
        self.name, self.statement, self.type = self._verify(
            self.name, self.statement, self.type
        )
        try:
            c = conn.execute(
                "UPDATE entries SET name = ?, statement = ?, type = ? WHERE id = ?",
                (self.name, self.statement, self.type, self.id),
            )
        except sqlite3.IntegrityError:
            raise ValueError(f"An entry named '{self.name}' already exists")

        if c.rowcount == 0:
            raise ValueError("No entry with that id exists")

        conn.commit()

    def is_axiom(self):
        return self.type == "axiom"

    def is_theorem(self):
        return self.type == "theorem"
