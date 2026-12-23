# IMPORTS
import re

from .lean_runner import run_lean

# CONSTANTS
THEOREM_NAME = "inconsistent"
VALID_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


# CHECK_NAME: Names go straight into Lean, so reject anything that could break the file
def check_name(name):
    if not VALID_NAME.fullmatch(name) or name == THEOREM_NAME:
        raise ValueError(f"Invalid axiom name: {name!r}")


# AXIOM_TEXT: Given entries of type: [("A", "A"), ..., ("Z", "Z")] return the axioms
def axioms_text(entries):
    for entry in entries:
        if not isinstance(entry, tuple) or len(entry) != 2:
            raise TypeError("Invalid type")
        if not all(isinstance(part, str) for part in entry):
            raise TypeError("Name and statement must both be strings")
        check_name(entry[0])
    return "\n".join(f"axiom {name} : {kind}" for name, kind in entries)


# AXIOM_SYNTHESIZER: Combine all of the axioms
def axiom_synthesizer(entries):
    axioms = axioms_text(entries)
    haves = "\n  ".join(f"have := {name}" for name, _ in entries)
    theorem = f"theorem {THEOREM_NAME} : False := by\n  {haves}\n  first | grind | simp_all | solve_by_elim"
    return axioms + "\n\n" + theorem


# AXIOM_VERIFIER: Find the first axiom that causes a contradiction
def axiom_verifier(entries):
    for i in range(1, len(entries) + 1):
        o = run_lean(axiom_synthesizer(entries[:i]))
        if o == "SUC":
            return i - 1
        if o == "SYS":
            return "SYS"

    return None
