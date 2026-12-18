# IMPORTS
import subprocess
import sys

# CONSTANTS
SUCCESS, ERROR, TIMED_OUT, REJECT, SYSTEM = "SUC", "ERR", "TIM", "REJ", "SYS"
LIMIT = 4


def verify_proof(path):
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

def verify_axioms(axioms):
    