"""Reproducible reasoning cases. Only the public problem is passed to the solver."""

import itertools
import json
import random
from fractions import Fraction
from functools import reduce
from math import comb
from string import ascii_uppercase as ABC

from .workflows import LEVELS

DESCRIPTIONS = {
    "hidden_transformation": "Infer a positional permutation and apply it to a new string.",
    "symbolic_operator_discovery": "Infer a binary operator from examples and fold left.",
    "odd_one_out": "Identify the only word with a different repeated-letter pattern.",
    "artificial_grammar": "Infer which grammar accepts unseen strings.",
    "causal_intervention": "Propagate a forced value through a chain of equations.",
    "counterfactual_replay": "Recompute a conditional history after changing one event.",
    "fault_localization": "Isolate a faulty component from pass and fail observations.",
    "necessary_vs_sufficient": "Classify a proposed condition across possible worlds.",
    "mental_rotation": "Rotate a rectangular character grid.",
    "relative_navigation": "Track position and orientation after relative movements.",
    "object_occlusion": "Infer which objects remain visible after overlapping layers.",
    "spatial_constraint_reconstruction": "Recover a unique seating order from relative offsets.",
    "bayesian_update": "Update the probability of a source after repeated observations.",
    "expected_utility": "Choose the action with the highest expected payoff.",
    "sampling_without_replacement": "Compute an exact count probability without replacement.",
    "evidence_sufficiency": "Decide whether partial evidence establishes a threshold claim.",
    "first_incorrect_step": "Locate the first invalid arithmetic transition.",
    "answer_verification": "Independently verify a proposed calculation.",
    "contradiction_detection": "Find a smallest inconsistent subset of logical statements.",
    "minimal_missing_information": "Find the fewest facts needed to prove a weighted threshold.",
    "false_belief_tracking": "Track an absent observer's belief about an object.",
    "information_visibility": "Track which messages each person received.",
    "novel_instruction_set": "Execute a freshly defined register language.",
    "few_shot_rule_transfer": "Transfer a demonstrated symbol mapping to a longer sequence.",
}
TASK_NAMES = tuple(DESCRIPTIONS)
OPS = {
    "add": lambda x, y: x + y,
    "subtract": lambda x, y: x - y,
    "multiply": lambda x, y: x * y,
    "reverse subtract": lambda x, y: y - x,
}
GRAMMARS = (
    "equal blocks A^n B^n",
    "alternating (AB)^n",
    "any A^n B^m",
    "balanced parentheses with A=open, B=close",
)


def accepts(k, s):
    n = s.count("A")
    if k == 0:
        return s == "A" * n + "B" * n
    if k == 1:
        return s == "AB" * n
    if k == 2:
        return s == "".join(sorted(s))
    return n * 2 == len(s) and all(s[:i].count("A") * 2 >= i for i in range(len(s)))


def apply_steps(x, steps):
    for op, v in steps:
        x = OPS[op](x, v)
    return x


def make_case(task, index, seed=0):
    level, v = divmod(index, 3)
    r = random.Random(f"cognition/1/{seed}/{task}/{index}")
    n = (3, 5, 7, 9)[level]
    ids = list(ABC[:n])
    r.shuffle(ids)
    numbers = lambda: [r.randint(1, 9) for _ in range(n)]

    def word(k):
        return "".join(r.sample(ABC, k))

    def steps():
        return [[r.choice(list(OPS)), i] for i in numbers()]

    if task == "hidden_transformation":
        order = r.sample(range(n), n)
        if order == list(range(n)):
            order.reverse()
        examples = [word(n) for _ in range(2)]
        d = {
            "examples": [[s, "".join(s[i] for i in order)] for s in examples],
            "query": word(n),
        }
        rule = "Each output permutes input positions the same way. Transform query."
    elif task == "symbolic_operator_discovery":
        op = r.choice(list(OPS.values()))
        d = {"examples": [[2, 5, op(2, 5)], [7, 3, op(7, 3)]], "values": numbers()}
        rule = "Each [x,y,z] uses the same z=x+y, x-y, y-x or x*y. Combine values left to right."
    elif task == "odd_one_out":
        words = [
            first + "".join(r.sample(ABC.replace(first, ""), n - 1))
            for first in r.sample(ABC, n)
        ]
        b = r.randrange(1, n)
        a = r.randrange(b)
        for i, s in enumerate(words):
            if i != v + level:
                words[i] = s[:b] + s[a] + s[b + 1 :]
        r.shuffle(words)
        d = {"words": words}
        rule = "Which word differs in its pattern of equal character positions? Return the word."
    elif task == "artificial_grammar":
        k = r.randrange(4)
        samples = ["AB", "AABB", "ABAB", "ABB", "AABABB"]
        queries = [
            "AB" * n,
            "A" * n + "B" * n,
            "A" * n + "B" * (n + 1),
            "A" * (n - 1) + "BA" + "B" * (n - 1),
        ]
        queries += ["".join(r.sample("AB" * n, 2 * n)) for _ in range(level + 1)]
        r.shuffle(queries)
        d = {
            "choices": list(GRAMMARS),
            "examples": [[s, accepts(k, s)] for s in samples],
            "queries": queries,
        }
        rule = "Exactly one grammar fits the examples (n,m positive). Return booleans for queries in order."
    elif task == "causal_intervention":
        d = {
            "initial": r.randint(1, 8),
            "equations": steps(),
            "force_step": r.randint(1, 2),
            "force_value": r.randint(10, 18),
        }
        rule = "Each equation [operation,y] takes the preceding value as x. Replace the indicated 1-based output with force_value. Return the final integer."
    elif task == "counterfactual_replay":
        d = {
            "initial": r.randint(1, 7),
            "events": numbers(),
            "replace_step": v + 1,
            "replacement": r.randint(10, 20),
        }
        rule = "Replace the indicated 1-based event with replacement. Replay from initial. For each event e, add e if the current value is even, otherwise subtract e. Return final integer."
    elif task == "fault_localization":
        bad = r.choice(ids)
        tests = []
        for bit in range(n.bit_length()):
            group = [x for i, x in enumerate(ids, 1) if i >> bit & 1]
            tests.append([group, bad in group])
        r.shuffle(tests)
        d = {"components": sorted(ids), "tests": tests}
        rule = "Exactly one component is broken. Each [group,failed] is true iff the group contains it. Return its ID."
    elif task == "necessary_vs_sufficient":
        worlds = [[1, 1], [0, 0]] + [r.choice([[0, 0], [1, 1]]) for _ in range(n)]
        worlds += [[[1, 0]], [[0, 1]], [[1, 0], [0, 1]], []][(v + level) % 4]
        r.shuffle(worlds)
        d = {"worlds": worlds}
        rule = 'All possible [condition,outcome] pairs are listed (1=true). Classify condition for outcome as "necessary", "sufficient", "both" or "neither".'
    elif task == "mental_rotation":
        d = {
            "grid": [word(n + 1) for _ in ids],
            "clockwise_degrees": r.choice([90, 180, 270]),
        }
        rule = "Rotate the grid clockwise as specified. Return an array of row strings, top to bottom."
    elif task == "relative_navigation":
        d = {
            "facing": r.choice("NESW"),
            "moves": [[r.choice("LR"), r.choice([-1, 1]) * k] for k in numbers()],
        }
        rule = "Start at [0,0], N increases y, E increases x. Each move turns 90 degrees L or R then moves signed steps forward. Return [x,y,facing] using N,E,S,W."
    elif task == "object_occlusion":
        d = {"layers": [[i, r.randrange(n), r.randint(1, n)] for i in ids]}
        rule = "Paint opaque layers in order. Each [ID,start,width] covers width consecutive cells starting at start on an infinite line. Return sorted IDs visible in at least one cell."
    elif task == "spatial_constraint_reconstruction":
        clues = [[ids[i], ids[j], j - i] for j in range(1, n) for i in [r.randrange(j)]]
        r.shuffle(clues)
        d = {"clues": clues}
        rule = "Each [a,b,k] means b sits k seats right of a. No gaps. Return the list of IDs from left to right."
    elif task == "bayesian_update":
        d = {
            "boxes": [[a, b] for a, b in zip(numbers(), numbers())],
            "observations": "".join(r.choices("RB", k=n - 2)),
        }
        rule = "Pick a box uniformly once. Each box lists [red,blue] counts. Draw with replacement from it. Given observations (R red, B blue), find the probability the first box was picked."
    elif task == "expected_utility":
        d = {
            "actions": [
                [r.randint(1, 99), r.randint(10, 50), -r.randint(0, 10)] for _ in ids
            ]
        }
        rule = "Each action [p,a,b] pays a with probability p percent and b otherwise. Return the 1-based action with greatest expected payoff, earliest on ties."
    elif task == "sampling_without_replacement":
        d = {
            "red": n + r.randint(0, 6),
            "blue": n + r.randint(0, 6),
            "draws": n,
            "wanted": r.randint(1, n - 1),
        }
        rule = "Draw uniformly without replacement. Find the probability of exactly wanted red balls."
    elif task in ("evidence_sufficiency", "minimal_missing_information"):
        bits = [r.choice("01") for _ in ids] + ["?"] * (level + 2)
        r.shuffle(bits)
        low = bits.count("1")
        threshold = [low, low + bits.count("?") + 1, low + 1][(level + v) % 3]

        d = {"bits": "".join(bits), "threshold": threshold}
        rule = "Each ? is an independent unknown bit. The claim is that the number of ones reaches or exceeds threshold. "
        if task == "minimal_missing_information":
            weights = [r.randint(1, 9) for _ in range(bits.count("?"))]
            d.update(weights=weights, threshold=low + r.randint(1, sum(weights)))
            rule = "Known ones contribute one each. Unknown bits (?) contribute their respective weights in order if one, zero otherwise. How few unknown bits, if revealed as ones, would guarantee a total at least threshold? Return an integer."
        else:
            rule += (
                'Return "true", "false" or "unknown" as a string given the evidence.'
            )
    elif task in ("first_incorrect_step", "answer_verification"):
        start = r.randint(1, 8)
        ops = steps()
        if task == "first_incorrect_step":
            bad = r.randrange(n)
            x = start
            trace = []
            for i, (op, k) in enumerate(ops):
                x = OPS[op](x, k) + (i == bad)
                trace.append([op, k, x])
            d = {"initial": start, "trace": trace}
            rule = "Each [operation,y,reported] applies to the prior reported x or initial. Return the 1-based first incorrect step."
        else:
            d = {
                "initial": start,
                "operations": ops,
                "proposed": apply_steps(start, ops) + (1 if index % 2 else 0),
            }
            rule = "Apply [operation,y] to the running x from initial. Return a boolean indicating whether proposed equals the final value."
    elif task == "contradiction_detection":
        clauses = (
            [[ids[0]]]
            + [[a, b] for a, b in itertools.pairwise(ids)]
            + [["!" + ids[-1]]]
        )
        clauses.extend([[ids[i], ids[i - 1]] for i in range(1, n, 2)])
        r.shuffle(clauses)
        d = {"statements": clauses}
        rule = "Single [A] asserts A, [!A] asserts its negation, [A,B] means A implies B. Return sorted 1-based indices of a smallest inconsistent subset, lexicographically first on ties."
    elif task in ("false_belief_tracking", "information_visibility"):
        d = {
            "initial": "Z",
            "events": [[x, r.sample(ids, r.randint(1, n - 1))] for x in ids],
            "person": r.choice(ids),
        }
        if task == "false_belief_tracking":
            d["person"] = r.choice(sorted(set(ids) - set(d["events"][-1][1])))
            rule = "Everyone sees the key at initial. Each [new location,witnesses] moves it. Only witnesses update their beliefs. Return [believed location for person,actual location]."
        else:
            rule = "Everyone received initial. Each [message,recipients] sends a new message. Return all message IDs received by person in order including initial."
    elif task == "novel_instruction_set":
        codes = r.sample(list(ABC), min(4, level + 2))
        d = {
            "initial": r.randint(1, 9),
            "instructions": dict(zip(codes, r.sample(list(OPS), len(codes)))),
            "program": [[r.choice(codes), k] for k in numbers()],
        }
        rule = "Each [instruction,y] updates register x from initial according to instructions. Return final integer."
    elif task == "few_shot_rule_transfer":
        mapping = dict(zip(ids, r.sample(list(ABC), n)))
        d = {
            "examples": [[x, mapping[x]] for x in ids],
            "query": "".join(r.choices(ids, k=2 * n)),
        }
        rule = "Apply the demonstrated substitution independently to each character of query. Return a string."
    else:
        raise ValueError(task)
    if task in ("sampling_without_replacement", "bayesian_update"):
        rule += ' Return a reduced fraction string "numerator/denominator".'
    if "reverse subtract" in str(d):
        rule += " Reverse subtract means y minus x."
    return {
        "id": index,
        "difficulty": LEVELS[level],
        "seed": seed,
        "rule": rule,
        "input": d,
    }


def prompt(task, case):
    lines = [case["rule"]] + [
        f"{k} = {json.dumps(v)}" for k, v in case["input"].items()
    ]
    return "\n".join(lines + ['Return only a JSON object with one key "answer".'])


def reference(task, case):
    d = case["input"]
    if task == "hidden_transformation":
        x, y = d["examples"][0]
        a = "".join(d["query"][x.index(c)] for c in y)
    elif task == "symbolic_operator_discovery":
        (op,) = [
            f for f in OPS.values() if all(f(x, y) == z for x, y, z in d["examples"])
        ]
        a = reduce(op, d["values"])
    elif task == "odd_one_out":
        patterns = {s: tuple(map(s.index, s)) for s in d["words"]}
        (a,) = [s for s, p in patterns.items() if list(patterns.values()).count(p) == 1]
    elif task == "artificial_grammar":
        (k,) = [
            i for i in range(4) if all(accepts(i, s) == b for s, b in d["examples"])
        ]
        a = [accepts(k, s) for s in d["queries"]]
    elif task == "causal_intervention":
        a = apply_steps(d["force_value"], d["equations"][d["force_step"] :])
    elif task == "counterfactual_replay":
        a = d["initial"]
        for i, e in enumerate(d["events"], 1):
            if i == d["replace_step"]:
                e = d["replacement"]
            a += e if a % 2 == 0 else -e
    elif task == "fault_localization":
        (a,) = [
            x
            for x in d["components"]
            if all((x in group) == failed for group, failed in d["tests"])
        ]
    elif task == "necessary_vs_sufficient":
        worlds = d["worlds"]
        a = (("neither", "sufficient"), ("necessary", "both"))[[0, 1] not in worlds][
            [1, 0] not in worlds
        ]
    elif task == "mental_rotation":
        a = d["grid"]
        for _ in range(d["clockwise_degrees"] // 90):
            a = ["".join(row) for row in zip(*a[::-1])]
    elif task == "relative_navigation":
        x = y = 0
        i = "NESW".index(d["facing"])
        for turn, k in d["moves"]:
            i = (i + (1 if turn == "R" else -1)) % 4
            x += (0, k, 0, -k)[i]
            y += (k, 0, -k, 0)[i]
        a = [x, y, "NESW"[i]]
    elif task == "object_occlusion":
        cells = {}
        for name, start, width in d["layers"]:
            for pos in range(start, start + width):
                cells[pos] = name
        a = sorted(set(cells.values()))
    elif task == "spatial_constraint_reconstruction":
        clues = d["clues"]
        positions = {clues[0][0]: 0}
        for _ in clues:
            for x, y, k in clues:
                if x in positions:
                    positions[y] = positions[x] + k
                elif y in positions:
                    positions[x] = positions[y] - k
        a = sorted(positions, key=positions.get)
    elif task == "bayesian_update":
        obs = d["observations"]
        weights = [
            Fraction(x ** obs.count("R") * y ** obs.count("B"), (x + y) ** len(obs))
            for x, y in d["boxes"]
        ]
        a = weights[0] / sum(weights)
    elif task == "expected_utility":
        values = [p * x + (100 - p) * y for p, x, y in d["actions"]]
        a = values.index(max(values)) + 1
    elif task == "sampling_without_replacement":
        r, b, n, k = (d[key] for key in ("red", "blue", "draws", "wanted"))
        a = Fraction(comb(r, k) * comb(b, n - k), comb(r + b, n))
    elif task == "evidence_sufficiency":
        need = d["threshold"] - d["bits"].count("1")
        a = (
            "true"
            if need <= 0
            else "false"
            if need > d["bits"].count("?")
            else "unknown"
        )
    elif task == "minimal_missing_information":
        need = d["threshold"] - d["bits"].count("1")
        for a, w in enumerate(sorted(d["weights"], reverse=True), 1):
            need -= w
            if need <= 0:
                break
    elif task == "first_incorrect_step":
        x = d["initial"]
        for a, (op, y, z) in enumerate(d["trace"], 1):
            if OPS[op](x, y) != z:
                break
            x = z
    elif task == "answer_verification":
        a = apply_steps(d["initial"], d["operations"]) == d["proposed"]
    elif task == "contradiction_detection":
        # A contradiction requires a path from the positive fact to the denied fact.
        clauses = list(enumerate(d["statements"], 1))
        (start,) = [
            (s[0], i) for i, s in clauses if len(s) == 1 and not s[0].startswith("!")
        ]
        end, j = next((s[0][1:], i) for i, s in clauses if s[0].startswith("!"))
        paths = {start[0]: [start[1]]}
        for _ in clauses:
            for i, s in clauses:
                if len(s) == 2 and s[0] in paths:
                    candidate = sorted(paths[s[0]] + [i])
                    old = paths.get(s[1])
                    if old is None or (len(candidate), candidate) < (len(old), old):
                        paths[s[1]] = candidate
        a = sorted(paths[end] + [j])
    elif task in ("false_belief_tracking", "information_visibility"):
        seen = [d["initial"]] + [
            x for x, people in d["events"] if d["person"] in people
        ]
        a = seen if task == "information_visibility" else [seen[-1], d["events"][-1][0]]
    elif task == "novel_instruction_set":
        a = apply_steps(
            d["initial"], [(d["instructions"][op], y) for op, y in d["program"]]
        )
    elif task == "few_shot_rule_transfer":
        a = d["query"].translate(str.maketrans(dict(d["examples"])))
    else:
        raise ValueError(task)
    if isinstance(a, Fraction):
        a = f"{a.numerator}/{a.denominator}"
    return {"answer": a}
