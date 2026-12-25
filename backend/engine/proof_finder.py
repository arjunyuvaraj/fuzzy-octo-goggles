# IMPORTS
import math
import time

from dotenv import load_dotenv
from groq import Groq, RateLimitError

from .axiom_synthesizer import *
from .database.entry import Entry
from .lean_runner import *

# SETUP
load_dotenv()

# CONSTANTS
MODEL = "openai/gpt-oss-20b"
RULES = """You write Lean 4 proofs. No Mathlib.
Reply with ONLY the proof body, starting with `by`.
Never repeat the theorem line. No markdown or explanations.
No sorry, admit or new axioms.

Example reply:
by
  exact h"""
EFFORTS = ["low", "medium", "high"]

# VARIABLES
client = Groq()


# SOLVE_PROOF: Solve the proof
def solve_proof(goal, attempt=1, history=""):
    # Step 01: Generate the entries (all things we can assume to be true!)
    pairs = [(e.name, e.declaration) for e in Entry.get_all()]
    entries = axioms_text(pairs)

    # Step 02: Set up the message
    prompt = f"Given: {entries} \n Prove: {goal}"
    prompt += history

    messages = [
        {"role": "system", "content": RULES},
        {"role": "user", "content": prompt},
    ]

    proof = ""
    print("FINISHED PREP...")
    # Step 03: Call Groq!
    while True:
        try:
            print("SENDING REQUEST...")
            reply = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                reasoning_effort=EFFORTS[attempt - 1],
                max_completion_tokens=6000,
            )
            print("GOT REQUEST...")
            proof = reply.choices[0].message.content
            break
        except RateLimitError as err:
            delay = wait_time(str(err))
            print(err)
            print(f"Rate limited, retrying in {delay}s (Ctrl+C to stop)")
            time.sleep(delay)

    print(proof)
    return proof


# CLEAN: Take Groq's reply and clean up the trashy parts
def clean(reply):
    text = reply.replace("```lean", "").replace("```", "").strip()
    if text.startswith("theorem") and ":= by" in text:
        text = "by" + text.split(":= by", 1)[1]
    return text


def create_proof(goal=None):
    choose_goal(goal)

    entries = axioms_text([(e.name, e.declaration) for e in Entry.get_all()])

    history = ""
    for attempt in range(1, len(EFFORTS) + 1):
        print("SOLVING PROOF...")
        body = clean(solve_proof(goal, attempt, history))
        print("SOLVED PROOF...")
        source = f"{entries}\n{goal} := {body}\n"

        status = run_lean(source)
        if status == "SUC":
            return status

        history += f"\nFAILED PROOF:\n{body}\nRESULT: {status}\n"
        print("FAILED PROOF...")
    return status


def wait_time(message):
    match = re.search(r"try again in ((?:[\d.]+(?:ms|h|m|s))+)", message)
    if not match:
        return 60

    units = {"h": 3600, "m": 60, "s": 1, "ms": 0.001}
    parts = re.findall(r"([\d.]+)(ms|h|m|s)", match.group(1))
    total = sum(float(number) * units[unit] for number, unit in parts)
    return math.ceil(total * 2) / 2


def choose_goal(goal=None):
    if not (goal is None):
        return goal

    # TODO: find the next-best goal
    return None
