# IMPORTS
from pathlib import Path
import subprocess, tempfile
import sys

# CONSTANTS
SUCCESS, ERROR, TIMED_OUT, REJECT, SYSTEM = "SUC", "ERR", "TIM", "REJ", "SYS"
LIMIT = 60

# FUNCTIONS

# VERIFY: Given a path, run the file and output its status
def verify(path):
    # TRY: Attempt to run the proof
    try:
        result = subprocess.run(
            ["lean", path],
            capture_output=True,
            text=True,
            timeout=LIMIT
        )

        output = result.stdout + result.stderr
        
        if result.returncode != 0:
            return ERROR
        elif "declaration uses" in output and "sorry" in output:
            return REJECT
        
        return SUCCESS
            
    # EXCEPTIONS: In the event something bad happens
    except subprocess.TimeoutExpired:
        return TIMED_OUT

    except FileNotFoundError as err:
        print("System Error Occured")
        print(err)
        return SYSTEM


# RUN_LEAN: Given string 'src', validate if it runs
def run_lean(src):
    # WITH: Make a temp folder for the LEAN to run
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / f"verification.lean"
        file.write_text(src, encoding="utf-8")
        return verify(str(file))


# AXIOM_TEXT: Given entries of type: [("A", "A"), ..., ("Z", "Z")] return the axioms
def axioms_text(entries):
    return "\n".join(f"axiom {name} : {kind}" for name, kind in entries)

# AXIOM_VERIFICATION: Verify that all of the axioms work
def axiom_verification(entries):
    haves = "\n  ".join(f"have := {name}" for name, _ in entries)
    theorem = f"theorem inconsistent : False := by\n  {haves}\n  first | grind | simp_all | solve_by_elim"
    return axioms_text(entries) + "\n" + theorem

print("TESTINGGGG")
print("verify axioms: ")
ENTRIES = [("N", "Type"), ("one", "N"), ("two", "N"), ("add", "N → N → N")]
print(run_lean(axioms_text(ENTRIES)))
print(run_lean(axiom_verification(ENTRIES)))