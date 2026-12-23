# TODO: Change statement to formal_problem_declaration
import sqlite3

from .database import conn

NAME_LEN = 100
DECLARATION_LEN = 2000
TYPES = ["theorem", "axiom"]


class Entry:
    @staticmethod
    def _normalize(name):
        return name.lower().strip()

    @staticmethod
    def _verify(name, declaration, type):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Name must be a valid string")
        if not isinstance(declaration, str) or not declaration.strip():
            raise ValueError("Declaration must be a valid string")
        if type not in TYPES:
            raise ValueError(f"Type must be one of {TYPES}")

        if len(name.strip()) > NAME_LEN:
            raise ValueError(f"name is longer than {NAME_LEN} characters")
        # TODO: Delete plz
        if len(declaration) > DECLARATION_LEN:
            raise ValueError(f"statement is longer than {DECLARATION_LEN} characters")

        return Entry._normalize(name), declaration, type

    def __init__(self, name, declaration, type, id=None):
        self.name, self.declaration, self.type = self._verify(name, declaration, type)

        if id is not None:
            self.id = id
            return

        try:
            c = conn.execute(
                "INSERT INTO entries (name, declaration, type) VALUES (?, ?, ?)",
                (self.name, self.declaration, self.type),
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

        return Entry(r["name"], r["declaration"], r["type"], r["id"])

    # GET_NAME: Finds the matching name
    @staticmethod
    def get_name(name):
        if not isinstance(name, str):
            return None

        r = conn.execute(
            "SELECT id, name, declaration, type FROM entries WHERE name = ?",
            (Entry._normalize(name),),
        ).fetchone()

        if r is None:
            return None

        return Entry(r["name"], r["declaration"], r["type"], r["id"])

    # GET_ALL: Get all entries, or filter by type
    @staticmethod
    def get_all(type=None):
        if type is None:
            rows = conn.execute(
                "SELECT id, name, declaration, type FROM entries ORDER BY id"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, name, declaration, type FROM entries WHERE type = ? ORDER BY id",
                (type,),
            ).fetchall()

        return [Entry(r["name"], r["declaration"], r["type"], r["id"]) for r in rows]

    # UPDATE: Update the entry to the new values
    def update(self):
        self.name, self.declaration, self.type = self._verify(
            self.name, self.declaration, self.type
        )
        try:
            c = conn.execute(
                "UPDATE entries SET name = ?, declaration = ?, type = ? WHERE id = ?",
                (self.name, self.declaration, self.type, self.id),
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
