# IMPORTS
import subprocess
import sys

SUCCESS, ERROR, TIMED_OUT, REJECT = "SUC", "ERR", "TIM", "REJ"
CODES = {
    TIMED_OUT: 66,
    SUCCESS: 67,
    ERROR: 68,
    REJECT: 69,
}

LIMIT = 4 # in seconds

status = ""
output = ""
try:
    result = subprocess.run(
        ["lean", "proof.lean"],
        capture_output=True,
        text=True,
        timeout=LIMIT
    )

    output = result.stdout + result.stderr

    if result.returncode != 0:
        status = ERROR
    elif "declaration uses" in output and "sorry" in output:
        status = REJECT
    else:
        status = SUCCESS

except subprocess.TimeoutExpired:
    print("Computer took too long")
    status = TIMED_OUT

except FileNotFoundError as err:
    print("`lean` was not found")
    print(err)
    status = ERROR


print("Status:", status)
print("-----------------")
print("Output:", output)
sys.exit(CODES[status])