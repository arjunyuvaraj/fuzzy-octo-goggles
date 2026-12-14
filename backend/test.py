"""Tests for Entry and Proof.  Run from the backend/ folder:  python3 test.py

Assumptions (change the tests if your signatures differ):
  Entry(name, statement, type, id=None)
  Proof(entry_id, proof_text, status, id=None)
  Creating an Entry or Proof inserts its row immediately; save() only updates.
  Passing an id means the row already exists, so nothing is inserted.
  Bad input raises ValueError; a missing row comes back as None.

Safe for your real data: every row created here has a name starting with
"__test_", and only those rows are deleted afterwards.
"""
import sqlite3
import sys
import traceback

from database.database import conn
from database.entry import Entry
# from database.proof import Proof

PREFIX = "__test_"
_counter = 0


# ---------- helpers ----------

def name():
    global _counter
    _counter += 1
    return f"{PREFIX}{_counter}"


def cleanup():
    conn.execute(
        "DELETE FROM proofs WHERE entry_id IN (SELECT id FROM entries WHERE name GLOB ?)",
        (PREFIX + "*",),
    )
    conn.execute("DELETE FROM entries WHERE name GLOB ?", (PREFIX + "*",))
    conn.commit()


def make(type="theorem"):
    return Entry(name(), "p -> p", type)


def make_proof(entry, status="SUC", text="by simp"):
    return Proof(entry.id, text, status)


def expect_error(excs, fn):
    try:
        fn()
    except excs:
        return
    except Exception as err:
        raise AssertionError(f"wrong error: {type(err).__name__}: {err}")
    raise AssertionError("no error was raised")


def count(table):
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


# ---------- Entry: creating and validating ----------

def test_creating_entry_inserts_row():
    before = count("entries")
    e = Entry(name(), "p", "theorem")
    assert isinstance(e.id, int)
    assert count("entries") == before + 1


def test_new_entries_get_increasing_ids():
    a, b = make(), make()
    assert b.id > a.id


def test_entry_rejects_bad_type():
    expect_error(ValueError, lambda: Entry(name(), "p", "banana"))


def test_entry_rejects_empty_name():
    expect_error(ValueError, lambda: Entry("", "p", "theorem"))


def test_entry_rejects_empty_statement():
    expect_error(ValueError, lambda: Entry(name(), "", "theorem"))


def test_entry_rejects_non_string_name():
    expect_error(ValueError, lambda: Entry(None, "p", "theorem"))
    expect_error(ValueError, lambda: Entry(123, "p", "theorem"))


def test_entry_rejects_non_string_statement():
    expect_error(ValueError, lambda: Entry(name(), None, "theorem"))


def test_entry_rejects_huge_name():
    expect_error(ValueError, lambda: Entry("a" * 100_000, "p", "theorem"))


def test_entry_rejects_huge_statement():
    expect_error(ValueError, lambda: Entry(name(), "p" * 1_000_000, "theorem"))


def test_failed_validation_adds_no_row():
    before = count("entries")
    expect_error(ValueError, lambda: Entry(name(), "p", "banana"))
    expect_error(ValueError, lambda: Entry("", "p", "theorem"))
    expect_error(ValueError, lambda: Entry(name(), None, "theorem"))
    assert count("entries") == before


# ---------- Entry: get and save ----------

def test_get_roundtrip_returns_new_object():
    e = make("axiom")
    got = Entry.get(e.id)
    assert got is not e
    assert (got.id, got.name, got.statement, got.type) == (e.id, e.name, e.statement, e.type)


def test_get_does_not_add_rows():
    e = make()
    before = count("entries")
    Entry.get(e.id)
    Entry.get(e.id)
    assert count("entries") == before


def test_get_missing_returns_none():
    assert Entry.get(999_999_999) is None


def test_duplicate_name_rejected_and_adds_no_row():
    e = make()
    before = count("entries")
    expect_error(
        (sqlite3.IntegrityError, ValueError),
        lambda: Entry(e.name, "different statement", "theorem"),
    )
    assert count("entries") == before


def test_save_updates_instead_of_duplicating():
    e = make()
    old_id, before = e.id, count("entries")
    e.statement = "changed"
    e.save()
    assert e.id == old_id
    assert count("entries") == before
    assert Entry.get(old_id).statement == "changed"


def test_sql_injection_is_stored_as_plain_text():
    nasty_name = name() + "'); DROP TABLE entries; --"
    e = Entry(nasty_name, "x'; DELETE FROM entries; --", "theorem")
    got = Entry.get(e.id)
    assert got.name == nasty_name
    assert got.statement == "x'; DELETE FROM entries; --"
    assert count("entries") >= 1


# ---------- Entry: lookups and helpers ----------

def test_find_by_name():
    e = make()
    assert Entry.find_by_name(e.name).id == e.id
    assert Entry.find_by_name(name()) is None


def test_all_and_type_filter():
    ax, th = make("axiom"), make("theorem")
    every = {e.id for e in Entry.all()}
    assert {ax.id, th.id} <= every
    axioms = Entry.all("axiom")
    ids = {e.id for e in axioms}
    assert ax.id in ids and th.id not in ids
    assert all(e.type == "axiom" for e in axioms)


def test_is_axiom_and_is_theorem():
    ax, th = make("axiom"), make("theorem")
    assert ax.is_axiom() and not ax.is_theorem()
    assert th.is_theorem() and not th.is_axiom()


def test_repr_mentions_the_name():
    e = make()
    assert e.name in repr(e)


# ---------- Proof: creating and validating ----------

def test_creating_proof_inserts_row():
    th = make()
    before = count("proofs")
    p = Proof(th.id, "by simp", "SUC")
    assert isinstance(p.id, int)
    assert count("proofs") == before + 1


def test_proof_rejects_bad_status():
    th = make()
    expect_error(ValueError, lambda: Proof(th.id, "by simp", "MAYBE"))


def test_proof_rejects_empty_text():
    th = make()
    expect_error(ValueError, lambda: Proof(th.id, "", "SUC"))


def test_proof_rejects_non_string_text():
    th = make()
    expect_error(ValueError, lambda: Proof(th.id, None, "SUC"))


def test_proof_rejects_huge_text():
    th = make()
    expect_error(ValueError, lambda: Proof(th.id, "x" * 10_000_000, "SUC"))


def test_proof_for_missing_entry_rejected_and_adds_no_row():
    before = count("proofs")
    expect_error(
        (sqlite3.IntegrityError, ValueError),
        lambda: Proof(999_999_999, "by simp", "SUC"),
    )
    assert count("proofs") == before


def test_proof_for_axiom_rejected_and_adds_no_row():
    ax = make("axiom")
    before = count("proofs")
    expect_error(ValueError, lambda: Proof(ax.id, "by simp", "SUC"))
    assert count("proofs") == before


# ---------- Proof: get ----------

def test_proof_get_roundtrip():
    th = make()
    p = make_proof(th, "ERR", "oops")
    got = Proof.get(p.id)
    assert got is not p
    assert (got.id, got.entry_id, got.proof_text, got.status) == (p.id, th.id, "oops", "ERR")


def test_proof_get_does_not_add_rows():
    p = make_proof(make())
    before = count("proofs")
    Proof.get(p.id)
    assert count("proofs") == before


def test_proof_get_missing_returns_none():
    assert Proof.get(999_999_999) is None


def test_proof_text_injection_is_stored_as_plain_text():
    th = make()
    nasty = "'); DROP TABLE proofs; --"
    p = make_proof(th, "SUC", nasty)
    assert Proof.get(p.id).proof_text == nasty
    assert count("proofs") >= 1


# ---------- Proof: status ----------

def test_set_status_persists():
    th = make()
    p = make_proof(th, "ERR")
    p.set_status("SUC")
    assert p.status == "SUC"
    assert Proof.get(p.id).status == "SUC"


def test_set_status_rejects_bad_value_and_keeps_old():
    th = make()
    p = make_proof(th, "ERR")
    expect_error(ValueError, lambda: p.set_status("MAYBE"))
    assert Proof.get(p.id).status == "ERR"


# ---------- Entry <-> Proof ----------

def test_entry_proofs_lists_only_its_own():
    a, b = make(), make()
    p1, p2 = make_proof(a), make_proof(a, "ERR")
    make_proof(b)
    ids = {p.id for p in a.proofs()}
    assert ids == {p1.id, p2.id}


def test_entry_with_no_proofs_gives_empty_list():
    th = make()
    assert th.proofs() == []


def test_is_proven_needs_a_successful_proof():
    th = make()
    assert th.is_proven() is False
    for status in ("ERR", "REJ", "TIM"):
        make_proof(th, status)
    assert th.is_proven() is False
    make_proof(th, "SUC")
    assert th.is_proven() is True


def test_axiom_is_never_proven():
    ax = make("axiom")
    assert ax.is_proven() is False


def test_proof_entry_returns_its_theorem():
    th = make()
    p = make_proof(th)
    owner = p.entry()
    assert owner is not None and owner.id == th.id and owner.name == th.name


# ---------- runner ----------

def main():
    cleanup()
    tests = [(n, f) for n, f in globals().items() if n.startswith("test_") and callable(f)]
    failed = 0
    for n, f in tests:
        try:
            f()
            print(f"PASS  {n}")
        except Exception as err:
            failed += 1
            line = traceback.extract_tb(err.__traceback__)[-1].lineno
            print(f"FAIL  {n}  (line {line})  {type(err).__name__}: {err}")
        finally:
            try:
                cleanup()
            except Exception:
                conn.rollback()
                cleanup()
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()