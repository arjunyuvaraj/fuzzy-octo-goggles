# Run from the folder that holds axiom_check.py:  python3 test_axiom_check.py
import sys
import axiom as ac

# ---------- Part 1: does a list of axioms contradict itself? ----------
# Each case: (label, ordered [(name, lean_type)], name expected to be blamed or None)
NUMS = [("N", "Type"), ("one", "N"), ("two", "N"), ("three", "N"), ("add", "N → N → N"),
        ("distinct", "one ≠ two ∧ two ≠ three ∧ one ≠ three")]
ONE_TWO = ("one_plus_one_two", "add one one = two")
ONE_THREE = ("one_plus_one_three", "add one one = three")
XOR = [("B", "Type"), ("z", "B"), ("xadd", "B → B → B"), ("x_zero", "∀ a, xadd a z = a"),
       ("x_self", "∀ a, xadd a a = z"), ("x_comm", "∀ a b, xadd a b = xadd b a"),
       ("x_assoc", "∀ a b c, xadd (xadd a b) c = xadd a (xadd b c)")]

CONTRADICTIONS = [
    ("your example (axiom 4 is the problem)", NUMS + [ONE_TWO, ONE_THREE], "one_plus_one_three"),
    ("order matters: same axioms, swapped", NUMS + [ONE_THREE, ONE_TWO], "one_plus_one_two"),
    ("1+1=2 alone is fine", NUMS + [ONE_TWO], None),
    ("no axioms at all", [], None),
    ("only types and constants", NUMS[:5], None),
    ("an axiom that says False", [("bad", "False")], "bad"),
    ("XOR axioms agree with each other", XOR, None),
    ("XOR plus 'something is not z' is fine", XOR + [("nz", "∃ x, x ≠ z")], None),
    ("XOR, a non-z element, then 'a+b=a' breaks it",
     XOR[:5] + [("nz", "∃ x, x ≠ z"), ("bad", "∀ a b, xadd a b = a")], "bad"),
    ("successor is never zero (fine)",
     [("N", "Type"), ("o", "N"), ("s", "N → N"), ("s_ne_o", "∀ n, s n ≠ o")], None),
    ("successor is sometimes zero (breaks)",
     [("N", "Type"), ("o", "N"), ("s", "N → N"), ("s_ne_o", "∀ n, s n ≠ o"),
      ("wrap", "∃ n, s n = o")], "wrap"),
    ("a thing exists and nothing exists",
     [("B", "Type"), ("b", "B"), ("no_b", "B → False")], "no_b"),
]

# Real contradictions the built-in search is too weak to find. Not failures:
# these are the cases the ML model should eventually catch. If one starts
# passing, the search got better, so move it up into CONTRADICTIONS.
KNOWN_MISSES = [
    ("everything equal, but two different things",
     [("B", "Type"), ("one_thing", "∀ a b : B, a = b"), ("x", "B"), ("y", "B"),
      ("diff", "x ≠ y")], "diff"),
]

# ---------- Part 2: is a proof acceptable? ----------
BASE = "axiom N : Type\naxiom o : N\naxiom s : N → N\naxiom s_o : s o = o\n"
ALLOWED = {"N", "o", "s", "s_o"}
PROOFS = [
    ("term proof", BASE + "theorem t : s o = s o := rfl", ac.SUCCESS),
    ("tactic proof using an axiom", BASE + "theorem t : s (s o) = o := by rw [s_o, s_o]", ac.SUCCESS),
    ("proof built on an earlier theorem",
     BASE + "theorem a : s (s o) = o := by rw [s_o, s_o]\ntheorem t : s (s (s o)) = o := by rw [s_o, a]",
     ac.SUCCESS),
    ("wrong proof", BASE + "theorem t : s o = o := rfl", ac.ERROR),
    ("theorem name not in the file", BASE + "theorem u : s o = o := s_o", ac.ERROR),
    ("sorry", BASE + "theorem t : s o = o := by sorry", ac.REJECT),
    ("extra axiom that proves False", BASE + "axiom cheat : False\ntheorem t : o = s o := cheat.elim", ac.REJECT),
    ("quietly uses Lean's Nat",
     BASE + "theorem t (h : ∀ n : Nat, n + 0 = n) : o = o := by\n  have := h 5\n  rfl", ac.REJECT),
    ("quietly uses decide on numbers",
     BASE + "theorem t : o = o := by\n  have : (2 : Nat) + 2 = 4 := by decide\n  rfl", ac.REJECT),
    ("lists", BASE + "theorem t : o = o := by\n  have : [1, 2].length = 2 := rfl\n  rfl", ac.REJECT),
    ("fakes the report", BASE + 'axiom cheat : False\ntheorem t : o = s o := cheat.elim\n#eval IO.println "0 BAD "', ac.REJECT),
    ("#exit to skip the check", BASE + "theorem t : o = s o := by sorry\n#exit", ac.REJECT),
]


def run():
    failed = 0
    print("Contradiction finder")
    for label, axioms, expected in CONTRADICTIONS:
        got, _ = ac.find_contradiction(axioms)
        ok = got == expected
        failed += not ok
        print(f"  {'PASS' if ok else 'FAIL'}  {label}" + ("" if ok else f"  (expected {expected}, got {got})"))

    print("Known misses (search too weak, not counted)")
    for label, axioms, expected in KNOWN_MISSES:
        got, _ = ac.find_contradiction(axioms)
        print(f"  {'NOW CAUGHT' if got == expected else 'MISSED    '}  {label}")

    print("Proof checker")
    for label, source, expected in PROOFS:
        got, detail = ac.check_source(source, "t", ALLOWED)
        ok = got == expected
        failed += not ok
        print(f"  {'PASS' if ok else 'FAIL'}  {label}" + ("" if ok else f"  (expected {expected}, got {got}: {detail[:100]})"))

    old, ac.LIMIT = ac.LIMIT, 0.05  # far too short, so Lean must time out
    got, _ = ac.check_source(BASE + "theorem t : s o = s o := rfl", "t", ALLOWED)
    ac.LIMIT = old
    ok = got == ac.TIMED_OUT
    failed += not ok
    print(f"  {'PASS' if ok else 'FAIL'}  time limit  " + ("" if ok else f"(expected TIM, got {got})"))

    total = len(CONTRADICTIONS) + len(PROOFS) + 1
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.path.insert(0, ".")
    sys.exit(run())