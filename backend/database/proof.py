from database.database import conn

# TODO: import Entry INSIDE the methods that need it (entry, __init__ check),
#       not up here, or Entry <-> Proof will import each other in a circle.
 
# TODO: constants
# STATUSES = ("SUC", "ERR", "TIM", "REJ")
# MAX_PROOF_LENGTH = 20_000


class Proof:
    """One attempt to prove one theorem. Table: proofs(id, entry_id, proof_text, status)."""

    def __init__(self, entry_id, proof_text, status, id=None):
        # TODO: validate BEFORE touching the database (nothing is written if this fails)
        #   - entry_id is an int
        #   - the entry exists, and its type is "theorem" (axioms get no proofs)
        #   - proof_text is a non-empty str, under MAX_PROOF_LENGTH (reject, don't cast)
        #   - status is one of STATUSES
        #   - raise ValueError with a clear message for each failure

        # TODO: store self.entry_id, self.proof_text, self.status

        # TODO: if id is None -> INSERT INTO proofs (entry_id, proof_text, status) VALUES (?, ?, ?)
        #                        commit, then self.id = cursor.lastrowid
        #       else           -> the row already exists, so just self.id = id (no insert)

        # TODO: catch sqlite3.IntegrityError around the insert (e.g. foreign key failure)
        #       and re-raise as a ValueError with a friendly message
        pass

    @staticmethod
    def get(id):
        # TODO: SELECT id, entry_id, proof_text, status FROM proofs WHERE id = ?
        #       (remember the tuple: (id,))
        # TODO: fetchone(); return None if no row
        # TODO: return Proof(r["entry_id"], r["proof_text"], r["status"], r["id"])
        pass

    def entry(self):
        # TODO: import Entry here (inside the method)
        # TODO: return Entry.get(self.entry_id)
        pass

    def set_status(self, status):
        # TODO: validate status is in STATUSES, else raise ValueError (leave the old status alone)
        # TODO: UPDATE proofs SET status = ? WHERE id = ?
        # TODO: commit, then update self.status
        pass

    def save(self):
        # TODO: update-only, since creating the object already inserted the row
        #       UPDATE proofs SET proof_text = ?, status = ? WHERE id = ?
        # TODO: re-run the same validation first
        # TODO: decide: should proof_text be editable at all? Plan said a revision = a NEW row,
        #       so the old attempt is never overwritten. If so, drop this method.
        pass

    def __repr__(self):
        # TODO: something like Proof(id=1, entry_id=2, status='SUC')
        #       (don't print the whole proof_text, it can be long)
        pass

    # TODO (later): the human-proof rule, "human-written proofs are always marked SUC".
    #               Probably belongs where proofs get created (the engine), not in this class.
    # TODO (later): Entry.proofs() and Entry.is_proven() live in entry.py, not here.