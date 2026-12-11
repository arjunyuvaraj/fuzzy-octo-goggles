# Fuzzy-Octo-Goggles
- Cuz im lazy L = Lean and P = Python
- Define the LEAN (L) sturcutre and axioms
- Look through Ls err msgs
- P-L BRIDGE
    - Run L on a fixed file and capture output
    - Pass the L code to Python (P)
    - Make P show the following states:
        1. Success
        2. Reject
        3. Erred
        4. Timed Out (figure out a good time limit)
    - Build the data structures for each proof
    - SQLite data base \<cries\>
- BENCHMARKING STUFF
    - Detect "cheating: " unfinished proofs, added axioms
    - Write some test cases
    - No ML model yet, just use Mr. Neibart as the model
    - Test the Bridge
    - Make some AI mistakes
    - Verify verity
- CONNECT
    - Connect bridge to database
    - Build a super small UI
        - Shows list of proved stuff
        - Let's user click next
    - STILL using the Mr. Neibart model
- FULL LOOP
    - Come up with the input format
    - Make a translation layer: from input --> l
    - Render the math NICEEEE
- MODEL TIME
    - Find a model: hosted or local (I want local)
- USER ACTIONS:
    - Add the different user actions
    - Names are TBD
    - CONTINUE: Model proves the next theorem
    - SUPPLEMENT: User gives a theorem to prove, or a full proof to add
    - REVISE: User edits a proof
    - APPEND: Add a new axiom
    - Throughout this process, make use of the seperate L verficiation layer to ensure user isn't being a bad boy
    - TBD FOR LATER: Contradictions occurs, prove it!
