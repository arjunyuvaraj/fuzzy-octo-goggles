#!/usr/bin/env python3
"""
Groq Lean 4 breadth test.

Generates proofs for a diverse set of small Lean 4 theorems, writes every
successful solution to groq_test_solutions.lean, and asks Lean to verify the
combined file.

Requirements:
    pip install groq

Environment:
    export GROQ_API_KEY="..."

Run from inside your Lean/Lake project:
    python3 groq_breadth_test.py

Optional:
    python3 groq_breadth_test.py --model openai/gpt-oss-120b --attempts 2
    python3 groq_breadth_test.py --output my_solutions.lean
    python3 groq_breadth_test.py --max-completion-tokens 1200
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from groq import Groq, RateLimitError


DEFAULT_MODEL = "openai/gpt-oss-120b"
EFFORTS = ("low", "medium", "high")
MAX_WAITS = 10  # per theorem, for short (per-minute) rate limits

SYSTEM_PROMPT = """You are an expert Lean 4 theorem prover.
Prove the single theorem supplied by the user.

Return only the proof: either a proof term, or a tactic block beginning with `by`.
Do not use Markdown fences or explanations.
Do not use `sorry`, `admit`, new axioms, or any proof escape hatch.
Do not change the theorem statement.
Use only Lean 4 core; do not assume Mathlib is imported.
Prefer short, reliable proofs using `rfl`, `exact`, `simp`, `intro`,
`constructor`, `cases`, and `induction` where appropriate.
"""


# The theory under test. Both Lean and the model see these lines.
AXIOMS = """axiom B : Type
axiom z : B
axiom xadd : B → B → B
axiom xadd_z (a : B) : xadd a z = a
axiom xadd_self (a : B) : xadd a a = z
axiom xadd_comm (a b : B) : xadd a b = xadd b a
axiom xadd_assoc (a b c : B) : xadd (xadd a b) c = xadd a (xadd b c)
"""

# A proof may depend only on Lean's standard axioms and the ones above.
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"} | set(
    re.findall(r"^axiom (\w+)", AXIOMS, flags=re.MULTILINE)
)


@dataclass(frozen=True)
class TestCase:
    category: str
    name: str
    statement: str


TESTS = [
    TestCase("equality", "test_eq_refl", "theorem test_eq_refl (n : Nat) : n = n"),
    TestCase("natural numbers", "test_nat_add_zero", "theorem test_nat_add_zero (n : Nat) : n + 0 = n"),
    TestCase("natural numbers", "test_nat_zero_add", "theorem test_nat_zero_add (n : Nat) : 0 + n = n"),
    TestCase("natural numbers", "test_nat_add_assoc", "theorem test_nat_add_assoc (a b c : Nat) : (a + b) + c = a + (b + c)"),
    TestCase("natural numbers", "test_nat_add_comm", "theorem test_nat_add_comm (a b : Nat) : a + b = b + a"),
    TestCase("natural numbers", "test_nat_mul_zero", "theorem test_nat_mul_zero (n : Nat) : n * 0 = 0"),
    TestCase("natural numbers", "test_nat_zero_mul", "theorem test_nat_zero_mul (n : Nat) : 0 * n = 0"),
    TestCase("natural numbers", "test_nat_succ_eq_add_one", "theorem test_nat_succ_eq_add_one (n : Nat) : Nat.succ n = n + 1"),
    TestCase("natural numbers", "test_nat_le_refl", "theorem test_nat_le_refl (n : Nat) : n ≤ n"),
    TestCase("natural numbers", "test_nat_lt_succ", "theorem test_nat_lt_succ (n : Nat) : n < Nat.succ n"),
    TestCase("propositional logic", "test_imp_identity", "theorem test_imp_identity (P : Prop) : P → P"),
    TestCase("propositional logic", "test_and_comm", "theorem test_and_comm (P Q : Prop) : P ∧ Q → Q ∧ P"),
    TestCase("propositional logic", "test_or_comm", "theorem test_or_comm (P Q : Prop) : P ∨ Q → Q ∨ P"),
    TestCase("propositional logic", "test_double_negation_intro", "theorem test_double_negation_intro (P : Prop) : P → ¬¬P"),
    TestCase("propositional logic", "test_iff_refl", "theorem test_iff_refl (P : Prop) : P ↔ P"),
    TestCase("booleans", "test_bool_not_not", "theorem test_bool_not_not (b : Bool) : (!!b) = b"),
    TestCase("booleans", "test_bool_and_true", "theorem test_bool_and_true (b : Bool) : (b && true) = b"),
    TestCase("lists", "test_list_append_nil", "theorem test_list_append_nil (xs : List Nat) : xs ++ [] = xs"),
    TestCase("lists", "test_list_nil_append", "theorem test_list_nil_append (xs : List Nat) : [] ++ xs = xs"),
    TestCase("lists", "test_list_length_cons", "theorem test_list_length_cons (x : Nat) (xs : List Nat) : (x :: xs).length = xs.length + 1"),
    TestCase("lists", "test_list_length_append", "theorem test_list_length_append (xs ys : List Nat) : (xs ++ ys).length = xs.length + ys.length"),
    TestCase("functions", "test_function_identity", "theorem test_function_identity : (fun n : Nat => n) = (fun n => n)"),
    TestCase("user axioms", "t_z_xadd", "theorem t_z_xadd (a : B) : xadd z a = a"),
    TestCase("user axioms", "t_cancel", "theorem t_cancel (a b : B) : xadd (xadd a b) b = a"),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate and verify a broad Lean 4 proof test suite using Groq.")
    parser.add_argument("--model", default=os.getenv("GROQ_MODEL", DEFAULT_MODEL))
    parser.add_argument("--attempts", type=int, default=4, help="Attempts per theorem, including repairs.")
    parser.add_argument("--max-completion-tokens", type=int, default=4000)
    parser.add_argument("--reasoning-effort", choices=("low", "medium", "high"), default="high")
    parser.add_argument("--lean-command", default=os.getenv("LEAN_COMMAND", "lake env lean"))
    parser.add_argument("--output", type=Path, default=Path("groq_test_solutions.lean"))
    parser.add_argument("--cache", type=Path, default=Path("proof_cache.json"),
                        help="Solved proofs are saved here and reused without calling the model.")
    parser.add_argument("--max-wait", type=int, default=3600,
                        help="Longest daily-limit wait to sit through, in seconds. 0 stops at once.")
    return parser.parse_args()


def extract_proof(raw: str) -> str:
    text = raw.strip()
    text = re.sub(r"^```(?:lean4?|text)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text).strip()

    if not text:
        raise ValueError("Empty reply.")

    if re.search(r"\b(sorry|admit)\b", text):
        raise ValueError("Response contains `sorry` or `admit`.")
    return text


def lean_check(source: str, lean_command: str, cwd: Path) -> tuple[bool, str]:
    handle = tempfile.NamedTemporaryFile(
        mode="w", suffix=".lean", prefix="groq_check_",
        dir=cwd, encoding="utf-8", delete=False
    )
    temp_path = Path(handle.name)
    try:
        with handle:
            handle.write(source)
        command = shlex.split(lean_command) + [str(temp_path)]
        result = subprocess.run(
            command, cwd=cwd, text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, timeout=180, check=False
        )
        return result.returncode == 0, result.stdout
    except subprocess.TimeoutExpired:
        return False, "Lean verification timed out after 180 seconds."
    except FileNotFoundError:
        return False, f"Could not run {lean_command!r}. Check Lean/Lake installation and PATH."
    finally:
        temp_path.unlink(missing_ok=True)


def check_axioms(source: str, name: str, lean_command: str, cwd: Path) -> tuple[bool, str]:
    """Ask Lean what the theorem depends on and reject anything unexpected."""
    ok, output = lean_check(f"{source}\n#print axioms {name}\n", lean_command, cwd)
    if not ok:
        return False, output
    if f"'{name}' does not depend on any axioms" in output:
        return True, ""
    found = re.findall(rf"'{re.escape(name)}' depends on axioms: \[(.*?)\]", output, flags=re.DOTALL)
    if not found:
        return False, "Could not read the axiom list for this theorem."
    extra = {a.strip() for a in found[-1].split(",")} - ALLOWED_AXIOMS
    if extra:
        return False, f"Proof depends on axioms that are not allowed: {', '.join(sorted(extra))}"
    return True, ""


def load_cache(path: Path) -> dict[str, str]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_cache(path: Path, cache: dict[str, str]) -> None:
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(path)


def retry_seconds(exc: RateLimitError) -> float:
    try:
        return min(float(exc.response.headers["retry-after"]) + 1, 90)
    except (AttributeError, KeyError, ValueError):
        return 30


def suggested_wait(message: str) -> float:
    """Read Groq's 'try again in 1h2m3.5s' as seconds (5 minutes if absent)."""
    match = re.search(r"try again in ((?:[\d.]+(?:ms|h|m|s))+)", message)
    if not match:
        return 300
    units = {"h": 3600, "m": 60, "s": 1, "ms": 0.001}
    parts = re.findall(r"([\d.]+)(ms|h|m|s)", match.group(1))
    return sum(float(number) * units[unit] for number, unit in parts)


def verify(source: str, name: str, lean_command: str, cwd: Path) -> tuple[bool, str]:
    """Lean must accept the file, and the theorem may use only allowed axioms."""
    ok, diagnostic = lean_check(source, lean_command, cwd)
    if ok:
        ok, diagnostic = check_axioms(source, name, lean_command, cwd)
    return ok, diagnostic


def request_proof(
    client: Groq,
    model: str,
    test: TestCase,
    accumulated_source: str,
    feedback: str | None,
    max_completion_tokens: int,
    reasoning_effort: str,
) -> tuple[str | None, dict[str, int], str | None]:
    prompt = (
        f"Prove this Lean 4 theorem:\n\n{test.statement} := by\n  <proof>\n\n"
        "Return only what replaces <proof> and its `by`: a proof term, or a block beginning with `by`.\n"
        "The declarations already available in the file are:\n"
        f"```lean\n{accumulated_source}\n```\n"
        "Use Lean 4 core only. Do not assume Mathlib."
    )
    if feedback:
        prompt += (
            "\n\nYour previous attempt failed to compile. Correct the proof using "
            f"this Lean diagnostic:\n{feedback[-6000:]}"
        )

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        max_completion_tokens=max_completion_tokens,
        reasoning_effort=reasoning_effort,
    )
    choice = response.choices[0]
    usage = response.usage
    counts = {
        "prompt_tokens": int(getattr(usage, "prompt_tokens", 0) or 0),
        "completion_tokens": int(getattr(usage, "completion_tokens", 0) or 0),
        "total_tokens": int(getattr(usage, "total_tokens", 0) or 0),
    }
    try:
        proof = extract_proof(choice.message.content or "")
    except ValueError as exc:
        proof, problem = None, f"{exc} (finish_reason={choice.finish_reason})"
    else:
        problem = None
    return proof, counts, problem


def main() -> int:
    args = parse_args()
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print('ERROR: Set GROQ_API_KEY first: export GROQ_API_KEY="..."', file=sys.stderr)
        return 2
    if args.attempts < 1:
        print("ERROR: --attempts must be at least 1.", file=sys.stderr)
        return 2

    output_path = args.output.expanduser().resolve()
    working_dir = Path.cwd()
    client = Groq(api_key=api_key, max_retries=5)

    imports = "-- Generated by groq_breadth_test.py\n-- Every theorem below was checked with Lean.\n\n" + AXIOMS + "\n"
    solved_blocks: list[str] = []
    failures: list[tuple[TestCase, str]] = []
    total_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

    print(f"Model: {args.model}")
    print(f"Tests: {len(TESTS)}")
    print(f"Output: {output_path}\n")

    cache = load_cache(args.cache)
    skipped: list[TestCase] = []
    daily_limit: str | None = None
    top_effort = EFFORTS.index(args.reasoning_effort)

    for index, test in enumerate(TESTS, start=1):
        print(f"[{index:02}/{len(TESTS)}] {test.category}: {test.name}")
        feedback = None
        solved_block = None
        attempt = 0
        waits = 0

        # A saved proof costs no tokens, but Lean still has to accept it.
        if test.statement in cache:
            block = f"{test.statement} := {cache[test.statement]}\n"
            candidate = imports + "\n\n".join(solved_blocks + [block])
            if verify(candidate, test.name, args.lean_command, working_dir)[0]:
                solved_block = block
                print("  PASS (saved proof, no tokens used)")

        while solved_block is None and daily_limit is None and attempt < args.attempts:
            accumulated = imports + "\n\n".join(solved_blocks)
            # Start cheap and think harder only after a failure.
            effort = EFFORTS[min(attempt, top_effort)]
            try:
                proof, usage, problem = request_proof(
                    client, args.model, test, accumulated, feedback,
                    args.max_completion_tokens, effort
                )
            except RateLimitError as exc:
                if "per day" in str(exc):
                    delay = suggested_wait(str(exc)) + 5
                    if delay <= args.max_wait:
                        resume = time.strftime("%H:%M:%S", time.localtime(time.time() + delay))
                        print(f"  Daily limit reached, waiting until {resume} (Ctrl+C to stop)", flush=True)
                        time.sleep(delay)
                        continue
                    daily_limit = str(exc)
                    print("  Daily limit reached. No more model calls in this run.")
                    break
                waits += 1
                if waits > MAX_WAITS:
                    break
                delay = retry_seconds(exc)
                print(f"  Rate limited, waiting {delay:.0f}s (not counted as an attempt)")
                time.sleep(delay)
                continue
            except Exception as exc:
                attempt += 1
                feedback = f"Generation error: {exc}"
                print(f"  Attempt {attempt}: {feedback}")
                continue

            attempt += 1
            for key in total_usage:
                total_usage[key] += usage[key]
            if problem:
                feedback = f"Your reply could not be used: {problem}"
                print(f"  Attempt {attempt}: {feedback}")
                continue

            block = f"{test.statement} := {proof}\n"
            candidate = imports + "\n\n".join(solved_blocks + [block])
            ok, diagnostic = verify(candidate, test.name, args.lean_command, working_dir)

            if ok:
                solved_block = block
                cache[test.statement] = proof
                save_cache(args.cache, cache)
                print(f"  PASS (attempt {attempt}, {effort} effort)")
                break

            diagnostic = diagnostic or "Lean rejected the generated proof without a diagnostic."
            feedback = f"Your proof was:\n{proof}\n\nLean said:\n{diagnostic[-4000:]}"
            print(f"  FAIL (attempt {attempt}, {effort} effort)")
            if diagnostic.strip():
                print("  " + diagnostic.strip().replace("\n", "\n  ")[:1000])

        if solved_block is not None:
            solved_blocks.append(solved_block)
        elif attempt < args.attempts:
            skipped.append(test)
            print("  NOT RUN (rate limit)")
        else:
            failures.append((test, feedback or "No proof generated."))
            print("  RESULT: UNSOLVED")

        # Persist progress after each case so partial work is not lost.
        output_path.parent.mkdir(parents=True, exist_ok=True)
        header = imports
        if failures:
            header += "-- Tests not solved in this run:\n"
            for failed_test, _ in failures:
                header += f"-- UNSOLVED: {failed_test.name} ({failed_test.category})\n"
            header += "\n"
        output_path.write_text(header + "\n\n".join(solved_blocks), encoding="utf-8")

    final_source = output_path.read_text(encoding="utf-8")
    print("\nFinal verification of the complete solutions file...")
    final_ok, final_diagnostic = lean_check(final_source, args.lean_command, working_dir)

    print("\n" + "=" * 60)
    print(f"Passed: {len(solved_blocks)}/{len(TESTS)}")
    print(f"Unsolved: {len(failures)}/{len(TESTS)}")
    print(f"Not run (rate limit): {len(skipped)}/{len(TESTS)}")
    print(f"Final combined Lean verification: {'PASS' if final_ok else 'FAIL'}")
    print(f"Token usage: {total_usage}")
    print(f"Solutions file: {output_path}")

    if not final_ok:
        print("\nFinal Lean diagnostic:")
        print(final_diagnostic)

    if failures:
        print("\nUnsolved tests:")
        for test, reason in failures:
            print(f"- {test.name}: {reason.split('Lean said:\n')[-1].splitlines()[0] if reason else 'Unknown error'}")

    if skipped:
        print("\nNot run: " + ", ".join(test.name for test in skipped))
        wait = re.search(r"try again in ([0-9hms.]+?)\.(?:\s|$)", daily_limit or "")
        if wait:
            print(f"Groq suggests waiting at least {wait.group(1)} for the next call.")
        print("Run the same command again later. Saved proofs are not requested again.")

    return 0 if final_ok and not failures and not skipped else 1


if __name__ == "__main__":
    raise SystemExit(main())