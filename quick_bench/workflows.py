"""Small workflow problems. Three fixed variants per difficulty tier."""
from functools import lru_cache
import json
import random
import re
import string

LEVELS = ("easy", "moderate", "hard", "extreme")
DESCRIPTIONS = {
    "transaction_rollback": "Recover state after nested commits and rollbacks.",
    "late_arriving_events": "Replay out-of-order account events by effective time.",
    "duplicate_event_delivery": "Ignore repeated event IDs, including conflicting payloads.",
    "concurrent_interleaving": "Find all possible results of racing updates.",
    "insufficient_information": "Distinguish provable comparisons from missing information.",
    "minimal_text_patch": "Edit standalone words while preserving quotes and spacing.",
    "conflicting_permissions": "Resolve ordered access rules and final denials.",
    "optimal_errands": "Maximize reward within a time budget and prerequisites.",
    "spreadsheet_propagation": "Recalculate dependent cells across edits and freezes.",
    "ambiguous_reference": "Resolve corrected file requests or ask for clarification.",
    "conditional_aggregation": "Aggregate distinct paid orders excluding refunds.",
    "invariant_preservation": "Sort by minimal unit transfers while conserving the total.",
}
TASK_NAMES = tuple(DESCRIPTIONS)
RULES = {
    "transaction_rollback": """What are the final values of X and Y after these steps?
For example, X += Y adds Y to X and X -= Y subtracts Y from X.
BEGIN saves a copy of both values. COMMIT discards the most recent copy
but keeps the current values. ROLLBACK restores and removes the most recent
copy, undoing everything since that BEGIN, even changes committed inside it.

Return the final integers under the keys "X" and "Y".""",

    "late_arriving_events": """An account starts at 100. Its updates arrived out of order.
Each row gives the effective minute, the operation and the amount.
Apply the rows from earliest to latest minute. For ties, keep the listed order.
Use + to add, - to subtract and * to multiply the running balance.

Return the final integer under "balance".""",

    "duplicate_event_delivery": """An account starts at zero. Each row gives an event ID and a signed amount.
Add the amount the first time you see an ID. Ignore every later row with
that ID, even if the amount has changed.

Return the final integer under "balance" and an array of ignored row numbers
under "ignored". Number rows from 1 and list them in the order you skipped them.""",

    "concurrent_interleaving": """Several threads update a shared number X, initially 1.
Each row describes one thread as [multiplier, offset]. Each thread acts once.
First it reads X and saves its own copy. Later it writes
(multiplier × saved copy) + offset to X, even if X has changed in the meantime.
Each read or write happens in a single step. The steps can occur in any order
as long as each thread reads before it writes.

Which values can X have after all threads finish?
Return a sorted array of distinct integers, smallest first, under "values".""",

    "insufficient_information": """Who is older in the pair below? Everyone has a different age.
Each fact lists the older person first and the younger person second.
You can chain comparisons. Use only what follows from the facts.

Return the older person's ID under "older". If either person could be older,
use the string "Unknown".""",

    "minimal_text_patch": """Edit the test string below. Change cat to dog, Cat to Dog and CAT to DOG.
Only replace whole words. Letters, digits and underscores belong to a word.
Hyphens separate words. Leave everything inside single or double quotes alone.
Keep all punctuation, quotes and spaces exactly as they are, including any
leading punctuation and repeated spaces.

Return the edited line under "text". Escape double quotes as required by JSON.""",

    "conflicting_permissions": """Decide whether each user can open a file. Start each user at DENY.
Each rule lists [required roles, decision, final]. Check the rules in order.
A rule matches only if the user has every required role. Each match replaces
the current decision. If a matching rule has final set to true, stop for that user.

Use each user ID as a key and "ALLOW" or "DENY" as its value.""",

    "optimal_errands": """Which errands give the highest total reward within the time budget?
Each row lists [ID, minutes, reward, prerequisite IDs]. Do one errand at a time,
at most once each. Finish all prerequisites first and include their time and reward.
An empty list means the errand has no prerequisites.

Return the chosen IDs in alphabetical order under "jobs" and the total reward
under "reward". For ties, compare the sorted lists from left to right and pick
the first alphabetically. If one list is a prefix of the other, pick the shorter one.""",

    "spreadsheet_propagation": """What will the requested spreadsheet cells contain after all the edits?
A cell contains a number or a formula that updates when its inputs change.
Apply the edits in order and recalculate after each one. An edit gives a cell ID
and either a new number or "freeze". Freezing replaces the formula with its
value at that moment. Later changes to its inputs no longer affect it.

For each requested cell, return its ID as a key and its final integer as the value.""",

    "ambiguous_reference": """Which file does the last request identify?
Each file lists [ID, name, day, folder]. Start each request with the full file list.
Match every name, day and folder specified in that request. If "other" is true,
remove every file in the previous result from the new matches.
Earlier filters do not carry over. An empty match excludes nothing on the next step.

Return the final file ID under "file". If no file or more than one file matches,
use the string "Clarify".""",

    "conditional_aggregation": """How many orders were paid and never refunded, and what was their total value?
Each order lists [ID, amount]. Each payment lists [order ID, status].
Include an order once if it has a "paid" payment and no "refunded" payment,
regardless of their order. Ignore "failed" payments.

Return the number of qualifying orders under "count" and the sum of their
order amounts under "amount". Both values must be integers.""",

    "invariant_preservation": """Redistribute the items in these bins so that each bin holds at least
as many items as the bin to its left. In one move, transfer one item from
any nonempty bin to any other bin. Keep the bins in their original order.

Use the fewest moves possible. If several arrangements tie, choose the one
with the smaller count at the first position where they differ.
Return the final counts under "array" and the number of moves under "operations".""",
}


def make_case(task, index):
    level, variant = divmod(index, 3)
    rng = random.Random(f"workflow-v1/{task}/{index}")
    pick = rng.choice
    size = (5, 8, 12, 16)[level]
    ids = string.ascii_uppercase[:size]
    if task == "transaction_rollback":
        steps = []
        depth = (1, 2, 4, 6)[level]
        for i in range(depth):
            steps.extend(["BEGIN", pick(["X += Y", "Y += X", "X -= Y", "Y -= X"])])
        for i in range(depth):
            commit = (i + variant) % 3 != 1
            steps.extend(["COMMIT" if commit else "ROLLBACK", pick(["Y += X", "X -= Y"])])
        data = {"X": 2 + variant, "Y": 5 + level, "steps": steps}
    elif task in ("late_arriving_events", "duplicate_event_delivery"):
        n = (5, 10, 20, 40)[level]
        if task == "late_arriving_events":
            data = [[i // 2 if level else i, "*" if i % 4 == 2 else pick("+-"),
                     2 if i % 4 == 2 else rng.randint(1, 22)] for i in range(n)]
        else:
            data = [[f"E{i % (2*n//3)}", rng.randint(-20, 20)] for i in range(n)]
        rng.shuffle(data)
    elif task == "concurrent_interleaving":
        data = [[pick([1, 2, 3]), rng.randint(1, 8)] for _ in range(level + 2)]
    elif task == "insufficient_information":
        people = rng.sample(ids, size)
        split = size // 2
        facts = [[p, q] for i, (p, q) in enumerate(zip(people, people[1:]))
                 if i != split - 1]
        facts.append([people[0], people[-1]])
        rng.shuffle(facts)
        query = [[people[1], people[split]], [people[0], people[split-1]],
                 [people[-1], people[split]]][variant]
        rng.shuffle(query)
        data = {"facts": facts, "query": query}
    elif task == "minimal_text_patch":
        tokens = ['"Cat cat"', "'CAT'", "cat-cat", "cat_1", "scat", "Cat", "CAT", "cat", "1cat"]
        words = rng.sample(tokens, len(tokens))
        words.extend(rng.choices(tokens, k=(0, 9, 45, 120)[level]))
        data = "".join(pick([" ", "  ", ", ", ". "]) + word for word in words).strip()
    elif task == "conflicting_permissions":
        roles = ["staff", "owner", "guest", "lead", "suspended", "audit"]
        rules = [[["staff"], "ALLOW", False], [["suspended"], "DENY", True]]
        rules.extend([rng.sample(roles[:4] + ["audit"], pick([1, 2])),
                      pick(["ALLOW", "DENY"]), rng.random() < .2] for _ in range(size - 3))
        rules.append([["owner"], "ALLOW", False])
        data = {"rules": rules, "users": {k: rng.sample(roles, rng.randint(1, 4)) for k in ids}}
    elif task == "optimal_errands":
        jobs = [[k, rng.randint(1, 6), rng.randint(2, 14),
                 rng.sample(ids[:i], min(i, pick([0, 0, 1, 2])))] for i, k in enumerate(ids)]
        data = {"budget": 2 * size, "jobs": jobs}
    elif task == "spreadsheet_propagation":
        names = [f"C{i+1}" for i in range(4 << level)]
        cells = {"C1": 2 + variant, "C2": 3}
        for i in range(2, len(names)):
            cells[names[i]] = f"{names[i-1]} {pick('+-')} {pick(names[:i-1])}"
        edits = []
        for i in range(level + 1):
            edits.extend([["C1", rng.randint(6, 12)], [names[2 + 3*i], "freeze"],
                          ["C2", 7 + i]])
        data = {"cells": cells, "edits": edits, "requested": names[-3:]}
    elif task == "ambiguous_reference":
        files = [[k, pick(["report", "notes"]), pick(["Mon", "Tue", "Wed"]),
                  pick(["work", "home"])] for k in ids]
        requests = [{"name": "report"}]
        for _ in range(level + 1):
            requests.append({"day": pick(["Mon", "Tue", "Wed"]), "other": True})
        # Choose a final filter with a controlled mix of ambiguous and unique answers.
        candidates = []
        for name in ("notes", "report"):
            for folder in ("home", "work"):
                for day in (None, "Mon", "Tue", "Wed"):
                    last = {"name": name, "folder": folder, "other": True}
                    if day:
                        last["day"] = day
                    trial = {"files": files, "requests": requests + [last]}
                    unclear = reference(task, {"input": trial})["file"] == "Clarify"
                    if unclear == (index % 2 == 1):
                        candidates.append(last)
        requests.append(pick(candidates))
        data = {"files": files, "requests": requests}
    elif task == "conditional_aggregation":
        orders = [[i+1, rng.randint(5, 99)] for i in range((5, 10, 20, 40)[level])]
        payments = [[i, pick(["paid", "paid", "failed", "refunded"])]
                    for i, _ in orders for _ in range(rng.randint(1, 4))]
        rng.shuffle(payments)
        data = {"orders": orders, "payments": payments}
    elif task == "invariant_preservation":
        data = [rng.randrange(7) for _ in ids]
    else:
        raise ValueError(task)
    return {"id": index, "difficulty": LEVELS[level], "input": data}


def prompt(task, case):
    data = case["input"]
    labels = {
        "late_arriving_events": "Updates in arrival order",
        "duplicate_event_delivery": "Events in arrival order",
        "concurrent_interleaving": "Threads",
        "invariant_preservation": "Initial bin counts",
        "budget": "Minutes available",
        "query": "Pair to compare",
        "requested": "Requested cells",
    }

    def field(name, value):
        label = labels.get(name, name.capitalize() if len(name) > 1 else name)
        if name == "steps":
            lines = [f"  {i}. {step}" for i, step in enumerate(value, 1)]
        elif isinstance(value, dict):
            lines = [f"  {k} = {json.dumps(v)}" for k, v in value.items()]
        elif isinstance(value, list) and isinstance(value[0], (list, dict)):
            lines = [f"  {json.dumps(row)}" for row in value]
        else:
            return f"{label}: {json.dumps(value)}"
        return label + "\n" + "\n".join(lines)

    if isinstance(data, dict):
        body = "\n".join(field(k, v) for k, v in data.items())
    elif isinstance(data, str):
        body = data
    else:
        body = field(task, data)
    rules, answer = RULES[task].split("\n\n")
    return f"{rules}\n\n{body}\n\nReply with a JSON object only.\n{answer}"


def _outcomes(threads):
    # A thread is unread, holding a snapshot, or finished.
    @lru_cache(None)
    def visit(x, states):
        if all(s == -1 for s in states):
            return {x}
        values = set()
        for i, t in enumerate(states):
            if t == -1:
                continue
            m, b = threads[i]
            new = states[:i] + (x if t is None else -1,) + states[i+1:]
            values.update(visit(x if t is None else m*t+b, new))
        return values
    return sorted(visit(1, (None,) * len(threads)))


def _repair(values):
    # Each deficit needs one transfer. Equal totals guarantee enough surplus.
    @lru_cache(None)
    def solve(i, low, remaining):
        if i == len(values)-1:
            return max(0, remaining-values[i]), (remaining,)
        choices = []
        for v in range(low, remaining // (len(values)-i) + 1):
            cost, tail = solve(i+1, v, remaining-v)
            choices.append((cost + max(0, v-values[i]), (v,) + tail))
        return min(choices)
    cost, array = solve(0, 0, sum(values))
    return {"array": list(array), "operations": cost}


def reference(task, case):
    d = case["input"]
    if task == "transaction_rollback":
        state = {k: d[k] for k in "XY"}
        stack = []
        for step in d["steps"]:
            if step == "BEGIN":
                stack.append(state.copy())
            elif step == "ROLLBACK":
                state = stack.pop()
            elif step == "COMMIT":
                stack.pop()
            else:
                a, op, b = step.split()
                state[a] += state[b] if op == "+=" else -state[b]
        return state
    if task == "late_arriving_events":
        total = 100
        for _, op, n in sorted(d, key=lambda row: row[0]):
            total = {"+": total+n, "-": total-n, "*": total*n}[op]
        return {"balance": total}
    if task == "duplicate_event_delivery":
        seen, ignored, total = set(), [], 0
        for i, (key, value) in enumerate(d, 1):
            if key in seen:
                ignored.append(i)
            else:
                seen.add(key)
                total += value
        return {"balance": total, "ignored": ignored}
    if task == "concurrent_interleaving":
        return {"values": _outcomes(d)}
    if task == "insufficient_information":
        a, b = d["query"]
        for start, end in [(a, b), (b, a)]:
            reach = {start}
            for _ in d["facts"]:
                reach.update(y for x, y in d["facts"] if x in reach)
            if end in reach:
                return {"older": start}
        return {"older": "Unknown"}
    if task == "minimal_text_patch":
        mapping = {"cat": "dog", "Cat": "Dog", "CAT": "DOG"}
        pattern = r'''"[^"]*"|'[^']*'|\b(?:cat|Cat|CAT)\b'''
        return {"text": re.sub(pattern, lambda m: mapping.get(m[0], m[0]), d)}
    if task == "conflicting_permissions":
        result = {}
        for user, roles in d["users"].items():
            result[user] = "DENY"
            for required, decision, final in d["rules"]:
                if set(required).issubset(roles):
                    result[user] = decision
                    if final:
                        break
        return result
    if task == "optimal_errands":
        # Generated jobs are in topological and alphabetical order.
        def search(i, left, chosen, reward):
            if i == len(d["jobs"]):
                return -reward, chosen
            name, duration, gain, needs = d["jobs"][i]
            best = search(i+1, left, chosen, reward)
            if duration <= left and set(needs).issubset(chosen):
                best = min(best, search(i+1, left-duration, chosen+[name], reward+gain))
            return best
        cost, jobs = search(0, d["budget"], [], 0)
        return {"jobs": jobs, "reward": -cost}
    if task == "spreadsheet_propagation":
        cells = d["cells"].copy()
        def calculate():
            values = {}
            for key, formula in cells.items():
                if isinstance(formula, int):
                    values[key] = formula
                else:
                    a, op, b = formula.split()
                    values[key] = values[a] + (values[b] if op == "+" else -values[b])
            return values
        for key, value in d["edits"]:
            cells[key] = calculate()[key] if value == "freeze" else value
        values = calculate()
        return {key: values[key] for key in d["requested"]}
    if task == "ambiguous_reference":
        previous = set()
        for req in d["requests"]:
            previous = {row[0] for row in d["files"]
                        if not (req.get("other") and row[0] in previous)
                        and all(req.get(k, v) == v for k, v in zip(("name","day","folder"), row[1:]))}
        return {"file": next(iter(previous)) if len(previous) == 1 else "Clarify"}
    if task == "conditional_aggregation":
        paid = {k for k, s in d["payments"] if s == "paid"}
        paid -= {k for k, s in d["payments"] if s == "refunded"}
        return {"amount": sum(n for k, n in d["orders"] if k in paid), "count": len(paid)}
    return _repair(d)
