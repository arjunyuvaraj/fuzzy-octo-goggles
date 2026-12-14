from database.database import conn

NAME_LEN = 100
STATEMENT_LEN = 100

class Entry:
    
    def __init__(self, name, statement, type, id=None):
        if (name is None or name is "" or not isinstance(name, str) or len(name) > NAME_LEN or
            statement is None or statement is "" or not isinstance(statement, str) or len(statement) > STATEMENT_LEN or
            type not in ("axiom", "theorem")):
            raise ValueError("Please ensure all fields are filled with the appropriate values")

        self.name = str(name)
        self.statement = str(statement)
        self.type = type

        c = conn.execute(
            "INSERT INTO entries (name, statement, type) VALUES (?, ?, ?)",
            (self.name, self.statement, self.type),
        )
        conn.commit()
        
        self.id = c.lastrowid # Update the ID
    
    # TOSTRING
    def __str__(self):
        return f"{self.name} ({self.type})"
    
    # GET: Given the ID, fetch the respective row
    @staticmethod
    def get(id):
        if id is None:
            return None

        r = conn.execute("SELECT * FROM entries WHERE id = ?", (id,)).fetchone()
        
        if r is None:
            return None
        

        return Entry(r["name"], r["statement"], r["type"], r["id"])

    @staticmethod
    def get_name(name):
        r = conn.execute("SELECT id, name, statement, type FROM entries WHERE name = ?", (name,)).fetchone()

        if r is None:
            return None
    
        return Entry(r["name"], r["statement"], r["type"], r["id"])
    
    def get_all(type):
        r = conn.execute("SELECT id, name, statement, type FROM entries ORDER BY id WHERE type = ?", (type,)).fetchall()

        print(r)
    
    # SAVE: Add the current entry into the database
    def save():
        c = conn.execute(
            "UPDATE entries SET name = ?, statement = ?, type = ? WHERE id = ?",
            (self.name, self.statement, self.type)
        )
    
    # GET: Return the current entry
    # def get():
    #     return Entry(self.name, self.statement, self.type)