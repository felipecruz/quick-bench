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
    "symbolic_operator_discovery": "Work out what a symbol means and use it in a calculation.",
    "odd_one_out": "Identify the only word with a different repeated-letter pattern.",
    "artificial_grammar": "Find the rule that separates accepted strings from rejected ones.",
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
    "One or more As followed by exactly as many Bs.",
    "One or more copies of AB in a row.",
    "One or more As followed by one or more Bs, with any counts.",
    "Equal numbers of As and Bs, with no more Bs than As at any point.",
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
    elif task == "symbolic_operator_discovery":
        op = r.choice(list(OPS.values()))
        d = {"examples": [[2, 5, op(2, 5)], [7, 3, op(7, 3)]], "values": numbers()}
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
    elif task == "causal_intervention":
        d = {
            "initial": r.randint(1, 8),
            "equations": steps(),
            "force_step": r.randint(1, 2),
            "force_value": r.randint(10, 18),
        }
    elif task == "counterfactual_replay":
        d = {
            "initial": r.randint(1, 7),
            "events": numbers(),
            "replace_step": v + 1,
            "replacement": r.randint(10, 20),
        }
    elif task == "fault_localization":
        bad = r.choice(ids)
        tests = []
        for bit in range(n.bit_length()):
            group = [x for i, x in enumerate(ids, 1) if i >> bit & 1]
            tests.append([group, bad in group])
        r.shuffle(tests)
        d = {"components": sorted(ids), "tests": tests}
    elif task == "necessary_vs_sufficient":
        worlds = [[1, 1], [0, 0]] + [r.choice([[0, 0], [1, 1]]) for _ in range(n)]
        worlds += [[[1, 0]], [[0, 1]], [[1, 0], [0, 1]], []][(v + level) % 4]
        r.shuffle(worlds)
        d = {"worlds": worlds}
    elif task == "mental_rotation":
        d = {
            "grid": [word(n + 1) for _ in ids],
            "clockwise_degrees": r.choice([90, 180, 270]),
        }
    elif task == "relative_navigation":
        d = {
            "facing": r.choice("NESW"),
            "moves": [[r.choice("LR"), r.choice([-1, 1]) * k] for k in numbers()],
        }
    elif task == "object_occlusion":
        d = {"layers": [[i, r.randrange(n), r.randint(1, n)] for i in ids]}
    elif task == "spatial_constraint_reconstruction":
        clues = [[ids[i], ids[j], j - i] for j in range(1, n) for i in [r.randrange(j)]]
        r.shuffle(clues)
        d = {"clues": clues}
    elif task == "bayesian_update":
        d = {
            "boxes": [[a, b] for a, b in zip(numbers(), numbers())],
            "observations": "".join(r.choices("RB", k=n - 2)),
        }
    elif task == "expected_utility":
        d = {
            "actions": [
                [r.randint(1, 99), r.randint(10, 50), -r.randint(0, 10)] for _ in ids
            ]
        }
    elif task == "sampling_without_replacement":
        d = {
            "red": n + r.randint(0, 6),
            "blue": n + r.randint(0, 6),
            "draws": n,
            "wanted": r.randint(1, n - 1),
        }
    elif task in ("evidence_sufficiency", "minimal_missing_information"):
        bits = [r.choice("01") for _ in ids] + ["?"] * (level + 2)
        r.shuffle(bits)
        low = bits.count("1")
        threshold = [low, low + bits.count("?") + 1, low + 1][(level + v) % 3]

        d = {"bits": "".join(bits), "threshold": threshold}
        if task == "minimal_missing_information":
            weights = [r.randint(1, 9) for _ in range(bits.count("?"))]
            d.update(weights=weights, threshold=low + r.randint(1, sum(weights)))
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
        else:
            d = {
                "initial": start,
                "operations": ops,
                "proposed": apply_steps(start, ops) + (1 if index % 2 else 0),
            }
    elif task == "contradiction_detection":
        clauses = (
            [[ids[0]]]
            + [[a, b] for a, b in itertools.pairwise(ids)]
            + [["!" + ids[-1]]]
        )
        clauses.extend([[ids[i], ids[i - 1]] for i in range(1, n, 2)])
        r.shuffle(clauses)
        d = {"statements": clauses}
    elif task in ("false_belief_tracking", "information_visibility"):
        d = {
            "initial": "Z",
            "events": [[x, r.sample(ids, r.randint(1, n - 1))] for x in ids],
            "person": r.choice(ids),
        }
        if task == "false_belief_tracking":
            d["person"] = r.choice(sorted(set(ids) - set(d["events"][-1][1])))
    elif task == "novel_instruction_set":
        codes = r.sample(list(ABC), min(4, level + 2))
        d = {
            "initial": r.randint(1, 9),
            "instructions": dict(zip(codes, r.sample(list(OPS), len(codes)))),
            "program": [[r.choice(codes), k] for k in numbers()],
        }
    elif task == "few_shot_rule_transfer":
        mapping = dict(zip(ids, r.sample(list(ABC), n)))
        d = {
            "examples": [[x, mapping[x]] for x in ids],
            "query": "".join(r.choices(ids, k=2 * n)),
        }
    else:
        raise ValueError(task)
    return {
        "id": index,
        "difficulty": LEVELS[level],
        "seed": seed,
        "input": d,
    }


def _problem(task, d):
    def lines(items):
        return "\n".join(f"{i}. {item}" for i, item in enumerate(items, 1))

    def instruction(op, n):
        if op == "reverse subtract":
            return f"Subtract the current value from {n}"
        if op == "multiply":
            return f"Multiply by {n}"
        return f"{op.capitalize()} {n}"

    def calculation(steps):
        return lines(instruction(op, n) for op, n in steps)

    if task == "hidden_transformation":
        examples = "\n".join(f"{x} → {y}" for x, y in d["examples"])
        return (
            "Someone rearranged the letters in each input using the same order of positions.\n"
            f'{examples}\nHow would they rearrange "{d["query"]}"? Give the resulting string.'
        )
    if task == "symbolic_operator_discovery":
        examples = "\n".join(f"{x} ★ {y} = {z}" for x, y, z in d["examples"])
        expression = " ★ ".join(map(str, d["values"]))
        return (
            "For any two numbers x and y, x ★ y always means one of these four operations:\n"
            f"x + y, x − y, y − x or x × y. Here are two examples.\n{examples}\n"
            f"Evaluate {expression} from left to right, using each result as the next left operand.\n"
            "Give the final integer."
        )
    if task == "odd_one_out":
        return (
            "All but one of these strings repeat letters in the same positions.\n"
            f'{", ".join(d["words"])}\nWhich string has a different pattern? Give the string itself.'
        )
    if task == "artificial_grammar":
        examples = "\n".join(f"{s} → {'accepted' if ok else 'rejected'}" for s, ok in d["examples"])
        return (
            "Exactly one of these rules explains which strings are accepted.\n"
            f'{lines(d["choices"])}\n\nExamples\n{examples}\n\n'
            f'Strings to check\n{lines(d["queries"])}\n'
            "Give an array of booleans in that order. Use true for accepted and false for rejected."
        )
    if task == "causal_intervention":
        return (
            f'Start with {d["initial"]} and update the running value in order.\n'
            f'{calculation(d["equations"])}\n'
            f'Replace the result of step {d["force_step"]} with {d["force_value"]}.\n'
            "Continue from that value with the next step. What is the final integer?"
        )
    if task == "counterfactual_replay":
        return (
            f'Start with {d["initial"]}. Process this list from left to right: {d["events"]}.\n'
            "Before each step, check the running value. If it is even, add the next number.\n"
            "If it is odd, subtract the next number instead.\n"
            f'What final integer would you get if you replaced item {d["replace_step"]} in the list\n'
            f'with {d["replacement"]} before starting? Count items from 1.'
        )
    if task == "fault_localization":
        tests = lines(f"{', '.join(group)} → {'failed' if failed else 'passed'}"
                      for group, failed in d["tests"])
        return (
            f'Exactly one of these components is faulty: {", ".join(d["components"])}.\n'
            f"A group test fails exactly when the faulty component is in the group.\n{tests}\n"
            "Which component is faulty? Give its ID."
        )
    if task == "necessary_vs_sufficient":
        return (
            "Each pair gives [condition, outcome], where 1 means true and 0 means false.\n"
            "The list covers every possible case. Some pairs may repeat.\n"
            f'{json.dumps(d["worlds"])}\n'
            "The condition is necessary if the outcome cannot occur without it.\n"
            "It is sufficient if it always guarantees the outcome. Which applies here?\n"
            'Give one string: "necessary", "sufficient", "both" or "neither".'
        )
    if task == "mental_rotation":
        return (
            f'Rotate this grid {d["clockwise_degrees"]} degrees clockwise. Move each letter with\n'
            'its cell and keep the letter upright.\n' + "\n".join(d["grid"])
            + '\nGive an array of row strings from top to bottom, with no spaces between letters.'
        )
    if task == "relative_navigation":
        moves = lines(f"Turn {'left' if side == 'L' else 'right'}, then walk {abs(n)} "
                      f"{'step' if abs(n) == 1 else 'steps'} {'forward' if n > 0 else 'backward'}."
                      for side, n in d["moves"])
        return (
            f'Start at [0, 0] facing {d["facing"]}. East increases x and north increases y.\n'
            "Each turn is 90 degrees. Walking backward does not change the direction you face.\n"
            f"{moves}\nGive your final position and direction as [x, y, direction].\n"
            'Use "N", "E", "S" or "W" for the direction.'
        )
    if task == "object_occlusion":
        layers = lines(f"Strip {key} starts at cell {start} and covers {width} "
                       f"{'cell' if width == 1 else 'cells'}." for key, start, width in d["layers"])
        return (
            "Lay opaque strips on a row of numbered cells in the order shown. The width\n"
            "includes the starting cell. Each strip hides the cells it covers, counting rightward.\n"
            f"{layers}\nWhich strips are still visible in at least one cell?\n"
            "Give an array of their IDs in alphabetical order."
        )
    if task == "spatial_constraint_reconstruction":
        clues = lines(f"{b} sits {n} {'seat' if n == 1 else 'seats'} to the right of {a}."
                      for a, b, n in d["clues"])
        return (
            "Everyone named below sits in one row with no empty seats between them.\n"
            f"{clues}\nGive an array of their IDs from left to right."
        )
    if task == "bayesian_update":
        boxes = lines(f"{red} red and {blue} blue" for red, blue in d["boxes"])
        return (
            "Choose one box at random, with each box equally likely. The boxes contain these balls.\n"
            f"{boxes}\nDraw one ball at a time from the chosen box, each ball equally likely.\n"
            "Put it back before the next draw. Use the same box throughout.\n"
            f'Observed colors in order (R for red, B for blue): {d["observations"]}\n'
            "Given these observations, what is the probability you chose box 1?"
        )
    if task == "expected_utility":
        actions = lines(f"{p}% chance of {a} points, otherwise {b} points."
                        for p, a, b in d["actions"])
        return (
            f"Which option has the highest expected score?\n{actions}\n"
            "Give the option number as an integer. In a tie, choose the lowest number."
        )
    if task == "sampling_without_replacement":
        k = d["wanted"]
        return (
            f'A bag contains {d["red"]} red balls and {d["blue"]} blue balls.\n'
            f'You draw {d["draws"]} balls at random without putting any back.\n'
            f'What is the probability of drawing exactly {k} red {"ball" if k == 1 else "balls"}?'
        )
    if task == "evidence_sufficiency":
        return (
            f'Each ? in "{d["bits"]}" can independently be 0 or 1.\n'
            f'Claim: The number of 1s in the completed string is at least {d["threshold"]}.\n'
            'Give the string "true" if every completion satisfies the claim, "false" if none\n'
            'does, or "unknown" if it depends on the missing bits.'
        )
    if task == "minimal_missing_information":
        return (
            f'In "{d["bits"]}", each visible 1 scores one point. A 0 scores nothing.\n'
            f'The missing bits (?) have these weights from left to right: {d["weights"]}.\n'
            "A missing bit scores its weight if it is 1 and zero if it is 0.\n"
            "You can choose which missing bits to reveal. Suppose each chosen bit turns out\n"
            f'to be 1. What is the minimum number of bits you need to reveal to score at least {d["threshold"]},\n'
            "even if every remaining bit is 0? Give the count as an integer."
        )
    if task == "first_incorrect_step":
        trace = lines(f"{instruction(op, y)} → {z}" for op, y, z in d["trace"])
        return (
            f'Someone started with {d["initial"]} and recorded a result after each step.\n'
            f'{trace}\nCheck each operation against the previous recorded value.\n'
            "Give the number of the first step with an incorrect result."
        )
    if task == "answer_verification":
        return (
            f'Start with {d["initial"]} and apply these operations in order.\n'
            f'{calculation(d["operations"])}\nIs the final value {d["proposed"]}?\n'
            "Use true or false as the value, without quotation marks."
        )
    if task == "contradiction_detection":
        def explain(row):
            if len(row) == 2:
                return f"If {row[0]} is true, then {row[1]} is true."
            return f"{row[0][1:]} is false." if row[0].startswith("!") else f"{row[0]} is true."

        return (
            "Each letter stands for a claim that can be true or false.\n"
            f'{lines(explain(row) for row in d["statements"])}\n'
            "Find the smallest group of statements that cannot all be true at once.\n"
            "Give an array of their statement numbers in ascending order. If groups tie,\n"
            "choose the list with the smaller number at the first difference."
        )
    if task == "false_belief_tracking":
        moves = lines(f'The key moves to box {box}. Witnesses: {", ".join(people)}.'
                      for box, people in d["events"])
        return (
            f'Everyone saw the key in box {d["initial"]}. Only witnesses see each move.\n'
            "Everyone else still believes the key is in the last box they saw it in.\n"
            f'{moves}\nWhere does person {d["person"]} think the key is, and where is it really?\n'
            "Give an array of two box IDs, believed location first and actual location second."
        )
    if task == "information_visibility":
        events = lines(f'Message {msg} → recipients {json.dumps(people)}' for msg, people in d["events"])
        return (
            f'Everyone received message {d["initial"]} first. Later messages went only to the people listed.\n'
            f'{events}\nWhich messages did person {d["person"]} receive?\n'
            "Give an array of message IDs in delivery order, including the first message."
        )
    if task == "novel_instruction_set":
        codes = "\n".join(f"{key} n → {instruction(op, 'n')}." for key, op in d["instructions"].items())
        program = lines(f"{key} {y}" for key, y in d["program"])
        return (
            f'A calculator starts at {d["initial"]}. Each instruction applies an operation to the\n'
            f"current value using the number after the letter.\n{codes}\n"
            f"Run these instructions in order.\n{program}\nGive the final integer."
        )
    if task == "few_shot_rule_transfer":
        pairs = ", ".join(f"{x} → {y}" for x, y in d["examples"])
        return (
            f'Replace each letter in "{d["query"]}" using this key.\n{pairs}\n'
            "Replace each original letter exactly once. Keep the letters in their original order.\n"
            "Give the resulting string."
        )
    raise ValueError(task)


def prompt(task, case):
    problem = _problem(task, case["input"])
    if task in ("sampling_without_replacement", "bayesian_update"):
        problem += '\nGive the probability as a fraction in lowest terms, written as a string like "2/3".'
    return problem + '\nReturn only a JSON object with one key, "answer".'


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
