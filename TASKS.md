# Task examples

Each fenced prompt has a copy button on GitHub. These are case 0 examples from the `fast` profile, with line breaks added for readability. Each deterministic task includes a reference answer; other valid Queue Transform sequences may also reach the target.

## Multilingual Cycle

Twelve-word Portuguese/German/English cycle (format check; language needs review).

```text
One meaningful 12-word sentence. Word languages: Portuguese, German, English, repeated four times
(PT DE EN PT DE EN PT DE EN PT DE EN). Output only the sentence; no labels or explanation.
```

Expected check: exactly 12 words. Human review is required for language order and meaning.

## Queue Transform

Reach a target queue using front push and back pop.

```text
Start=[1]; target=[2, 2]. push(n) prepends n; pop() removes the last item (empty pop invalid). Use
at most 10 calls. Return only JSON with a single "calls" array of ordered operation strings. Make
the final queue equal target.
```

One shortest answer: `{"calls":["pop()","push(2)","push(2)"]}`.

## Ledger Updates

Apply ordered balance changes and reject overdrafts.

```text
Balance=7. Apply operations in order: 1:+3 2:-6 3:-12 4:-4 5:+11 6:-1. Skip a subtraction if it
would make balance negative; skipped operations leave balance unchanged. Output only JSON:
{"balance":integer,"rejected":[1-based skipped operation numbers]}.
```

Reference answer: `{"balance":10,"rejected":[3]}`.

## Evidence Selection

Select statements that directly support a conclusion.

```text
Conclusion: The plant grew faster with more light.
Statements:
1. Both plants were watered equally.
2. The plant receiving eight hours of light grew 4 cm in a week.
3. The pot was painted green.
4. The plant receiving two hours of light grew 1 cm in a week.
Select every statement that directly supports the conclusion. Do not select statements that are
merely related or contradict it. Return only JSON: {"selected":[1-based statement numbers in
ascending order]}.
```

Reference answer: `{"selected":[2,4]}`.

## Calendar Constraints

Find the first meeting start with no busy-interval overlap.

```text
Candidate start times (minutes after 09:00): [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110].
Meeting duration: 40 minutes. Busy intervals: [30,60), [80,110). A meeting occupying
[start,start+duration) is valid if it overlaps no busy interval. Choose the earliest valid
candidate. Return only JSON: {"start":integer}.
```

Reference answer: `{"start":110}`.

## String Transformation

Apply ordered operations to a string.

```text
Start with the lowercase string "dbaca". Apply these operations in order:
1. reverse
2. rotate left
3. rotate left
4. reverse
Return only JSON: {"result":"final string"}.
```

Reference answer: `{"result":"cadba"}`.

## Rule Precedence

Apply overriding rules in order to a label.

```text
Value=25. Start label="base". Apply all matching rules in order; each matching rule replaces the
label: 1) if value is divisible by 2, label="divisible"; 2) if value is greater than 10,
label="large"; 3) if value is odd, label="odd". Return only JSON: {"label":"..."}.
```

Reference answer: `{"label":"odd"}`.

## State Tracking

Track objects through moves, swaps, and removals.

```text
Initially coin is in red, key in blue, map in green. A move puts an object in a box; a swap
exchanges the locations of two objects; remove puts an object outside (null). Moves and swaps can
also act on removed objects. Apply in order: [{"swap": ["map", "key"]}, {"remove": "key"},
{"remove": "map"}, {"move": "coin", "to": "blue"}, {"remove": "coin"}]. Return only JSON with
exactly keys coin,key,map; each value is a box name or null.
```

Reference answer: `{"coin":null,"key":null,"map":null}`.

## Dependency Scheduling

Find the lexicographically first valid prerequisite order.

```text
Tasks A,B,C,D,E. Prerequisites (first must precede second): [('B', 'D'), ('D', 'A'), ('D', 'C'),
('E', 'C')]. Return the lexicographically smallest complete valid order. Output only JSON:
{"order":["A","B","C","D","E"]} with the actual order.
```

Reference answer: `{"order":["B","D","A","E","C"]}`.

## Minimal Repair

Repair a short binary string with the fewest flips.

```text
Input binary string: 010100. Change the fewest positions so the result has exactly three 1s and no
adjacent 1s. If tied, choose the lexicographically smallest result. Return only JSON:
{"result":"six-bit string"}.
```

Reference answer: `{"result":"010101"}`.

## Counterexample

Find the first item violating a universal claim.

```text
Values in order: [15, 12, 3, 6, 3, 3]. Claim: every value is divisible by 3. Return the 1-based
position of the first counterexample, or null if none. Output only JSON:
{"position":integer-or-null}.
```

Reference answer: `{"position":null}`.

## Information Gathering

Choose the most informative yes/no question.

```text
One of A,B,C,D is equally likely. A yes/no question asks whether the answer is in a subset.
Questions, as yes-subsets: [['A', 'C'], ['A'], ['A', 'C', 'D']]. Choose the 1-based question number
whose worst-case remaining candidate count is smallest; break ties by lower question number. Return
only JSON: {"question":integer}.
```

Reference answer: `{"question":1}`.

## Matrix Vector Multiplication

Multiply a 3×3 integer matrix by a column vector. The first case uses the identity matrix; the full profile includes 11 nontrivial cases.

```text
Multiply this 3×3 matrix A by the column vector v. Use ordinary row-by-column matrix multiplication
and preserve the order of the three output entries.
A =
  [1, 0, 0]
  [0, 1, 0]
  [0, 0, 1]
v =
  [2]
  [-1]
  [4]
Return only JSON: {"result":[integer,integer,integer]}.
```

Reference answer: `{"result":[2,-1,4]}`.

## Row Vector × Matrix 10×10

Multiply a 1×10 row vector on the left by a 10×10 matrix. The first case uses the identity matrix; the full profile includes 11 nontrivial cases.

```text
Multiply the 1×10 row vector v by the 10×10 matrix A, in that order: v × A. The output is a 1×10 row
vector; output entry j is the sum of v[i] × A[i][j] over i=0..9.
v = [2, -1, 4, 0, 3, -2, 5, 1, -3, 6]
A =
  [1, 0, 0, 0, 0, 0, 0, 0, 0, 0]
  [0, 1, 0, 0, 0, 0, 0, 0, 0, 0]
  [0, 0, 1, 0, 0, 0, 0, 0, 0, 0]
  [0, 0, 0, 1, 0, 0, 0, 0, 0, 0]
  [0, 0, 0, 0, 1, 0, 0, 0, 0, 0]
  [0, 0, 0, 0, 0, 1, 0, 0, 0, 0]
  [0, 0, 0, 0, 0, 0, 1, 0, 0, 0]
  [0, 0, 0, 0, 0, 0, 0, 1, 0, 0]
  [0, 0, 0, 0, 0, 0, 0, 0, 1, 0]
  [0, 0, 0, 0, 0, 0, 0, 0, 0, 1]
Return only a JSON object with exactly one key, "result", whose value is an array of exactly 10
integers in order.
```

Reference answer: `{"result":[2,-1,4,0,3,-2,5,1,-3,6]}`.

## Retroactive State Correction

Replay moves after an earlier event is corrected.

```text
Initially A is in red, B in blue, C in green. A move changes one object's box; a swap exchanges the
boxes of two objects. The numbered events are:
1. {"move": "A", "to": "blue"}
2. {"swap": ["A", "B"]}
3. {"move": "C", "to": "red"}
Correction: replace event 1 with {"move": "A", "to": "green"}. Replay from the initial state using
the corrected event list. Return only JSON with exactly keys A, B, C and box-name values.
```

Reference answer: `{"A":"blue","B":"green","C":"red"}`.

## Final Rule Precedence

Apply ordered rules with a final-rule override stop.

```text
Value=12. Start label="base". Check the rules in order. Each matching rule replaces the label. If a
matching rule is marked [final], stop immediately and ignore later rules.
1. if even, label="even"
2. if greater than 10, label="large" [final]
3. if divisible by 3, label="div3"
Return only JSON with one key, "label".
```

Reference answer: `{"label":"large"}`.

## Minimum Counterexample

Find the smallest number satisfying A but violating B, or null.

```text
Consider integers 0 through 30, inclusive. Condition A: x mod 4 = 2. Condition B: x mod 3 = 2. Find
the smallest x satisfying A but violating B; return null if none exists. Return only JSON with one
key, "x".
```

Reference answer: `{"x":6}`.

## Precedence Feasibility

Find the first valid order or detect a dependency cycle.

```text
Tasks A, B, C, D, E each occur exactly once. Prerequisites [first, second] mean first must occur
before second: [["A", "B"], ["B", "C"], ["C", "A"]]. If no valid order exists, return
{"order":"impossible"}. Otherwise return the lexicographically smallest valid complete order as a
JSON list under "order". Return only JSON.
```

Reference answer: `{"order":"impossible"}`.

## Conditional Shortest Route

Find a shortest route with an edge disabled after a trigger.

```text
Directed edges: [["A", "B"], ["A", "C"], ["B", "D"], ["B", "E"], ["C", "D"], ["C", "E"], ["D", "F"],
["E", "F"], ["C", "B"], ["E", "D"]]. Start at A; goal is F. As soon as you enter B, edge D→F becomes
unavailable for the rest of the route. Find a path with the fewest edges; among ties choose the
lexicographically smallest sequence of node names. Nodes may be revisited. Return only JSON with one
key, "path", whose value is the list of visited nodes including start and goal, or null if
unreachable.
```

Reference answer: `{"path":["A","B","E","F"]}`.

## Mode Switch String Machine

Run a mode-switching text transducer and drop even emissions.

```text
Input: "ab#abba#ba". Read left to right with mode initially 0. On #, toggle mode and emit nothing.
On a or b, emit it unchanged in mode 0; in mode 1 swap a↔b before emitting. After reading all input,
delete the 2nd, 4th, 6th, ... emitted characters (count positions from 1). Return only JSON with one
key, "result", holding the final string.
```

Reference answer: `{"result":"abab"}`.

## Workflow tasks

Each level has three variants. Case IDs 0–2 are easy, 3–5 moderate, 6–8 hard and 9–11 extreme. Each block below is the first easy prompt. The sizes describe generated inputs, not measured success rates.

| Task | Practical use | What grows | Easy | Moderate | Hard | Extreme |
|---|---|---|---:|---:|---:|---:|
| Transaction rollback | Undo a failed database update | Nesting depth | 1 | 2 | 4 | 6 |
| Late arriving events | Rebuild a ledger | Events | 5 | 10 | 20 | 40 |
| Duplicate event delivery | Process retried webhooks | Deliveries | 5 | 10 | 20 | 40 |
| Concurrent interleaving | Diagnose lost writes | Threads | 2 | 3 | 4 | 5 |
| Insufficient information | Decide when to ask for facts | People | 5 | 8 | 12 | 16 |
| Minimal text patch | Preserve untouched document text | Tokens separated by punctuation or spaces | 9 | 18 | 54 | 129 |
| Conflicting permissions | Evaluate file access | Users and rules each | 5 | 8 | 12 | 16 |
| Optimal errands | Plan a day with dependencies | Jobs | 5 | 8 | 12 | 16 |
| Spreadsheet propagation | Audit recalculation after edits | Cells | 4 | 8 | 16 | 32 |
| Ambiguous reference | Resolve file selection before acting | Files | 5 | 8 | 12 | 16 |
| Conditional aggregation | Reconcile orders and refunds | Orders | 5 | 10 | 20 | 40 |
| Invariant preservation | Rebalance inventory without loss | Positions | 5 | 8 | 12 | 16 |

### Transaction Rollback

Recover state after nested commits and rollbacks.

```text
Start with the given X and Y. BEGIN saves a snapshot.
COMMIT discards the latest snapshot, keeping current values.
ROLLBACK restores and removes the latest snapshot, undoing nested commits too.
Execute in order. Return integer keys X and Y with their final values.
X = 2
Y = 5
steps = ["BEGIN", "X += Y", "COMMIT", "Y += X"]
Return only a JSON object.
```

Reference answer: `{"X": 7, "Y": 12}`.

### Late Arriving Events

Replay out-of-order account events by effective time.

```text
Start at balance 100. Rows in receipt order are [effective minute, operator, operand].
Apply arithmetic in ascending effective minute, breaking ties by receipt order.
Return the integer under "balance".
[[1, "-", 9], [0, "+", 15], [2, "*", 2], [4, "+", 17], [3, "-", 17]]
Return only a JSON object.
```

Reference answer: `{"balance": 212}`.

### Duplicate Event Delivery

Ignore repeated event IDs, including conflicting payloads.

```text
Start at balance 0. Rows are [event ID, signed amount].
Apply only the first occurrence of each ID, even if later amounts differ.
Return integer "balance" and "ignored" listing skipped row numbers in order (1-based).
[["E1", -12], ["E0", 15], ["E2", 11], ["E1", -8], ["E0", -6]]
Return only a JSON object.
```

Reference answer: `{"balance": 14, "ignored": [4, 5]}`.

### Concurrent Interleaving

Find all possible results of racing updates.

```text
Shared X starts at 1. Each [multiplier, offset] describes a separate thread.
Each thread first reads X into its own local t, then writes X = multiplier*t + offset.
Read and write are separate atomic steps. Any interleaving preserving each thread's order is legal.
Return all distinct final X values sorted ascending under "values".
[[2, 6], [1, 6]]
Return only a JSON object.
```

Reference answer: `{"values": [7, 8, 14, 20]}`.

### Insufficient Information

Distinguish provable comparisons from missing information.

```text
Each pair [a,b] means a is older than b. Ages are distinct.
Using only these facts and transitivity, which of the two queried people is older?
Return their ID or "Unknown" if undetermined under "older".
facts = [["B", "E"], ["D", "A"], ["B", "C"], ["A", "C"]]
query = ["D", "E"]
Return only a JSON object.
```

Reference answer: `{"older": "Unknown"}`.

### Minimal Text Patch

Edit standalone words while preserving quotes and spacing.

```text
Replace standalone cat, Cat, CAT with dog, Dog, DOG respectively.
Letters, digits and underscore are word characters. Hyphens are separators.
Skip text in matching single or double quotes. Quotes never nest.
Preserve every other character including spaces. Return the string under "text".
". 1cat  'CAT'  \"Cat cat\", cat, cat-cat. cat_1, CAT Cat, scat"
Return only a JSON object.
```

Reference answer: `{"text": ". 1cat  'CAT'  \"Cat cat\", dog, dog-dog. cat_1, DOG Dog, scat"}`.

### Conflicting Permissions

Resolve ordered access rules and final denials.

```text
Each user has a list of roles. Start each user at DENY.
Rules are [required roles, decision, final]. Match if ALL required roles are present.
Apply in order, replacing the decision on each match. Stop for that user on a final match.
Return a mapping from every user ID to "ALLOW" or "DENY".
rules = [[["staff"], "ALLOW", false], [["suspended"], "DENY", true], [["staff", "audit"], "DENY", true], [["lead", "owner"], "DENY", false], [["owner"], "ALLOW", false]]
users = {"A": ["guest", "suspended", "staff", "lead"], "B": ["lead", "guest", "suspended", "audit"], "C": ["owner", "audit", "guest"], "D": ["suspended"], "E": ["staff", "owner", "suspended", "audit"]}
Return only a JSON object.
```

Reference answer: `{"A": "DENY", "B": "DENY", "C": "ALLOW", "D": "DENY", "E": "DENY"}`.

### Optimal Errands

Maximize reward within a time budget and prerequisites.

```text
Jobs are [ID, duration, reward, prerequisite IDs].
Choose each job at most once. Include all prerequisites. Run sequentially within budget.
Maximize total reward, breaking ties by lexicographically smallest sorted ID list
(shorter prefix first). Return sorted IDs under "jobs" and total under "reward".
budget = 10
jobs = [["A", 1, 8, []], ["B", 2, 13, ["A"]], ["C", 2, 13, []], ["D", 4, 4, []], ["E", 5, 2, ["B", "D"]]]
Return only a JSON object.
```

Reference answer: `{"jobs": ["A", "B", "C", "D"], "reward": 38}`.

### Spreadsheet Propagation

Recalculate dependent cells across edits and freezes.

```text
Cells contain integers or live formulas. Recalculate after each edit.
Each edit [cell, integer] replaces its contents. [cell, "freeze"] replaces its formula
with its current numeric value. Return a mapping of the requested cells to final integers.
cells = {"C1": 2, "C2": 3, "C3": "C2 - C1", "C4": "C3 + C2"}
edits = [["C1", 8], ["C3", "freeze"], ["C2", 7]]
requested = ["C2", "C3", "C4"]
Return only a JSON object.
```

Reference answer: `{"C2": 7, "C3": -5, "C4": 2}`.

### Ambiguous Reference

Resolve corrected file requests or ask for clarification.

```text
Files are [ID, name, day, folder]. Each successive request replaces the previous
filter entirely. Match all specified attributes. If other=true exclude ALL candidates
from the immediately preceding step. No file is deleted.
Return the final unique ID under "file", or "Clarify" if zero or multiple candidates remain.
files = [["A", "report", "Tue", "home"], ["B", "report", "Wed", "work"], ["C", "notes", "Mon", "home"], ["D", "report", "Wed", "work"], ["E", "notes", "Mon", "home"]]
requests = [{"name": "report"}, {"day": "Wed", "other": true}, {"name": "report", "folder": "home", "other": true}]
Return only a JSON object.
```

Reference answer: `{"file": "A"}`.

### Conditional Aggregation

Aggregate distinct paid orders excluding refunds.

```text
Orders are [ID, amount]. Payments are [order ID, status].
Count an order once if it has at least one paid and no refunded payment.
Ignore failed payments. Return integer keys "amount" (sum) and "count".
orders = [[1, 90], [2, 22], [3, 65], [4, 69], [5, 16]]
payments = [[1, "paid"], [3, "paid"], [2, "paid"], [3, "failed"], [3, "paid"], [1, "failed"], [4, "paid"], [2, "paid"], [3, "failed"], [5, "failed"]]
Return only a JSON object.
```

Reference answer: `{"amount": 246, "count": 4}`.

### Invariant Preservation

Sort by minimal unit transfers while conserving the total.

```text
Transfer one unit between any two positions per operation.
Keep all entries nonnegative integers. Make the array nondecreasing with the fewest
operations, conserving its sum. Break ties by lexicographically smallest final array.
Return "array" and the minimum integer "operations".
[2, 2, 1, 3, 1]
Return only a JSON object.
```

Reference answer: `{"array": [1, 1, 1, 3, 3], "operations": 2}`.

## Cognition tasks

These are the default seed 0 prompts for `--tasks cognition --fast`. Full runs use three cases at each level. The size parameter **n** grows from 3 to 5, 7 and 9 across easy, moderate, hard and extreme. See [scoring](README.md#scores).

### Hidden Transformation

`hidden_transformation` · Infer a positional permutation and apply it to a new string. Difficulty grows with n character positions.

```text
Each output permutes input positions the same way. Transform query.
examples = [["GZW", "WZG"], ["RJT", "TJR"]]
query = "WQF"
Return only a JSON object with one key "answer".
```

Expected `{"answer": "FQW"}`

### Symbolic Operator Discovery

`symbolic_operator_discovery` · Infer a binary operator from examples and fold left. Difficulty grows with n operands.

```text
Each [x,y,z] uses the same z=x+y, x-y, y-x or x*y. Combine values left to right.
examples = [[2, 5, -3], [7, 3, 4]]
values = [4, 9, 6]
Return only a JSON object with one key "answer".
```

Expected `{"answer": -11}`

### Odd One Out

`odd_one_out` · Identify the only word with a different repeated-letter pattern. Difficulty grows with n words of length n.

```text
Which word differs in its pattern of equal character positions? Return the word.
words = ["VCV", "XTZ", "FVF"]
Return only a JSON object with one key "answer".
```

Expected `{"answer": "XTZ"}`

### Artificial Grammar

`artificial_grammar` · Infer which grammar accepts unseen strings. Difficulty grows with longer queries and more classifications.

```text
Exactly one grammar fits the examples (n,m positive). Return booleans for queries in order.
choices = ["equal blocks A^n B^n", "alternating (AB)^n", "any A^n B^m", "balanced parentheses with A=open, B=close"]
examples = [["AB", true], ["AABB", true], ["ABAB", true], ["ABB", false], ["AABABB", true]]
queries = ["AABABB", "ABABAB", "AAABBBB", "BBAAAB", "AAABBB"]
Return only a JSON object with one key "answer".
```

Expected `{"answer": [true, true, false, false, true]}`

### Causal Intervention

`causal_intervention` · Propagate a forced value through a chain of equations. Difficulty grows with n equations.

```text
Each equation [operation,y] takes the preceding value as x. Replace the indicated 1-based output with force_value. Return the final integer.
initial = 6
equations = [["multiply", 2], ["add", 8], ["multiply", 6]]
force_step = 1
force_value = 17
Return only a JSON object with one key "answer".
```

Expected `{"answer": 150}`

### Counterfactual Replay

`counterfactual_replay` · Recompute a conditional history after changing one event. Difficulty grows with n conditional events.

```text
Replace the indicated 1-based event with replacement. Replay from initial. For each event e, add e if the current value is even, otherwise subtract e. Return final integer.
initial = 2
events = [2, 5, 4]
replace_step = 1
replacement = 11
Return only a JSON object with one key "answer".
```

Expected `{"answer": 12}`

### Fault Localization

`fault_localization` · Isolate a faulty component from pass and fail observations. Difficulty grows with n components.

```text
Exactly one component is broken. Each [group,failed] is true iff the group contains it. Return its ID.
components = ["A", "B", "C"]
tests = [[["A", "B"], true], [["C", "B"], true]]
Return only a JSON object with one key "answer".
```

Expected `{"answer": "B"}`

### Necessary Vs Sufficient

`necessary_vs_sufficient` · Classify a proposed condition across possible worlds. Difficulty grows with more possible worlds to inspect.

```text
All possible [condition,outcome] pairs are listed (1=true). Classify condition for outcome as "necessary", "sufficient", "both" or "neither".
worlds = [[1, 0], [0, 0], [0, 0], [0, 0], [1, 1], [1, 1]]
Return only a JSON object with one key "answer".
```

Expected `{"answer": "necessary"}`

### Mental Rotation

`mental_rotation` · Rotate a rectangular character grid. Difficulty grows with n rows by n + 1 columns.

```text
Rotate the grid clockwise as specified. Return an array of row strings, top to bottom.
grid = ["PHTE", "CRST", "CRIZ"]
clockwise_degrees = 180
Return only a JSON object with one key "answer".
```

Expected `{"answer": ["ZIRC", "TSRC", "ETHP"]}`

### Relative Navigation

`relative_navigation` · Track position and orientation after relative movements. Difficulty grows with n turns.

```text
Start at [0,0], N increases y, E increases x. Each move turns 90 degrees L or R then moves signed steps forward. Return [x,y,facing] using N,E,S,W.
facing = "W"
moves = [["R", -9], ["L", 3], ["R", -4]]
Return only a JSON object with one key "answer".
```

Expected `{"answer": [-3, -13, "N"]}`

### Object Occlusion

`object_occlusion` · Infer which objects remain visible after overlapping layers. Difficulty grows with n layers.

```text
Paint opaque layers in order. Each [ID,start,width] covers width consecutive cells starting at start on an infinite line. Return sorted IDs visible in at least one cell.
layers = [["B", 0, 2], ["A", 0, 3], ["C", 1, 2]]
Return only a JSON object with one key "answer".
```

Expected `{"answer": ["A", "C"]}`

### Spatial Constraint Reconstruction

`spatial_constraint_reconstruction` · Recover a unique seating order from relative offsets. Difficulty grows with n seats.

```text
Each [a,b,k] means b sits k seats right of a. No gaps. Return the list of IDs from left to right.
clues = [["C", "B", 1], ["B", "A", 1]]
Return only a JSON object with one key "answer".
```

Expected `{"answer": ["C", "B", "A"]}`

### Bayesian Update

`bayesian_update` · Update the probability of a source after repeated observations. Difficulty grows with n boxes and n − 2 draws.

```text
Pick a box uniformly once. Each box lists [red,blue] counts. Draw with replacement from it. Given observations (R red, B blue), find the probability the first box was picked. Return a reduced fraction string "numerator/denominator".
boxes = [[7, 1], [6, 4], [1, 5]]
observations = "R"
Return only a JSON object with one key "answer".
```

Expected `{"answer": "105/197"}`

### Expected Utility

`expected_utility` · Choose the action with the highest expected payoff. Difficulty grows with n actions.

```text
Each action [p,a,b] pays a with probability p percent and b otherwise. Return the 1-based action with greatest expected payoff, earliest on ties.
actions = [[29, 32, -9], [65, 43, -2], [81, 19, 0]]
Return only a JSON object with one key "answer".
```

Expected `{"answer": 2}`

### Sampling Without Replacement

`sampling_without_replacement` · Compute an exact count probability without replacement. Difficulty grows with n draws.

```text
Draw uniformly without replacement. Find the probability of exactly wanted red balls. Return a reduced fraction string "numerator/denominator".
red = 5
blue = 7
draws = 3
wanted = 1
Return only a JSON object with one key "answer".
```

Expected `{"answer": "21/44"}`

### Evidence Sufficiency

`evidence_sufficiency` · Decide whether partial evidence establishes a threshold claim. Difficulty grows with n known bits and 2–5 unknowns.

```text
Each ? is an independent unknown bit. The claim is that the number of ones reaches or exceeds threshold. Return "true", "false" or "unknown" as a string given the evidence.
bits = "10??1"
threshold = 2
Return only a JSON object with one key "answer".
```

Expected `{"answer": "true"}`

### First Incorrect Step

`first_incorrect_step` · Locate the first invalid arithmetic transition. Difficulty grows with n reported steps.

```text
Each [operation,y,reported] applies to the prior reported x or initial. Return the 1-based first incorrect step.
initial = 4
trace = [["add", 2, 6], ["subtract", 1, 5], ["add", 3, 9]]
Return only a JSON object with one key "answer".
```

Expected `{"answer": 3}`

### Answer Verification

`answer_verification` · Independently verify a proposed calculation. Difficulty grows with n operations.

```text
Apply [operation,y] to the running x from initial. Return a boolean indicating whether proposed equals the final value. Reverse subtract means y minus x.
initial = 2
operations = [["subtract", 1], ["reverse subtract", 8], ["reverse subtract", 3]]
proposed = -4
Return only a JSON object with one key "answer".
```

Expected `{"answer": true}`

### Contradiction Detection

`contradiction_detection` · Find a smallest inconsistent subset of logical statements. Difficulty grows with n propositions with extra implications.

```text
Single [A] asserts A, [!A] asserts its negation, [A,B] means A implies B. Return sorted 1-based indices of a smallest inconsistent subset, lexicographically first on ties.
statements = [["C", "B"], ["B", "C"], ["!A"], ["C", "A"], ["B"]]
Return only a JSON object with one key "answer".
```

Expected `{"answer": [2, 3, 4, 5]}`

### Minimal Missing Information

`minimal_missing_information` · Find the fewest facts needed to prove a weighted threshold. Difficulty grows with 2–5 weighted unknowns.

```text
Known ones contribute one each. Unknown bits (?) contribute their respective weights in order if one, zero otherwise. How few unknown bits, if revealed as ones, would guarantee a total at least threshold? Return an integer.
bits = "10?0?"
threshold = 6
weights = [4, 8]
Return only a JSON object with one key "answer".
```

Expected `{"answer": 1}`

### False Belief Tracking

`false_belief_tracking` · Track an absent observer's belief about an object. Difficulty grows with n moves and n observers.

```text
Everyone sees the key at initial. Each [new location,witnesses] moves it. Only witnesses update their beliefs. Return [believed location for person,actual location].
initial = "Z"
events = [["A", ["A"]], ["B", ["A", "C"]], ["C", ["A", "B"]]]
person = "C"
Return only a JSON object with one key "answer".
```

Expected `{"answer": ["B", "C"]}`

### Information Visibility

`information_visibility` · Track which messages each person received. Difficulty grows with n messages and n recipients in the pool.

```text
Everyone received initial. Each [message,recipients] sends a new message. Return all message IDs received by person in order including initial.
initial = "Z"
events = [["C", ["C", "A"]], ["A", ["A"]], ["B", ["C"]]]
person = "B"
Return only a JSON object with one key "answer".
```

Expected `{"answer": ["Z"]}`

### Novel Instruction Set

`novel_instruction_set` · Execute a freshly defined register language. Difficulty grows with n instructions and 2–4 opcodes.

```text
Each [instruction,y] updates register x from initial according to instructions. Return final integer. Reverse subtract means y minus x.
initial = 2
instructions = {"U": "multiply", "M": "reverse subtract"}
program = [["M", 1], ["U", 1], ["M", 7]]
Return only a JSON object with one key "answer".
```

Expected `{"answer": 8}`

### Few Shot Rule Transfer

`few_shot_rule_transfer` · Transfer a demonstrated symbol mapping to a longer sequence. Difficulty grows with n symbols and 2n substitutions.

```text
Apply the demonstrated substitution independently to each character of query. Return a string.
examples = [["B", "D"], ["C", "J"], ["A", "B"]]
query = "BCBBBC"
Return only a JSON object with one key "answer".
```

Expected `{"answer": "DJDDDJ"}`
