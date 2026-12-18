# IMPORTS
import re
import secrets
import subprocess
import tempfile
from pathlib import Path

# CONSTANTS
SUCCESS, ERROR, TIMED_OUT, REJECT, SYSTEM = "SUC", "ERR", "TIM", "REJ", "SYS"
LIMIT = 30  # seconds; loading Lean's tools takes a moment
STANDARD = {"propext", "Classical.choice", "Quot.sound"}  # Lean's fixed logic layer
# Lean's built-in data. A proof that reaches any of these is cheating.
# (Bool is allowed: grind and simp use it internally, and it can't reach the user's own types.)
BANNED = ["Nat", "Int", "List", "Array", "String", "Char", "Fin", "Float",
          "UInt8", "UInt16", "UInt32", "UInt64", "USize"]
SEARCH = "first | grind | simp_all | solve_by_elim"  # no omega, no decide

# Lean code appended to every file: walk everything the theorem depends on.
WATCHER = """
open Lean in
partial def walk_NONCE (env : Environment) (todo : List Name) (seen : NameSet) : NameSet :=
  match todo with
  | [] => seen
  | n :: rest =>
    if seen.contains n then walk_NONCE env rest seen else
    match env.find? n with
    | none => walk_NONCE env rest (seen.insert n)
    | some ci =>
      let used := ci.type.getUsedConstants ++ (ci.value?.map (·.getUsedConstants)).getD #[]
      walk_NONCE env (used.toList ++ rest) (seen.insert n)

open Lean in
#eval show CoreM Unit from do
  let env ← getEnv
  unless env.contains `NAME do throwError "theorem NAME not found"
  let seen := walk_NONCE env [`NAME] {}
  let banned : List Name := [BANNED]
  let mut bad : List String := []
  let mut axs : List String := []
  for n in seen.toList do
    if banned.contains n.getRoot then bad := toString n :: bad
    if let some (.axiomInfo _) := env.find? n then axs := toString n :: axs
  IO.println s!"NONCE BAD {" ".intercalate bad}"
  IO.println s!"NONCE AXIOMS {" ".intercalate axs}"
"""

# Lean tactic: assume every axiom that is a statement or a constant (not a type).
HELPER = """
open Lean Elab Tactic Meta in
elab "use_axioms " "[" ids:ident,* "]" : tactic => do
  for id in ids.getElems do
    let ci ← getConstInfo id.getId
    unless (← whnf ci.type).isSort do
      evalTactic (← `(tactic| have := $id))
"""


def check_source(source, name, allowed):
    """Run Lean on `source`. The theorem `name` may use only Lean's logic and `allowed`."""
    if "#exit" in source:
        return REJECT, "#exit is not allowed"
    nonce = secrets.token_hex(6)
    watcher = (WATCHER.replace("NONCE", nonce).replace("NAME", name)
               .replace("BANNED", ", ".join(f"`{b}" for b in BANNED)))
    full = f"import Lean\n{source}\n{watcher}"
    try:
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "check.lean"
            file.write_text(full, encoding="utf-8")
            result = subprocess.run(["lean", str(file)], capture_output=True,
                                    text=True, timeout=LIMIT)
    except subprocess.TimeoutExpired:
        return TIMED_OUT, ""
    except FileNotFoundError as err:
        return SYSTEM, str(err)

    output = result.stdout + result.stderr
    if result.returncode != 0:
        return ERROR, output
    bad = re.findall(rf"{nonce} BAD(.*)", output)
    axioms = re.findall(rf"{nonce} AXIOMS(.*)", output)
    if not bad or not axioms:
        return REJECT, "Could not read Lean's dependency report."
    extra = set(axioms[-1].split()) - STANDARD - set(allowed)
    if extra:
        return REJECT, f"Uses axioms that are not allowed: {', '.join(sorted(extra))}"
    if bad[-1].strip():
        return REJECT, f"Uses Lean's built-in data: {bad[-1].strip()}"
    return SUCCESS, output


def verify_proof(path, name, allowed):
    return check_source(Path(path).read_text(encoding="utf-8"), name, allowed)


def find_contradiction(axioms):
    """axioms: ordered list of (name, lean_type). Add them one at a time.
    Returns (name_of_first_axiom_that_breaks_things, proof) or (None, "")."""
    for k in range(1, len(axioms) + 1):
        names = [n for n, _ in axioms[:k]]
        source = HELPER + "\n".join(f"axiom {n} : {t}" for n, t in axioms[:k])
        source += f"\ntheorem inconsistent : False := by\n  use_axioms [{', '.join(names)}]\n  {SEARCH}"
        status, output = check_source(source, "inconsistent", names)
        if status == SUCCESS:
            return axioms[k - 1][0], source
    return None, ""