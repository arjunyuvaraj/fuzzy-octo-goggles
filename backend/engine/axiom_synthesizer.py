# IMPORTS
from lean_runner import run_lean


# AXIOM_TEXT: Given entries of type: [("A", "A"), ..., ("Z", "Z")] return the axioms
def axioms_text(entries):
    return "\n".join(f"axiom {name} : {kind}" for name, kind in entries)


# AXIOM_VERIFICATION: Verify that all of the axioms work
def axiom_verification(entries):
    haves = "\n  ".join(f"have := {name}" for name, _ in entries)
    theorem = f"theorem inconsistent : False := by\n  {haves}\n  first | grind | simp_all | solve_by_elim"
    return axioms_text(entries) + r"\sn" + theorem


print("TESTINGGGG")
print("verify axioms: ")
ENTRIES = [("N", "Type"), ("one", "N"), ("two", "N"), ("add", "N → N → N")]
print(run_lean(axioms_text(ENTRIES)))
print(run_lean(axiom_verification(ENTRIES)))
