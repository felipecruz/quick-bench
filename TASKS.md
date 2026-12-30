# Task examples

Copy a prompt into a fresh chat, then open the answer below it to check the result. Each block is the exact prompt for case 0 with the default seed. The explanations are for readers only.

| Suite | What you can try |
|---|---|
| [Foundations](#foundations) | Follow rules, update state and work with numbers. |
| [Workflows](#workflow-tasks) | Resolve file requests, reconcile payments and trace software updates. |
| [Cognition](#cognition-tasks) | Infer patterns, track other people's knowledge and reason about space and probability. |

To run one example, use the [README instructions](README.md#run-your-first-test) with `--fast --tasks` followed by the name under its heading. For example, `--fast --tasks ledger_updates` runs the balance problem.

The verifier checks JSON keys, value types and array order. Whitespace between JSON fields and the order of object keys do not matter. The language task has a separate check. See [how scoring works](README.md#scores).

## Foundations

These 20 tasks test one or two rules at a time. Full runs include 12 cases per task. The language task repeats the same instruction.

### Multilingual Cycle

`multilingual_cycle`

```text
Write one meaningful sentence of exactly 12 words on one line.
Use Portuguese for the first word, German for the second and English for the third.
Repeat that three-word language pattern four times in total.
Separate words with spaces. Return only the sentence.
```

<details>
<summary>Answer and explanation</summary>

One possible sentence is

`Eu liebe coffee, ela liebt tea, mas wir enjoy nossas Pausen together.`

The sentence means “I love coffee, she loves tea, but we enjoy our breaks together.” Read it in four groups of three words. Every group should follow the same language order. The automatic check counts words and checks the line format. A person still needs to judge the language of each word and whether the sentence makes sense.

</details>

### Queue Transform

`queue_transform`

```text
How can you turn the queue [1] into [2, 2] in at most 10 calls?
push(n) adds the integer n at the left end. pop() removes the rightmost item.
You cannot pop an empty queue. Any sequence that reaches the target is valid.
Return only a JSON object with a "calls" array of strings in execution order.
Write each call without spaces, as in "push(7)" or "pop()".
```

<details>
<summary>Answer and explanation</summary>

`{"calls": ["pop()", "push(2)", "push(2)"]}`

Removing the last item leaves an empty queue. Each push adds a 2 on the left. This is one shortest solution. The verifier accepts any valid sequence of up to ten calls.

</details>

### Ledger Updates

`ledger_updates`

```text
Your account starts with a balance of 7.
Process these transactions from left to right: +3, -6, -12, -4, +11, -1.
Skip a withdrawal if it would make the balance negative. Keep the current
balance and continue with the next transaction. A balance of zero is allowed.
Return only a JSON object with "balance" (the final integer balance) and
"rejected" (an array of skipped transaction numbers in order).
Count from 1, including deposits. Use an empty array if you skipped none.
```

<details>
<summary>Answer and explanation</summary>

`{"balance": 10, "rejected": [3]}`

The balance goes from 7 to 10 to 4. Transaction 3 would take it to −8, so it stays at 4. The last three transactions bring it to 0, then 11, then 10.

</details>

### Evidence Selection

`evidence_selection`

```text
Claim: The plant that received more light grew faster.
1. Both plants were watered equally.
2. The plant that got eight hours of light per day grew 4 cm in a week.
3. The pot was painted green.
4. The plant that got two hours of light per day grew 1 cm in a week.
Which statements report the measurements you need to compare the two groups?
Include both measurements. Leave out background details about the experiment.
Return only a JSON object with the statement numbers in an array called "selected".
List the numbers in ascending order.
```

<details>
<summary>Answer and explanation</summary>

`{"selected": [2, 4]}`

Statements 2 and 4 give the weekly growth for both light levels. Equal watering helps explain the experiment, but it does not measure growth.

</details>

### Calendar Constraints

`calendar_constraints`

```text
Find the earliest available start for a 40-minute meeting.
All times are in minutes after 09:00.
Possible starts: [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110]
Busy periods: 30 to 60, 80 to 110
The meeting cannot overlap a busy period. It may end when one starts or
start when one ends. Only the start time has to appear in the list.
Return only a JSON object with "start" set to the number of minutes after 09:00.
```

<details>
<summary>Answer and explanation</summary>

`{"start": 110}`

The two gaps before the last busy period are only 30 and 20 minutes long. At minute 110 the last busy period ends, so the meeting can begin immediately.

</details>

### String Transformation

`string_transformation`

```text
Start with "dbaca". Apply these steps in order.
1. Reverse the string.
2. Move the first letter to the end.
3. Move the first letter to the end.
4. Reverse the string.
Return only a JSON object with the final string under "result".
```

<details>
<summary>Answer and explanation</summary>

`{"result": "cadba"}`

The intermediate strings are `acabd`, `cabda` and `abdac`. Reversing the last one gives `cadba`.

</details>

### Rule Precedence

`rule_precedence`

```text
The number is 25. Start with the label "base".
Check every rule in order. Each match replaces the previous label.
1. If the number is divisible by 2, use "divisible".
2. If the number is greater than 10, use "large".
3. If the number is odd, use "odd".
Return only a JSON object with the final label under "label".
```

<details>
<summary>Answer and explanation</summary>

`{"label": "odd"}`

25 is greater than 10, so it first gets the label `large`. The odd-number rule runs last and replaces it.

</details>

### State Tracking

`state_tracking`

```text
The coin starts in the red box, the key in the blue box and the map in the green box.
A box can hold several objects. Removing an object puts it outside all boxes.
You can move or swap an object even when it is outside.
1. Swap the locations of the map and the key.
2. Remove the key.
3. Remove the map.
4. Move the coin to the blue box.
5. Remove the coin.
Return only a JSON object with keys "coin", "key" and "map".
For each, give its final box ("red", "blue" or "green") or null if outside.
```

<details>
<summary>Answer and explanation</summary>

`{"coin": null, "key": null, "map": null}`

The swap changes where the map and key are, but both are removed afterward. The final step removes the coin too.

</details>

### Dependency Scheduling

`dependency_scheduling`

```text
Schedule tasks A, B, C, D and E exactly once each.
Each pair means the first task must finish before the second.
[["B", "D"], ["D", "A"], ["D", "C"], ["E", "C"]]
Whenever several tasks are ready, choose the first one alphabetically.
Return only a JSON object with the ordered array of task IDs under "order".
```

<details>
<summary>Answer and explanation</summary>

`{"order": ["B", "D", "A", "E", "C"]}`

B and E are initially available. Choosing B makes D available before E. After D, A comes first alphabetically. C still needs E.

</details>

### Minimal Repair

`minimal_repair`

```text
Flip as few bits as possible in "010100" to get exactly three 1s.
No two 1s may be adjacent. Keep all six positions. If several answers tie,
choose the one with 0 at the first position where they differ.
Return only a JSON object with the six-character string under "result".
```

<details>
<summary>Answer and explanation</summary>

`{"result": "010101"}`

The input already has two separated 1s. Flipping the last bit adds the third without putting two 1s together.

</details>

### Counterexample

`counterexample`

```text
Is every number in [15, 12, 3, 6, 3, 3] divisible by 3?
Find the position of the first number that breaks this rule, counting from 1.
Return only a JSON object with "position" set to that integer, or null if all pass.
```

<details>
<summary>Answer and explanation</summary>

`{"position": null}`

Every entry is a multiple of 3, so there is no position to report. Use the JSON value `null`.

</details>

### Information Gathering

`information_gathering`

```text
I picked one letter from the set {A, B, C, D}. You can ask one yes/no question.
1. Is the letter A or C?
2. Is the letter A?
3. Is the letter A, C or D?
For each question, consider how many letters would still be possible after
a yes and after a no. Pick the question that minimizes the larger of those two counts.
Break ties by choosing the lowest question number.
Return only a JSON object with the chosen question number under "question".
```

<details>
<summary>Answer and explanation</summary>

`{"question": 1}`

Question 1 leaves two possibilities either way. Each other question could leave three.

</details>

### Matrix Vector Multiplication

`matrix_vector_multiplication`

```text
Multiply the matrix A by the column vector v to find A × v.
A =
  [1, 0, 0]
  [0, 1, 0]
  [0, 0, 1]
v =
  [2]
  [-1]
  [4]
Return only a JSON object with "result" set to a flat array of three integers,
one per row of A, from top to bottom.
```

<details>
<summary>Answer and explanation</summary>

`{"result": [2, -1, 4]}`

Each row of this identity matrix picks out the corresponding entry of the column vector. Later cases also mix and scale the entries.

</details>

### Row Vector × Matrix 10×10

`row_vector_matrix_multiplication_10x10`

```text
Multiply the row vector v by the matrix A to find v × A.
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
Return only a JSON object with "result" set to a flat array of ten integers,
one per column of A, from left to right.
```

<details>
<summary>Answer and explanation</summary>

`{"result": [2, -1, 4, 0, 3, -2, 5, 1, -3, 6]}`

Each column has one 1 on the diagonal and zeros elsewhere, so the row vector stays unchanged. In other cases the order of multiplication matters.

</details>

### Retroactive State Correction

`retroactive_state_correction`

```text
A starts in the red box, B in the blue box and C in the green box.
A box can hold several objects. The original log reads as follows.
1. Move A to the blue box.
2. Swap the locations of A and B.
3. Move C to the red box.
Replace step 1 with this instruction: Move A to the green box.
Replay the corrected log from the start. Where is each object now?
Return only a JSON object with keys "A", "B" and "C" and lowercase box colors as values.
```

<details>
<summary>Answer and explanation</summary>

`{"A": "blue", "B": "green", "C": "red"}`

After the correction, A and C share the green box. Swapping A and B puts A in blue and B in green. The last move puts C in red.

</details>

### Final Rule Precedence

`final_rule_precedence`

```text
The number is 12. Start with the label "base".
Check the rules in order. Each match replaces the previous label.
Stop only if a rule marked [final] matches or you reach the end.
1. If the number is even, use "even".
2. If the number is greater than 10, use "large". [final]
3. If the number is divisible by 3, use "div3".
Return only a JSON object with the final label under "label".
```

<details>
<summary>Answer and explanation</summary>

`{"label": "large"}`

12 is even and greater than 10. The second match is final, so the rule about divisibility by 3 never runs.

</details>

### Minimum Counterexample

`minimum_counterexample`

```text
Consider the integers from 0 through 30, including both ends.
Find the smallest integer that meets both conditions.
1. Dividing it by 4 leaves a remainder of 2.
2. Dividing it by 3 leaves a remainder other than 2.
Return only a JSON object with "x" set to that integer or null if none exists.
```

<details>
<summary>Answer and explanation</summary>

`{"x": 6}`

The first two numbers that meet condition 1 are 2 and 6. Dividing 2 by 3 leaves 2, which rules it out. Dividing 6 by 3 leaves 0.

</details>

### Precedence Feasibility

`precedence_feasibility`

```text
Can you schedule tasks A, B, C, D and E exactly once each?
Each pair means the first task must finish before the second.
[["A", "B"], ["B", "C"], ["C", "A"]]
If several schedules work, choose the one that comes first alphabetically
when you compare them from left to right.
Return only a JSON object with "order" set to the array of task IDs
or the string "impossible" if no schedule works.
```

<details>
<summary>Answer and explanation</summary>

`{"order": "impossible"}`

A must come before B, B before C, and C before A. No placement of D or E can break that cycle.

</details>

### Conditional Shortest Route

`conditional_shortest_route`

```text
Find a route from A to F using the fewest one-way roads.
Roads: A→B, A→C, B→D, B→E, C→D, C→E, D→F, E→F, C→B, E→D
As soon as you reach B, the road D→F closes for the rest of your trip.
You may revisit places. For equally short routes, choose the first alphabetically
when you compare the stops from left to right.
Return only a JSON object with "path" set to an array of stops including both
endpoints, or null if the destination is unreachable.
```

<details>
<summary>Answer and explanation</summary>

`{"path": ["A", "B", "E", "F"]}`

Going through B closes the road from D to F. The route through B and E is still three roads long and comes before the routes through C alphabetically.

</details>

### Mode Switch String Machine

`mode_switch_string_machine`

```text
Read "ab#abba#ba" from left to right. Start in copy mode.
In copy mode, write each letter as it is. In swap mode, write b for a and a for b.
Each # switches between the two modes. Never write the # itself.
After processing the whole string, keep only letters in positions 1, 3, 5 and so on.
Return only a JSON object with the remaining string under "result".
```

<details>
<summary>Answer and explanation</summary>

`{"result": "abab"}`

The three groups of letters produce `ab`, `baab` and `ba`. Keeping positions 1, 3, 5 and 7 of `abbaabba` gives `abab`.

</details>

## Workflow tasks

Each task has three cases at each level. Case IDs 0–2 are easy, 3–5 moderate, 6–8 hard and 9–11 extreme. These labels describe how the problems grow. They have not been calibrated against model performance.

<details>
<summary>How the 12 workflows scale</summary>

| Task | Practical use | What grows | Easy | Moderate | Hard | Extreme |
|---|---|---|---:|---:|---:|---:|
| Transaction rollback | Undo a failed database update | Nesting depth | 1 | 2 | 4 | 6 |
| Late arriving events | Rebuild a ledger | Events | 5 | 10 | 20 | 40 |
| Duplicate event delivery | Process retried webhooks | Deliveries | 5 | 10 | 20 | 40 |
| Concurrent interleaving | Diagnose lost writes | Threads | 2 | 3 | 4 | 5 |
| Insufficient information | Decide when to ask for facts | People | 5 | 8 | 12 | 16 |
| Minimal text patch | Preserve untouched document text | Text fragments | 9 | 18 | 54 | 129 |
| Conflicting permissions | Evaluate file access | Users and rules each | 5 | 8 | 12 | 16 |
| Optimal errands | Plan a day with dependencies | Jobs | 5 | 8 | 12 | 16 |
| Spreadsheet propagation | Audit recalculation after edits | Cells | 4 | 8 | 16 | 32 |
| Ambiguous reference | Resolve file selection before acting | Files | 5 | 8 | 12 | 16 |
| Conditional aggregation | Reconcile orders and refunds | Orders | 5 | 10 | 20 | 40 |
| Invariant preservation | Rebalance inventory without loss | Positions | 5 | 8 | 12 | 16 |

</details>

</details>

### Transaction Rollback

`transaction_rollback`

```text
What are the final values of X and Y after these steps?
For example, X += Y adds Y to X and X -= Y subtracts Y from X.
BEGIN saves a copy of both values. COMMIT discards the most recent copy
but keeps the current values. ROLLBACK restores and removes the most recent
copy, undoing everything since that BEGIN, even changes committed inside it.

X: 2
Y: 5
Steps
  1. BEGIN
  2. X += Y
  3. COMMIT
  4. Y += X

Reply with a JSON object only.
Return the final integers under the keys "X" and "Y".
```

<details>
<summary>Answer and explanation</summary>

`{"X": 7, "Y": 12}`

Adding Y to X gives 7. The commit keeps that value, so the last step adds 7 to 5.

</details>

### Late Arriving Events

`late_arriving_events`

```text
An account starts at 100. Its updates arrived out of order.
Each row gives the effective minute, the operation and the amount.
Apply the rows from earliest to latest minute. For ties, keep the listed order.
Use + to add, - to subtract and * to multiply the running balance.

Updates in arrival order
  [1, "-", 9]
  [0, "+", 15]
  [2, "*", 2]
  [4, "+", 17]
  [3, "-", 17]

Reply with a JSON object only.
Return the final integer under "balance".
```

<details>
<summary>Answer and explanation</summary>

`{"balance": 212}`

In effective time order, the balance goes from 100 to 115, 106, 212, 195 and finally 212.

</details>

### Duplicate Event Delivery

`duplicate_event_delivery`

```text
An account starts at zero. Each row gives an event ID and a signed amount.
Add the amount the first time you see an ID. Ignore every later row with
that ID, even if the amount has changed.

Events in arrival order
  ["E1", -12]
  ["E0", 15]
  ["E2", 11]
  ["E1", -8]
  ["E0", -6]

Reply with a JSON object only.
Return the final integer under "balance" and an array of ignored row numbers
under "ignored". Number rows from 1 and list them in the order you skipped them.
```

<details>
<summary>Answer and explanation</summary>

`{"balance": 14, "ignored": [4, 5]}`

The first deliveries add −12, 15 and 11. Rows 4 and 5 repeat IDs E1 and E0, even though their amounts have changed.

</details>

### Concurrent Interleaving

`concurrent_interleaving`

```text
Several threads update a shared number X, initially 1.
Each row describes one thread as [multiplier, offset]. Each thread acts once.
First it reads X and saves its own copy. Later it writes
(multiplier × saved copy) + offset to X, even if X has changed in the meantime.
Each read or write happens in a single step. The steps can occur in any order
as long as each thread reads before it writes.

Threads
  [2, 6]
  [1, 6]

Reply with a JSON object only.
Which values can X have after all threads finish?
Return a sorted array of distinct integers, smallest first, under "values".
```

<details>
<summary>Answer and explanation</summary>

`{"values": [7, 8, 14, 20]}`

If both threads read 1, the last write leaves 7 or 8. If one finishes before the other reads, the two possible orders give 14 or 20.

</details>

### Insufficient Information

`insufficient_information`

```text
Who is older in the pair below? Everyone has a different age.
Each fact lists the older person first and the younger person second.
You can chain comparisons. Use only what follows from the facts.

Facts
  ["B", "E"]
  ["D", "A"]
  ["B", "C"]
  ["A", "C"]
Pair to compare: ["D", "E"]

Reply with a JSON object only.
Return the older person's ID under "older". If either person could be older,
use the string "Unknown".
```

<details>
<summary>Answer and explanation</summary>

`{"older": "Unknown"}`

D is older than A, who is older than C. B is older than both C and E. These chains never put D and E in a definite order.

</details>

### Minimal Text Patch

`minimal_text_patch`

```text
Edit the test string below. Change cat to dog, Cat to Dog and CAT to DOG.
Only replace whole words. Letters, digits and underscores belong to a word.
Hyphens separate words. Leave everything inside single or double quotes alone.
Keep all punctuation, quotes and spaces exactly as they are, including any
leading punctuation and repeated spaces.

. 1cat  'CAT'  "Cat cat", cat, cat-cat. cat_1, CAT Cat, scat

Reply with a JSON object only.
Return the edited line under "text". Escape double quotes as required by JSON.
```

<details>
<summary>Answer and explanation</summary>

```json
{"text": ". 1cat  'CAT'  \"Cat cat\", dog, dog-dog. cat_1, DOG Dog, scat"}
```

The hyphen separates two words, so both halves of `cat-cat` change. The quotes protect their contents. Digits, underscores and surrounding letters keep other matches inside larger words.

</details>

### Conflicting Permissions

`conflicting_permissions`

```text
Decide whether each user can open a file. Start each user at DENY.
Each rule lists [required roles, decision, final]. Check the rules in order.
A rule matches only if the user has every required role. Each match replaces
the current decision. If a matching rule has final set to true, stop for that user.

Rules
  [["staff"], "ALLOW", false]
  [["suspended"], "DENY", true]
  [["staff", "audit"], "DENY", true]
  [["lead", "owner"], "DENY", false]
  [["owner"], "ALLOW", false]
Users
  A = ["guest", "suspended", "staff", "lead"]
  B = ["lead", "guest", "suspended", "audit"]
  C = ["owner", "audit", "guest"]
  D = ["suspended"]
  E = ["staff", "owner", "suspended", "audit"]

Reply with a JSON object only.
Use each user ID as a key and "ALLOW" or "DENY" as its value.
```

<details>
<summary>Answer and explanation</summary>

`{"A": "DENY", "B": "DENY", "C": "ALLOW", "D": "DENY", "E": "DENY"}`

A, B, D and E are suspended, which triggers a final denial. C has the owner role and reaches the last rule.

</details>

### Optimal Errands

`optimal_errands`

```text
Which errands give the highest total reward within the time budget?
Each row lists [ID, minutes, reward, prerequisite IDs]. Do one errand at a time,
at most once each. Finish all prerequisites first and include their time and reward.
An empty list means the errand has no prerequisites.

Minutes available: 10
Jobs
  ["A", 1, 8, []]
  ["B", 2, 13, ["A"]]
  ["C", 2, 13, []]
  ["D", 4, 4, []]
  ["E", 5, 2, ["B", "D"]]

Reply with a JSON object only.
Return the chosen IDs in alphabetical order under "jobs" and the total reward
under "reward". For ties, compare the sorted lists from left to right and pick
the first alphabetically. If one list is a prefix of the other, pick the shorter one.
```

<details>
<summary>Answer and explanation</summary>

`{"jobs": ["A", "B", "C", "D"], "reward": 38}`

A, B, C and D take 9 minutes and earn 38. E would require A, B and D as well, bringing its minimum total time to 12 minutes.

</details>

### Spreadsheet Propagation

`spreadsheet_propagation`

```text
What will the requested spreadsheet cells contain after all the edits?
A cell contains a number or a formula that updates when its inputs change.
Apply the edits in order and recalculate after each one. An edit gives a cell ID
and either a new number or "freeze". Freezing replaces the formula with its
value at that moment. Later changes to its inputs no longer affect it.

Cells
  C1 = 2
  C2 = 3
  C3 = "C2 - C1"
  C4 = "C3 + C2"
Edits
  ["C1", 8]
  ["C3", "freeze"]
  ["C2", 7]
Requested cells: ["C2", "C3", "C4"]

Reply with a JSON object only.
For each requested cell, return its ID as a key and its final integer as the value.
```

<details>
<summary>Answer and explanation</summary>

`{"C2": 7, "C3": -5, "C4": 2}`

After C1 becomes 8, C3 equals 3 − 8. Freezing locks C3 at −5. Changing C2 to 7 then makes C4 equal 2.

</details>

### Ambiguous Reference

`ambiguous_reference`

```text
Which file does the last request identify?
Each file lists [ID, name, day, folder]. Start each request with the full file list.
Match every name, day and folder specified in that request. If "other" is true,
remove every file in the previous result from the new matches.
Earlier filters do not carry over. An empty match excludes nothing on the next step.

Files
  ["A", "report", "Tue", "home"]
  ["B", "report", "Wed", "work"]
  ["C", "notes", "Mon", "home"]
  ["D", "report", "Wed", "work"]
  ["E", "notes", "Mon", "home"]
Requests
  {"name": "report"}
  {"day": "Wed", "other": true}
  {"name": "report", "folder": "home", "other": true}

Reply with a JSON object only.
Return the final file ID under "file". If no file or more than one file matches,
use the string "Clarify".
```

<details>
<summary>Answer and explanation</summary>

`{"file": "A"}`

The first request matches A, B and D. The second excludes all three, leaving no Wednesday files. The last request therefore excludes nothing and finds A.

</details>

### Conditional Aggregation

`conditional_aggregation`

```text
How many orders were paid and never refunded, and what was their total value?
Each order lists [ID, amount]. Each payment lists [order ID, status].
Include an order once if it has a "paid" payment and no "refunded" payment,
regardless of their order. Ignore "failed" payments.

Orders
  [1, 90]
  [2, 22]
  [3, 65]
  [4, 69]
  [5, 16]
Payments
  [1, "paid"]
  [3, "paid"]
  [2, "paid"]
  [3, "failed"]
  [3, "paid"]
  [1, "failed"]
  [4, "paid"]
  [2, "paid"]
  [3, "failed"]
  [5, "failed"]

Reply with a JSON object only.
Return the number of qualifying orders under "count" and the sum of their
order amounts under "amount". Both values must be integers.
```

<details>
<summary>Answer and explanation</summary>

`{"amount": 246, "count": 4}`

Orders 1 through 4 were paid. Their amounts add to 246. Order 5 has only a failed payment. Repeat payments for orders 2 and 3 add nothing.

</details>

### Invariant Preservation

`invariant_preservation`

```text
Redistribute the items in these bins so that each bin holds at least
as many items as the bin to its left. In one move, transfer one item from
any nonempty bin to any other bin. Keep the bins in their original order.

Initial bin counts: [2, 2, 1, 3, 1]

Reply with a JSON object only.
Use the fewest moves possible. If several arrangements tie, choose the one
with the smaller count at the first position where they differ.
Return the final counts under "array" and the number of moves under "operations".
```

<details>
<summary>Answer and explanation</summary>

`{"array": [1, 1, 1, 3, 3], "operations": 2}`

Move one item from each of the first two bins to the last. One move cannot fix both drops. Among the two-move solutions, this one starts with the smallest possible counts.

</details>

## Cognition tasks

These 24 tasks use the same four levels as the workflows. For example, the grid grows from 3 × 4 to 9 × 10, and the navigation problems grow from three turns to nine. Use `--seed` to generate another set of inputs.

Each prompt asks for one JSON object. The value of `"answer"` can be a number, a string, a boolean or an array. The prompt tells you which to use.

### Hidden Transformation

`hidden_transformation`

```text
Someone rearranged the letters in each input using the same order of positions.
GZW → WZG
RJT → TJR
How would they rearrange "WQF"? Give the resulting string.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": "FQW"}`

Both examples read positions 3, 2 and 1 in that order. The same positions in WQF give FQW.

</details>

### Symbolic Operator Discovery

`symbolic_operator_discovery`

```text
For any two numbers x and y, x ★ y always means one of these four operations:
x + y, x − y, y − x or x × y. Here are two examples.
2 ★ 5 = -3
7 ★ 3 = 4
Evaluate 4 ★ 9 ★ 6 from left to right, using each result as the next left operand.
Give the final integer.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": -11}`

Both examples subtract the second number from the first. The first calculation gives 4 − 9 = −5, then −5 − 6 = −11.

</details>

### Odd One Out

`odd_one_out`

```text
All but one of these strings repeat letters in the same positions.
VCV, XTZ, FVF
Which string has a different pattern? Give the string itself.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": "XTZ"}`

VCV and FVF repeat their first letter at the end. XTZ has three distinct letters.

</details>

### Artificial Grammar

`artificial_grammar`

```text
Exactly one of these rules explains which strings are accepted.
1. One or more As followed by exactly as many Bs.
2. One or more copies of AB in a row.
3. One or more As followed by one or more Bs, with any counts.
4. Equal numbers of As and Bs, with no more Bs than As at any point.

Examples
AB → accepted
AABB → accepted
ABAB → accepted
ABB → rejected
AABABB → accepted

Strings to check
1. AABABB
2. ABABAB
3. AAABBBB
4. BBAAAB
5. AAABBB
Give an array of booleans in that order. Use true for accepted and false for rejected.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": [true, true, false, false, true]}`

Only rule 4 accepts both AABB and ABAB while rejecting ABB. The third query has an extra B, and the fourth begins with B.

</details>

### Causal Intervention

`causal_intervention`

```text
Start with 6 and update the running value in order.
1. Multiply by 2
2. Add 8
3. Multiply by 6
Replace the result of step 1 with 17.
Continue from that value with the next step. What is the final integer?
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": 150}`

The override sets the first result to 17. Adding 8 gives 25, and multiplying by 6 gives 150.

</details>

### Counterfactual Replay

`counterfactual_replay`

```text
Start with 2. Process this list from left to right: [2, 5, 4].
Before each step, check the running value. If it is even, add the next number.
If it is odd, subtract the next number instead.
What final integer would you get if you replaced item 1 in the list
with 11 before starting? Count items from 1.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": 12}`

Start at 2 and add 11 to reach 13. Since 13 is odd, subtract 5 to reach 8. Now add 4.

</details>

### Fault Localization

`fault_localization`

```text
Exactly one of these components is faulty: A, B, C.
A group test fails exactly when the faulty component is in the group.
1. A, B → failed
2. C, B → failed
Which component is faulty? Give its ID.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": "B"}`

The faulty component must belong to both failed groups. Only B does.

</details>

### Necessary vs Sufficient

`necessary_vs_sufficient`

```text
Each pair gives [condition, outcome], where 1 means true and 0 means false.
The list covers every possible case. Some pairs may repeat.
[[1, 0], [0, 0], [0, 0], [0, 0], [1, 1], [1, 1]]
The condition is necessary if the outcome cannot occur without it.
It is sufficient if it always guarantees the outcome. Which applies here?
Give one string: "necessary", "sufficient", "both" or "neither".
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": "necessary"}`

Every case with outcome 1 has condition 1. The pair [1, 0] shows that the condition alone does not guarantee the outcome.

</details>

### Mental Rotation

`mental_rotation`

```text
Rotate this grid 180 degrees clockwise. Move each letter with
its cell and keep the letter upright.
PHTE
CRST
CRIZ
Give an array of row strings from top to bottom, with no spaces between letters.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": ["ZIRC", "TSRC", "ETHP"]}`

A half turn reverses both row order and letter order within each row. The bottom row CRIZ becomes ZIRC at the top.

</details>

### Relative Navigation

`relative_navigation`

```text
Start at [0, 0] facing W. East increases x and north increases y.
Each turn is 90 degrees. Walking backward does not change the direction you face.
1. Turn right, then walk 9 steps backward.
2. Turn left, then walk 3 steps forward.
3. Turn right, then walk 4 steps backward.
Give your final position and direction as [x, y, direction].
Use "N", "E", "S" or "W" for the direction.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": [-3, -13, "N"]}`

The turns leave you facing north, west and north. Both backward walks go south, for 13 steps in total. The middle walk moves you 3 steps west.

</details>

### Object Occlusion

`object_occlusion`

```text
Lay opaque strips on a row of numbered cells in the order shown. The width
includes the starting cell. Each strip hides the cells it covers, counting rightward.
1. Strip B starts at cell 0 and covers 2 cells.
2. Strip A starts at cell 0 and covers 3 cells.
3. Strip C starts at cell 1 and covers 2 cells.
Which strips are still visible in at least one cell?
Give an array of their IDs in alphabetical order.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": ["A", "C"]}`

A covers all of B. C then hides A at cells 1 and 2, leaving A visible at cell 0.

</details>

### Spatial Constraint Reconstruction

`spatial_constraint_reconstruction`

```text
Everyone named below sits in one row with no empty seats between them.
1. B sits 1 seat to the right of C.
2. A sits 1 seat to the right of B.
Give an array of their IDs from left to right.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": ["C", "B", "A"]}`

B is immediately to the right of C, and A is immediately to the right of B.

</details>

### Bayesian Update

`bayesian_update`

```text
Choose one box at random, with each box equally likely. The boxes contain these balls.
1. 7 red and 1 blue
2. 6 red and 4 blue
3. 1 red and 5 blue
Draw one ball at a time from the chosen box, each ball equally likely.
Put it back before the next draw. Use the same box throughout.
Observed colors in order (R for red, B for blue): R
Given these observations, what is the probability you chose box 1?
Give the probability as a fraction in lowest terms, written as a string like "2/3".
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": "105/197"}`

The three boxes are equally likely at first. Their chances of drawing red are 7/8, 6/10 and 1/6. Divide 7/8 by the sum of those three probabilities to get 105/197.

</details>

### Expected Utility

`expected_utility`

```text
Which option has the highest expected score?
1. 29% chance of 32 points, otherwise -9 points.
2. 65% chance of 43 points, otherwise -2 points.
3. 81% chance of 19 points, otherwise 0 points.
Give the option number as an integer. In a tie, choose the lowest number.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": 2}`

The expected scores are 2.89, 27.25 and 15.39 points. Option 2 has the highest average payoff.

</details>

### Sampling Without Replacement

`sampling_without_replacement`

```text
A bag contains 5 red balls and 7 blue balls.
You draw 3 balls at random without putting any back.
What is the probability of drawing exactly 1 red ball?
Give the probability as a fraction in lowest terms, written as a string like "2/3".
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": "21/44"}`

There are 5 ways to choose the red ball and 21 ways to choose two of the seven blue balls. Of the 220 possible groups of three, 105 qualify. The fraction reduces to 21/44.

</details>

### Evidence Sufficiency

`evidence_sufficiency`

```text
Each ? in "10??1" can independently be 0 or 1.
Claim: The number of 1s in the completed string is at least 2.
Give the string "true" if every completion satisfies the claim, "false" if none
does, or "unknown" if it depends on the missing bits.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": "true"}`

Two 1s are already visible. Even if both missing bits are 0, the claim holds. The prompt asks for the string `"true"`.

</details>

### First Incorrect Step

`first_incorrect_step`

```text
Someone started with 4 and recorded a result after each step.
1. Add 2 → 6
2. Subtract 1 → 5
3. Add 3 → 9
Check each operation against the previous recorded value.
Give the number of the first step with an incorrect result.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": 3}`

The first two results, 6 and 5, are correct. Adding 3 to 5 gives 8, but the third step reports 9.

</details>

### Answer Verification

`answer_verification`

```text
Start with 2 and apply these operations in order.
1. Subtract 1
2. Subtract the current value from 8
3. Subtract the current value from 3
Is the final value -4?
Use true or false as the value, without quotation marks.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": true}`

The values are 2 − 1 = 1, then 8 − 1 = 7, then 3 − 7 = −4. The proposed value is correct.

</details>

### Contradiction Detection

`contradiction_detection`

```text
Each letter stands for a claim that can be true or false.
1. If C is true, then B is true.
2. If B is true, then C is true.
3. A is false.
4. If C is true, then A is true.
5. B is true.
Find the smallest group of statements that cannot all be true at once.
Give an array of their statement numbers in ascending order. If groups tie,
choose the list with the smaller number at the first difference.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": [2, 3, 4, 5]}`

Statement 5 makes B true. Statements 2 and 4 then force C and A to be true, contradicting statement 3. Removing any one of those four breaks the contradiction.

</details>

### Minimal Missing Information

`minimal_missing_information`

```text
In "10?0?", each visible 1 scores one point. A 0 scores nothing.
The missing bits (?) have these weights from left to right: [4, 8].
A missing bit scores its weight if it is 1 and zero if it is 0.
You can choose which missing bits to reveal. Suppose each chosen bit turns out
to be 1. What is the minimum number of bits you need to reveal to score at least 6,
even if every remaining bit is 0? Give the count as an integer.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": 1}`

The visible 1 gives one point. Revealing the second missing bit as 1 adds eight more, enough to reach six even if the other missing bit is 0.

</details>

### False Belief Tracking

`false_belief_tracking`

```text
Everyone saw the key in box Z. Only witnesses see each move.
Everyone else still believes the key is in the last box they saw it in.
1. The key moves to box A. Witnesses: A.
2. The key moves to box B. Witnesses: A, C.
3. The key moves to box C. Witnesses: A, B.
Where does person C think the key is, and where is it really?
Give an array of two box IDs, believed location first and actual location second.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": ["B", "C"]}`

Person C saw the key move to box B but missed the last move to box C. Their belief and the actual location differ.

</details>

### Information Visibility

`information_visibility`

```text
Everyone received message Z first. Later messages went only to the people listed.
1. Message C → recipients ["C", "A"]
2. Message A → recipients ["A"]
3. Message B → recipients ["C"]
Which messages did person B receive?
Give an array of message IDs in delivery order, including the first message.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": ["Z"]}`

Person B received the initial broadcast. The later message named B went to person C, so B received no further messages.

</details>

### Novel Instruction Set

`novel_instruction_set`

```text
A calculator starts at 2. Each instruction applies an operation to the
current value using the number after the letter.
U n → Multiply by n.
M n → Subtract the current value from n.
Run these instructions in order.
1. M 1
2. U 1
3. M 7
Give the final integer.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": 8}`

The first instruction gives 1 − 2 = −1. Multiplying by 1 leaves −1, so the last instruction gives 7 − (−1) = 8.

</details>

### Few Shot Rule Transfer

`few_shot_rule_transfer`

```text
Replace each letter in "BCBBBC" using this key.
B → D, C → J, A → B
Replace each original letter exactly once. Keep the letters in their original order.
Give the resulting string.
Return only a JSON object with one key, "answer".
```

<details>
<summary>Answer and explanation</summary>

`{"answer": "DJDDDJ"}`

Each B becomes D and each C becomes J. The six letters translate to D, J, D, D, D, J.

</details>
