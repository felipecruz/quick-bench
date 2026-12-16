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
