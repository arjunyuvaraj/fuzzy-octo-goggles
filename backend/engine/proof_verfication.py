# IMPORTS
import subprocess
import sys

# CONSTANTS
SUCCESS, ERROR, TIMED_OUT, REJECT, SYSTEM = "SUC", "ERR", "TIM", "REJ", "SYS"
CODES = {
    TIMED_OUT: 66,
    SUCCESS: 67,
    ERROR: 68,
    REJECT: 69,
    SYSTEM: 70
}
LIMIT = 4 # in seconds

# VARIABLES
status = ""
output = ""

# TRY: Attempt to run the proof
try:
    result = subprocess.run(
        ["lean", "proof.lean"],
        capture_output=True,
        text=True,
        timeout=LIMIT
    )

    # UPDATE: Output
    output = result.stdout + result.stderr
    
    # UPDATE: Status Code
    if result.returncode != 0:
        status = ERROR
    elif "declaration uses" in output and "sorry" in output:
        status = REJECT
    else:
        status = SUCCESS
        
# EXCEPTIONS: In the event something bad happens
except subprocess.TimeoutExpired:
    print("Computer took too long")
    status = TIMED_OUT

except FileNotFoundError as err:
    print("System Error Occured")
    print(err)
    status = SYSTEM

print("Status:", status)
print("-----------------")
print("Output:", output)
sys.exit(CODES[status])