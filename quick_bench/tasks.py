"""Self-contained text tasks with deterministic case generation and verification."""
from collections import deque
import json
import random
import re
from typing import Any

from . import cognition, hard_tasks, workflows

TASK_NAMES = (
    "multilingual_cycle", "queue_transform", "ledger_updates",
    "evidence_selection", "calendar_constraints", "string_transformation",
    "rule_precedence", "state_tracking", "dependency_scheduling",
    "minimal_repair", "counterexample", "information_gathering",
    "matrix_vector_multiplication",
    "row_vector_matrix_multiplication_10x10",
) + hard_tasks.TASK_NAMES + workflows.TASK_NAMES + cognition.TASK_NAMES
DESCRIPTIONS = {
    "multilingual_cycle": "Twelve-word Portuguese/German/English cycle (format check; language needs review)",
    "queue_transform": "Reach a target queue using front push and back pop",
    "ledger_updates": "Track a balance while skipping withdrawals that would overdraw the account",
    "evidence_selection": "Identify the measurements behind a comparison",
    "calendar_constraints": "Find the first meeting start with no busy-interval overlap",
    "string_transformation": "Apply ordered operations to a string",
    "rule_precedence": "Apply overriding rules in order to a label",
    "state_tracking": "Track objects through moves, swaps, and removals",
    "dependency_scheduling": "Find the lexicographically first valid prerequisite order",
    "minimal_repair": "Repair a short binary string with the fewest flips",
    "counterexample": "Find the first item violating a universal claim",
    "information_gathering": "Choose the most informative yes/no question",
    "matrix_vector_multiplication": "Multiply a 3×3 integer matrix by a column vector",
    "row_vector_matrix_multiplication_10x10": "Multiply a 1×10 row vector by a 10×10 integer matrix",
    **hard_tasks.DESCRIPTIONS,
    **workflows.DESCRIPTIONS, **cognition.DESCRIPTIONS,
}
MATRIX_CASES = (
    ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], [2, -1, 4]),
    ([[2, 0, 0], [0, -3, 0], [0, 0, 4]], [3, 2, -1]),
    ([[0, 1, 0], [0, 0, 1], [1, 0, 0]], [4, -2, 7]),
    ([[1, 1, 0], [0, 1, 1], [1, 0, 1]], [2, 3, 5]),
    ([[-1, 2, 0], [3, -2, 1], [0, 4, -3]], [2, -1, 3]),
    ([[0, 0, 0], [2, 1, -1], [1, -1, 2]], [5, 3, 4]),
    ([[2, 2, 2], [1, -1, 0], [0, 3, -3]], [1, 2, -2]),
    ([[3, -1, 2], [-2, 4, 1], [1, 2, -3]], [-1, 3, 2]),
    ([[1, 2, 3], [0, 1, 4], [0, 0, 1]], [4, 1, -2]),
    ([[10, -2, 1], [3, 5, -4], [-1, 0, 7]], [2, -3, 4]),
    ([[2, -3, 1], [4, 0, -2], [-1, 5, 3]], [-2, -1, 3]),
    ([[0, -2, 5], [6, 1, -1], [3, -4, 2]], [7, 0, -3]),
)
QUEUE_CASES = (
    ([1], [2, 2]), ([1, 2], [3, 1, 2]), ([1, 2, 3], [4, 2, 3]),
    ([1, 2, 1], [2, 2, 1]), ([1, 2, 3], [3, 2, 1]),
    ([2, 2, 1], [1, 2, 2]), ([], [3, 1, 3]),
    ([1, 2, 3, 4], [5, 6, 3, 4]), ([1, 1, 2], [2, 1, 1]),
    ([4, 3, 2, 1], [6, 5, 2, 1]), ([1, 2, 3], [2, 2, 3]),
    ([1, 2], [2, 1, 2, 1]),
)
EVIDENCE_TOPICS = (
    ("The plant that received more light grew faster.",
     "The plant that got eight hours of light per day grew 4 cm in a week.",
     "The plant that got two hours of light per day grew 1 cm in a week.",
     "Both plants were watered equally.", "The pot was painted green."),
    ("Trips were shorter on average on the new route.",
     "Trips on the new route averaged 18 minutes.",
     "Trips on the old route averaged 27 minutes.",
     "The new route has more streetlights.", "The bus seats are blue."),
    ("Filtered samples contained fewer particles than control samples.",
     "Filtered water had 12 particles per sample.",
     "Control water had 43 particles per sample.",
     "The filter housing is transparent.", "The samples were collected on Tuesday."),
)
LEXICON = {
    "pt": set("eu nós ela ele amo ama gostamos gosto hoje amanhã casa música comida água feliz pequeno grande menina menino vê fala com no na de um uma pão café o a e".split()),
    "de": set("liebe liebt spielen spielt trinkt isst heute morgen haus musik essen wasser glücklich klein groß mädchen junge sieht spricht mit in ein eine und der die das".split()),
    "en": set("you we they football today tomorrow home music food water happy small big girl boy see speak with in a the and bread coffee".split()),
}


def make_case(task: str, index: int, seed: int = 0) -> dict[str, Any]:
    if task not in TASK_NAMES or not 0 <= index < 12:
        raise ValueError("Unknown task or case index")
    if task in cognition.TASK_NAMES:
        return cognition.make_case(task, index, seed)
    if task in workflows.TASK_NAMES:
        return workflows.make_case(task, index)
    if task in hard_tasks.TASK_NAMES:
        return hard_tasks.make_case(task, index)
    if task == "multilingual_cycle":
        return {"id": index}
    if task == "queue_transform":
        start, target = QUEUE_CASES[index]
        return {"id": index, "initial": start, "target": target}
    if task == "ledger_updates":
        rng = random.Random(1800 + index)
        # Draw the starting balance before the operations.
        balance = rng.randint(2, 12)
        operations = [{"operation": rng.choice(["add", "subtract"]),
                       "amount": rng.randint(1, 12)} for _ in range(6)]
        return {"id": index, "starting_balance": balance, "operations": operations}
    if task == "evidence_selection":
        conclusion, a, b, related, irrelevant = EVIDENCE_TOPICS[index % 3]
        statements = [a, b, related, irrelevant]
        order = list(range(4))
        random.Random(4200 + index).shuffle(order)
        return {"id": index, "conclusion": conclusion,
                "statements": [statements[i] for i in order],
                "answer": sorted(j + 1 for j, i in enumerate(order) if i < 2)}
    if task == "calendar_constraints":
        rng = random.Random(5100 + index)
        duration = rng.choice([20, 30, 40])
        busy = sorted([[rng.randrange(0, 9) * 10, 0] for _ in range(2)])
        busy = [[start, start + rng.choice([20, 30])] for start, _ in busy]
        return {"id": index, "starts": list(range(0, 120, 10)),
                "duration": duration, "busy": busy}
    if task == "rule_precedence":
        rng = random.Random(7100 + index)
        value = rng.randint(1, 40)
        divisor = rng.choice([2, 3, 4, 5])
        threshold = rng.randint(8, 30)
        return {"id": index, "value": value, "divisor": divisor, "threshold": threshold}
    if task == "state_tracking":
        rng = random.Random(7200 + index)
        objects = ["coin", "key", "map"]
        boxes = ["red", "blue", "green"]
        steps = []
        for _ in range(5):
            kind = rng.choice(["move", "swap", "remove"])
            if kind == "move":
                steps.append({"move": rng.choice(objects), "to": rng.choice(boxes)})
            elif kind == "swap":
                steps.append({"swap": rng.sample(objects, 2)})
            else:
                steps.append({"remove": rng.choice(objects)})
        return {"id": index, "steps": steps}
    if task == "dependency_scheduling":
        rng = random.Random(7300 + index)
        order = rng.sample(list("ABCDE"), 5)
        edges = sorted({(order[i], order[j]) for i in range(5) for j in range(i + 1, 5)
                        if rng.random() < 0.35})
        return {"id": index, "edges": edges}
    if task == "minimal_repair":
        rng = random.Random(7400 + index)
        return {"id": index, "input": "".join(rng.choice("01") for _ in range(6))}
    if task == "counterexample":
        rng = random.Random(7500 + index)
        divisor = rng.choice([2, 3, 4, 5])
        values = ([divisor * rng.randint(0, 6) for _ in range(6)] if index in (0, 7)
                  else [rng.randint(0, 24) for _ in range(6)])
        return {"id": index, "values": values, "divisor": divisor}
    if task == "information_gathering":
        rng = random.Random(7600 + index)
        candidates = list("ABCD")
        questions = []
        for size in rng.sample([1, 2, 3], 3):
            questions.append(sorted(rng.sample(candidates, size)))
        rng.shuffle(questions)
        return {"id": index, "questions": questions}
    if task == "matrix_vector_multiplication":
        matrix, vector = MATRIX_CASES[index]
        return {"id": index, "matrix": matrix, "vector": vector}
    if task == "row_vector_matrix_multiplication_10x10":
        rng = random.Random(8100 + index)
        if index == 0:
            matrix = [[int(row == col) for col in range(10)] for row in range(10)]
            vector = [2, -1, 4, 0, 3, -2, 5, 1, -3, 6]
        elif index == 1:
            diagonal = [2, -1, 3, 0, -2, 4, 1, -3, 2, 5]
            matrix = [[diagonal[row] if row == col else 0 for col in range(10)]
                      for row in range(10)]
            vector = [rng.randint(-5, 5) for _ in range(10)]
        elif index == 2:
            order = [3, 0, 7, 9, 1, 5, 2, 8, 4, 6]
            matrix = [[int(col == order[row]) for col in range(10)] for row in range(10)]
            vector = [rng.randint(-5, 5) for _ in range(10)]
        else:
            matrix = [[rng.randint(-3, 3) for _ in range(10)] for _ in range(10)]
            vector = [rng.randint(-5, 5) for _ in range(10)]
        return {"id": index, "matrix": matrix, "vector": vector}
    rng = random.Random(6100 + index)
    initial = "".join(rng.choice("abcde") for _ in range(5))
    steps = [rng.choice(["reverse", "rotate left", "replace a with b", "replace c with d"])
             for _ in range(4)]
    return {"id": index, "initial": initial, "steps": steps}


def prompt(task: str, case: dict[str, Any]) -> str:
    if task in cognition.TASK_NAMES:
        return cognition.prompt(task, case)
    if task in workflows.TASK_NAMES:
        return workflows.prompt(task, case)
    if task in hard_tasks.TASK_NAMES:
        return hard_tasks.prompt(task, case)
    if task == "multilingual_cycle":
        return (
            "Write one meaningful sentence of exactly 12 words on one line.\n"
            "Use Portuguese for the first word, German for the second and English for the third.\n"
            "Repeat that three-word language pattern four times in total.\n"
            "Separate words with spaces. Return only the sentence."
        )
    if task == "queue_transform":
        return (
            f'How can you turn the queue {case["initial"]} into {case["target"]} in at most 10 calls?\n'
            "push(n) adds the integer n at the left end. pop() removes the rightmost item.\n"
            "You cannot pop an empty queue. Any sequence that reaches the target is valid.\n"
            'Return only a JSON object with a "calls" array of strings in execution order.\n'
            'Write each call without spaces, as in "push(7)" or "pop()".'
        )
    if task == "ledger_updates":
        changes = [op["amount"] if op["operation"] == "add" else -op["amount"]
                   for op in case["operations"]]
        return (
            f'Your account starts with a balance of {case["starting_balance"]}.\n'
            f'Process these transactions from left to right: {", ".join(f"{n:+d}" for n in changes)}.\n'
            "Skip a withdrawal if it would make the balance negative. Keep the current\n"
            "balance and continue with the next transaction. A balance of zero is allowed.\n"
            'Return only a JSON object with "balance" (the final integer balance) and\n'
            '"rejected" (an array of skipped transaction numbers in order).\n'
            'Count from 1, including deposits. Use an empty array if you skipped none.'
        )
    if task == "evidence_selection":
        statements = "\n".join(f"{i}. {item}" for i, item in enumerate(case["statements"], 1))
        return (
            f'Claim: {case["conclusion"]}\n{statements}\n'
            "Which statements report the measurements you need to compare the two groups?\n"
            "Include both measurements. Leave out background details about the experiment.\n"
            'Return only a JSON object with the statement numbers in an array called "selected".\n'
            'List the numbers in ascending order.'
        )
    if task == "calendar_constraints":
        busy = ", ".join(f"{a} to {b}" for a, b in case["busy"])
        return (
            f'Find the earliest available start for a {case["duration"]}-minute meeting.\n'
            "All times are in minutes after 09:00.\n"
            f'Possible starts: {case["starts"]}\nBusy periods: {busy}\n'
            "The meeting cannot overlap a busy period. It may end when one starts or\n"
            "start when one ends. Only the start time has to appear in the list.\n"
            'Return only a JSON object with "start" set to the number of minutes after 09:00.'
        )
    if task == "string_transformation":
        steps = []
        for step in case["steps"]:
            if step == "reverse":
                steps.append("Reverse the string.")
            elif step == "rotate left":
                steps.append("Move the first letter to the end.")
            else:
                steps.append(step.replace("replace ", "Replace every ") + ".")
        return (f'Start with "{case["initial"]}". Apply these steps in order.\n'
                + "\n".join(f"{i}. {step}" for i, step in enumerate(steps, 1))
                + '\nReturn only a JSON object with the final string under "result".')
    if task == "rule_precedence":
        return (
            f'The number is {case["value"]}. Start with the label "base".\n'
            "Check every rule in order. Each match replaces the previous label.\n"
            f'1. If the number is divisible by {case["divisor"]}, use "divisible".\n'
            f'2. If the number is greater than {case["threshold"]}, use "large".\n'
            '3. If the number is odd, use "odd".\n'
            'Return only a JSON object with the final label under "label".'
        )
    if task == "state_tracking":
        steps = []
        for event in case["steps"]:
            if "move" in event:
                steps.append(f'Move the {event["move"]} to the {event["to"]} box.')
            elif "swap" in event:
                a, b = event["swap"]
                steps.append(f"Swap the locations of the {a} and the {b}.")
            else:
                steps.append(f'Remove the {event["remove"]}.')
        return (
            "The coin starts in the red box, the key in the blue box and the map in the green box.\n"
            "A box can hold several objects. Removing an object puts it outside all boxes.\n"
            "You can move or swap an object even when it is outside.\n"
            + "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1))
            + '\nReturn only a JSON object with keys "coin", "key" and "map".\n'
            'For each, give its final box ("red", "blue" or "green") or null if outside.'
        )
    if task == "dependency_scheduling":
        return (
            "Schedule tasks A, B, C, D and E exactly once each.\n"
            f'Each pair means the first task must finish before the second.\n{json.dumps(case["edges"])}\n'
            "Whenever several tasks are ready, choose the first one alphabetically.\n"
            'Return only a JSON object with the ordered array of task IDs under "order".'
        )
    if task == "minimal_repair":
        return (
            f'Flip as few bits as possible in "{case["input"]}" to get exactly three 1s.\n'
            "No two 1s may be adjacent. Keep all six positions. If several answers tie,\n"
            "choose the one with 0 at the first position where they differ.\n"
            'Return only a JSON object with the six-character string under "result".'
        )
    if task == "counterexample":
        return (
            f'Is every number in {case["values"]} divisible by {case["divisor"]}?\n'
            "Find the position of the first number that breaks this rule, counting from 1.\n"
            'Return only a JSON object with "position" set to that integer, or null if all pass.'
        )
    if task == "information_gathering":
        def question(group):
            choices = ", ".join(group[:-1]) + " or " + group[-1] if len(group) > 1 else group[0]
            return f"Is the letter {choices}?"

        questions = "\n".join(f"{i}. {question(group)}" for i, group in enumerate(case["questions"], 1))
        return (
            "I picked one letter from the set {A, B, C, D}. You can ask one yes/no question.\n"
            f"{questions}\n"
            "For each question, consider how many letters would still be possible after\n"
            "a yes and after a no. Pick the question that minimizes the larger of those two counts.\n"
            "Break ties by choosing the lowest question number.\n"
            'Return only a JSON object with the chosen question number under "question".'
        )
    if task == "matrix_vector_multiplication":
        rows = "\n".join(f"  {row}" for row in case["matrix"])
        vector = "\n".join(f"  [{value}]" for value in case["vector"])
        return (
            "Multiply the matrix A by the column vector v to find A × v.\n"
            f"A =\n{rows}\nv =\n{vector}\n"
            'Return only a JSON object with "result" set to a flat array of three integers,\n'
            'one per row of A, from top to bottom.'
        )
    if task == "row_vector_matrix_multiplication_10x10":
        rows = "\n".join(f"  {row}" for row in case["matrix"])
        return (
            "Multiply the row vector v by the matrix A to find v × A.\n"
            f'v = {case["vector"]}\nA =\n{rows}\n'
            'Return only a JSON object with "result" set to a flat array of ten integers,\n'
            'one per column of A, from left to right.'
        )
    raise ValueError("Unknown task")


def _shortest(initial: list[int], target: list[int]) -> list[str]:
    start, goal = tuple(initial), tuple(target)
    if start == goal:
        return []
    alphabet = sorted(set(initial + target))
    queue = deque([(start, [])])
    seen = {start}
    while queue:
        state, path = queue.popleft()
        if len(path) >= 10:
            continue
        moves = ([('pop()', state[:-1])] if state else [])
        moves += [(f'push({v})', (v,) + state) for v in alphabet
                  if len(state) < len(initial) + len(target) + 1]
        for action, nxt in moves:
            if nxt == goal:
                return path + [action]
            if nxt not in seen:
                seen.add(nxt)
                queue.append((nxt, path + [action]))
    raise ValueError("Unreachable queue target")


def reference(task: str, case: dict[str, Any]) -> Any:
    if task in cognition.TASK_NAMES:
        return cognition.reference(task, case)
    if task in workflows.TASK_NAMES:
        return workflows.reference(task, case)
    if task in hard_tasks.TASK_NAMES:
        return hard_tasks.reference(task, case)
    if task == "multilingual_cycle":
        return None
    if task == "queue_transform":
        return {"target": case["target"], "shortest_calls": _shortest(case["initial"], case["target"])}
    if task == "ledger_updates":
        balance = case["starting_balance"]
        rejected = []
        for i, op in enumerate(case["operations"], 1):
            if op["operation"] == "add":
                balance += op["amount"]
            elif balance >= op["amount"]:
                balance -= op["amount"]
            else:
                rejected.append(i)
        return {"balance": balance, "rejected": rejected}
    if task == "evidence_selection":
        return {"selected": case["answer"]}
    if task == "calendar_constraints":
        start = next(s for s in case["starts"]
                     if all(s + case["duration"] <= a or s >= b for a, b in case["busy"]))
        return {"start": start}
    if task == "rule_precedence":
        value = case["value"]
        label = "base"
        if value % case["divisor"] == 0: label = "divisible"
        if value > case["threshold"]: label = "large"
        if value % 2: label = "odd"
        return {"label": label}
    if task == "state_tracking":
        state = {"coin": "red", "key": "blue", "map": "green"}
        for step in case["steps"]:
            if "move" in step: state[step["move"]] = step["to"]
            elif "swap" in step:
                a, b = step["swap"]
                state[a], state[b] = state[b], state[a]
            else: state[step["remove"]] = None
        return state
    if task == "dependency_scheduling":
        remaining = set("ABCDE")
        order = []
        while remaining:
            ready = min(x for x in remaining if all(b != x or a not in remaining for a, b in case["edges"]))
            order.append(ready)
            remaining.remove(ready)
        return {"order": order}
    if task == "minimal_repair":
        from itertools import product
        possible = ("".join(bits) for bits in product("01", repeat=6))
        valid = (bits for bits in possible if bits.count("1") == 3 and "11" not in bits)
        return {"result": min(valid, key=lambda bits: (sum(a != b for a, b in zip(bits, case["input"])), bits))}
    if task == "counterexample":
        return {"position": next((i for i, value in enumerate(case["values"], 1)
                                  if value % case["divisor"]), None)}
    if task == "information_gathering":
        return {"question": min(range(1, len(case["questions"]) + 1),
                                key=lambda i: (max(len(case["questions"][i-1]), 4-len(case["questions"][i-1])), i))}
    if task == "matrix_vector_multiplication":
        return {"result": [sum(entry * value for entry, value in zip(row, case["vector"]))
                           for row in case["matrix"]]}
    if task == "row_vector_matrix_multiplication_10x10":
        return {"result": [sum(case["vector"][row] * case["matrix"][row][col]
                               for row in range(10)) for col in range(10)]}
    value = case["initial"]
    for step in case["steps"]:
        if step == "reverse":
            value = value[::-1]
        elif step == "rotate left":
            value = value[1:] + value[:1]
        elif step == "replace a with b":
            value = value.replace("a", "b")
        elif step == "replace c with d":
            value = value.replace("c", "d")
    return {"result": value}


def _json_response(text: str) -> Any:
    text = text.strip()
    match = re.fullmatch(r"```(?:json)?[ \t]*\r?\n(.*?)\r?\n```", text,
                         flags=re.DOTALL | re.IGNORECASE)
    return json.loads(match.group(1) if match else text)


def verify(task: str, case: dict[str, Any], text: str) -> dict[str, Any]:
    expected = reference(task, case)
    if task == "multilingual_cycle":
        words = re.findall(r"[^\W\d_]+(?:[’'-][^\W\d_]+)*", text, flags=re.UNICODE)
        plain = len(words) == 12 and len(text.strip().split()) == 12 and not re.search(r"[\n`]", text)
        candidates = [[lang for lang, vocabulary in LEXICON.items() if word.casefold() in vocabulary]
                      for word in words]
        cycle = bool(plain and all(len(options) == 1 and options[0] == ("pt", "de", "en")[i % 3]
                                   for i, options in enumerate(candidates)))
        return {"status": "format_pass" if plain else "format_fail", "format_pass": plain,
                "word_count": len(words), "lexicon_cycle_verified": cycle,
                "needs_human_review": True, "expected": "12 words cycling PT/DE/EN; meaning needs human review"}
    try:
        obj = _json_response(text)
    except (ValueError, TypeError):
        return {"status": "invalid_format", "passed": False, "expected": expected}
    if task in workflows.TASK_NAMES + cognition.TASK_NAMES:
        valid = isinstance(obj, dict) and obj.keys() == expected.keys()
        if valid and task in cognition.TASK_NAMES:
            valid = type(obj["answer"]) is type(expected["answer"])
        passed = valid and json.dumps(obj, sort_keys=True) == json.dumps(expected, sort_keys=True)
        return {"passed": passed, "expected": expected,
                "status": "pass" if passed else "incorrect" if valid else "invalid_format"}
    if task in hard_tasks.TASK_NAMES:
        return hard_tasks.verify(task, case, obj)
    if task == "queue_transform":
        if not (isinstance(obj, dict) and set(obj) == {"calls"} and isinstance(obj["calls"], list)
                and all(isinstance(item, str) for item in obj["calls"]) and len(obj["calls"]) <= 10):
            return {"status": "invalid_format", "passed": False, "expected": expected}
        state = list(case["initial"])
        for call in obj["calls"]:
            if call == "pop()":
                if not state:
                    return {"status": "invalid_action", "passed": False, "expected": expected}
                state.pop()
            elif re.fullmatch(r"push\((-?\d+)\)", call):
                state.insert(0, int(call[5:-1]))
            else:
                return {"status": "invalid_action", "passed": False, "expected": expected}
        passed = state == case["target"]
        return {"status": "pass" if passed else "incorrect", "passed": passed,
                "minimal": passed and len(obj["calls"]) == len(expected["shortest_calls"]),
                "final_queue": state, "expected": expected}
    fields = {"ledger_updates": ("balance", "rejected"), "evidence_selection": ("selected",),
              "calendar_constraints": ("start",), "string_transformation": ("result",),
              "rule_precedence": ("label",), "state_tracking": ("coin", "key", "map"),
              "dependency_scheduling": ("order",), "minimal_repair": ("result",),
              "counterexample": ("position",), "information_gathering": ("question",),
              "matrix_vector_multiplication": ("result",),
              "row_vector_matrix_multiplication_10x10": ("result",)}[task]
    valid = isinstance(obj, dict) and set(obj) == set(fields)
    if task == "ledger_updates":
        valid = valid and type(obj["balance"]) is int and isinstance(obj["rejected"], list) and all(type(x) is int for x in obj["rejected"])
    elif task == "evidence_selection":
        valid = valid and isinstance(obj["selected"], list) and all(type(x) is int for x in obj["selected"])
    elif task == "calendar_constraints":
        valid = valid and type(obj["start"]) is int
    elif task in ("string_transformation", "minimal_repair"):
        valid = valid and type(obj["result"]) is str
    elif task == "rule_precedence":
        valid = valid and type(obj["label"]) is str
    elif task == "state_tracking":
        valid = valid and all(obj[key] is None or type(obj[key]) is str for key in fields)
    elif task == "dependency_scheduling":
        valid = valid and isinstance(obj["order"], list) and all(type(x) is str for x in obj["order"])
    elif task == "counterexample":
        valid = valid and (obj["position"] is None or type(obj["position"]) is int)
    elif task == "information_gathering":
        valid = valid and type(obj["question"]) is int
    elif task == "matrix_vector_multiplication":
        valid = valid and isinstance(obj["result"], list) and len(obj["result"]) == 3 and all(
            type(value) is int for value in obj["result"])
    elif task == "row_vector_matrix_multiplication_10x10":
        valid = valid and isinstance(obj["result"], list) and len(obj["result"]) == 10 and all(
            type(value) is int for value in obj["result"])
    if not valid:
        return {"status": "invalid_format", "passed": False, "expected": expected}
    passed = obj == expected
    return {"status": "pass" if passed else "incorrect", "passed": passed, "expected": expected}
