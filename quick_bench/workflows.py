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
    "transaction_rollback": """Start with the given X and Y. BEGIN saves a snapshot.
COMMIT discards the latest snapshot, keeping current values.
ROLLBACK restores and removes the latest snapshot, undoing nested commits too.
Execute in order. Return integer keys X and Y with their final values.""",
    "late_arriving_events": """Start at balance 100. Rows in receipt order are [effective minute, operator, operand].
Apply arithmetic in ascending effective minute, breaking ties by receipt order.
Return the integer under "balance".""",
    "duplicate_event_delivery": """Start at balance 0. Rows are [event ID, signed amount].
Apply only the first occurrence of each ID, even if later amounts differ.
Return integer "balance" and "ignored" listing skipped row numbers in order (1-based).""",
    "concurrent_interleaving": """Shared X starts at 1. Each [multiplier, offset] describes a separate thread.
Each thread first reads X into its own local t, then writes X = multiplier*t + offset.
Read and write are separate atomic steps. Any interleaving preserving each thread's order is legal.
Return all distinct final X values sorted ascending under "values".""",
    "insufficient_information": """Each pair [a,b] means a is older than b. Ages are distinct.
Using only these facts and transitivity, which of the two queried people is older?
Return their ID or "Unknown" if undetermined under "older".""",
    "minimal_text_patch": """Replace standalone cat, Cat, CAT with dog, Dog, DOG respectively.
Letters, digits and underscore are word characters. Hyphens are separators.
Skip text in matching single or double quotes. Quotes never nest.
Preserve every other character including spaces. Return the string under "text".""",
    "conflicting_permissions": """Each user has a list of roles. Start each user at DENY.
Rules are [required roles, decision, final]. Match if ALL required roles are present.
Apply in order, replacing the decision on each match. Stop for that user on a final match.
Return a mapping from every user ID to "ALLOW" or "DENY".""",
    "optimal_errands": """Jobs are [ID, duration, reward, prerequisite IDs].
Choose each job at most once. Include all prerequisites. Run sequentially within budget.
Maximize total reward, breaking ties by lexicographically smallest sorted ID list
(shorter prefix first). Return sorted IDs under "jobs" and total under "reward".""",
    "spreadsheet_propagation": """Cells contain integers or live formulas. Recalculate after each edit.
Each edit [cell, integer] replaces its contents. [cell, "freeze"] replaces its formula
with its current numeric value. Return a mapping of the requested cells to final integers.""",
    "ambiguous_reference": """Files are [ID, name, day, folder]. Each successive request replaces the previous
filter entirely. Match all specified attributes. If other=true exclude ALL candidates
from the immediately preceding step. No file is deleted.
Return the final unique ID under "file", or "Clarify" if zero or multiple candidates remain.""",
    "conditional_aggregation": """Orders are [ID, amount]. Payments are [order ID, status].
Count an order once if it has at least one paid and no refunded payment.
Ignore failed payments. Return integer keys "amount" (sum) and "count".""",
    "invariant_preservation": """Transfer one unit between any two positions per operation.
Keep all entries nonnegative integers. Make the array nondecreasing with the fewest
operations, conserving its sum. Break ties by lexicographically smallest final array.
Return "array" and the minimum integer "operations".""",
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
    if isinstance(data, dict):
        body = "\n".join(f"{key} = {json.dumps(value)}" for key, value in data.items())
    else:
        body = json.dumps(data)
    return f"{RULES[task]}\n{body}\nReturn only a JSON object."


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
