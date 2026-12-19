# IMPORTS
import subprocess
import tempfile
from pathlib import Path

# CONSTANTS
SUCCESS, ERROR, TIMED_OUT, REJECT, SYSTEM = "SUC", "ERR", "TIM", "REJ", "SYS"
LIMIT = 60

# FUNCTIONS


# VERIFY: Given a path, run the file and output its status
def verify(path):
    # TRY: Attempt to run the proof
    try:
        result = subprocess.run(
            ["lean", path], check=False, capture_output=True, text=True, timeout=LIMIT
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
        file = Path(folder) / "verification.lean"
        file.write_text(src, encoding="utf-8")
        return verify(str(file))
