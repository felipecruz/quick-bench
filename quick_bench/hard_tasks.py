"""Small generated tasks with exact reference answers and no model-based judging."""
import heapq
import json
import random

TASK_NAMES = (
    "retroactive_state_correction",
    "final_rule_precedence",
    "minimum_counterexample",
    "precedence_feasibility",
    "conditional_shortest_route",
    "mode_switch_string_machine",
)

DESCRIPTIONS = {
    "retroactive_state_correction": "Replay moves after an earlier event is corrected",
    "final_rule_precedence": "Stop when a final rule matches",
    "minimum_counterexample": "Find the smallest number satisfying A but violating B, or null",
    "precedence_feasibility": "Find the first valid order or detect a dependency cycle",
    "conditional_shortest_route": "Find a shortest route with an edge disabled after a trigger",
    "mode_switch_string_machine": "Switch between copying and swapping letters, then keep odd positions",
}


def make_case(task: str, index: int) -> dict:
    rng = random.Random(9100 + 100 * TASK_NAMES.index(task) + index)
    if task == "retroactive_state_correction":
        if index == 0:
            return {"id": index,
                    "events": [{"move": "A", "to": "blue"}, {"swap": ["A", "B"]},
                               {"move": "C", "to": "red"}],
                    "correction": {"event": 1,
                                   "replacement": {"move": "A", "to": "green"}}}
        boxes = ["red", "blue", "green"]
        old_box = boxes[index % 3]
        new_box = boxes[(index + 1) % 3]
        for _ in range(100):
            events = [{"move": "A", "to": old_box}]
            for _step in range(5):
                if rng.randrange(2):
                    events.append({"move": rng.choice("ABC"), "to": rng.choice(boxes)})
                else:
                    events.append({"swap": rng.sample(list("ABC"), 2)})
            case = {"id": index, "events": events,
                    "correction": {"event": 1, "replacement": {"move": "A", "to": new_box}}}
            original = {**case, "correction": {"event": 1, "replacement": events[0]}}
            if reference(task, case) != reference(task, original):
                return case
        raise RuntimeError("Could not generate a material correction")
    if task == "final_rule_precedence":
        value = 12 if index == 0 else rng.randint(1, 40)
        if index == 0:
            rules = [{"if": "even", "label": "even", "final": False},
                     {"if": "greater than 10", "label": "large", "final": True},
                     {"if": "divisible by 3", "label": "div3", "final": False}]
        else:
            predicates = ["even", "odd", "divisible by 3", "divisible by 4",
                          "greater than 15", "less than 20"]
            rules = [{"if": rng.choice(predicates), "label": f"r{i}",
                      "final": i == 2 and index % 2 == 0} for i in range(1, 6)]
        return {"id": index, "value": value, "rules": rules}
    if task == "minimum_counterexample":
        if index == 0:
            return {"id": index, "low": 0, "high": 30,
                    "a_mod": 4, "a_rem": 2, "b_mod": 3, "b_rem": 2}
        a_mod = rng.randint(2, 6)
        a_rem = rng.randrange(a_mod)
        b_mod = a_mod if index % 4 == 3 else rng.randint(2, 6)
        b_rem = a_rem if index % 4 == 3 else rng.randrange(b_mod)
        return {"id": index, "low": rng.randint(0, 5), "high": rng.randint(20, 35),
                "a_mod": a_mod, "a_rem": a_rem, "b_mod": b_mod, "b_rem": b_rem}
    if task == "precedence_feasibility":
        if index == 0:
            edges = [["A", "B"], ["B", "C"], ["C", "A"]]
        else:
            order = rng.sample(list("ABCDE"), 5)
            edges = [[order[i], order[j]] for i in range(5) for j in range(i + 1, 5)
                     if rng.random() < .32]
            if index % 2:
                edges += [[order[i], order[i + 1]] for i in range(4)]
                edges.append([order[-1], order[0]])
            edges = sorted({tuple(edge) for edge in edges})
            edges = [list(edge) for edge in edges]
        return {"id": index, "edges": edges}
    if task == "conditional_shortest_route":
        edges = [["A", "B"], ["A", "C"], ["B", "D"], ["B", "E"],
                 ["C", "D"], ["C", "E"], ["D", "F"], ["E", "F"],
                 ["C", "B"], ["E", "D"]]
        if index > 0:
            additions = [["B", "C"], ["D", "E"], ["E", "B"], ["C", "F"]]
            edges += rng.sample(additions, index % 3)
            shuffled = rng.sample(list("BCDE"), 4)
            rename = dict(zip("BCDE", shuffled))
            edges = [[rename.get(a, a), rename.get(b, b)] for a, b in edges]
        case = {"id": index, "start": "A", "goal": "F", "edges": edges,
                "trigger": "Z", "forbidden": ["Z", "Z"]}
        baseline = reference(task, case)["path"]
        return {**case, "trigger": baseline[1], "forbidden": baseline[-2:]}
    if task == "mode_switch_string_machine":
        if index == 0:
            source = "ab#abba#ba"
        else:
            chars = [rng.choice("aabbb") for _ in range(rng.randint(9, 15))]
            for position in rng.sample(range(1, len(chars) - 1), 2 + index % 3):
                chars[position] = "#"
            source = "".join(chars)
        return {"id": index, "source": source}
    raise ValueError(f"Unknown task: {task}")


def prompt(task: str, case: dict) -> str:
    if task == "retroactive_state_correction":
        def describe(event):
            if "move" in event:
                return f'Move {event["move"]} to the {event["to"]} box.'
            a, b = event["swap"]
            return f"Swap the locations of {a} and {b}."

        events = "\n".join(f"{i}. {describe(e)}" for i, e in enumerate(case["events"], 1))
        fix = case["correction"]
        return (
            "A starts in the red box, B in the blue box and C in the green box.\n"
            "A box can hold several objects. The original log reads as follows.\n"
            f'{events}\nReplace step {fix["event"]} with this instruction: {describe(fix["replacement"])}\n'
            "Replay the corrected log from the start. Where is each object now?\n"
            'Return only a JSON object with keys "A", "B" and "C" and lowercase box colors as values.'
        )
    if task == "final_rule_precedence":
        rules = "\n".join(f'{i}. If the number is {r["if"]}, use "{r["label"]}".'
                          + (" [final]" if r["final"] else "")
                          for i, r in enumerate(case["rules"], 1))
        return (
            f'The number is {case["value"]}. Start with the label "base".\n'
            "Check the rules in order. Each match replaces the previous label.\n"
            "Stop only if a rule marked [final] matches or you reach the end.\n"
            f'{rules}\nReturn only a JSON object with the final label under "label".'
        )
    if task == "minimum_counterexample":
        return (
            f'Consider the integers from {case["low"]} through {case["high"]}, including both ends.\n'
            'Find the smallest integer that meets both conditions.\n'
            f'1. Dividing it by {case["a_mod"]} leaves a remainder of {case["a_rem"]}.\n'
            f'2. Dividing it by {case["b_mod"]} leaves a remainder other than {case["b_rem"]}.\n'
            'Return only a JSON object with "x" set to that integer or null if none exists.'
        )
    if task == "precedence_feasibility":
        return (
            "Can you schedule tasks A, B, C, D and E exactly once each?\n"
            f'Each pair means the first task must finish before the second.\n{json.dumps(case["edges"])}\n'
            "If several schedules work, choose the one that comes first alphabetically\n"
            "when you compare them from left to right.\n"
            'Return only a JSON object with "order" set to the array of task IDs\n'
            'or the string "impossible" if no schedule works.'
        )
    if task == "conditional_shortest_route":
        a, b = case["forbidden"]
        roads = ", ".join(f"{x}→{y}" for x, y in case["edges"])
        return (
            f'Find a route from {case["start"]} to {case["goal"]} using the fewest one-way roads.\n'
            f'Roads: {roads}\n'
            f'As soon as you reach {case["trigger"]}, the road {a}→{b} closes for the rest of your trip.\n'
            "You may revisit places. For equally short routes, choose the first alphabetically\n"
            "when you compare the stops from left to right.\n"
            'Return only a JSON object with "path" set to an array of stops including both\n'
            'endpoints, or null if the destination is unreachable.'
        )
    if task == "mode_switch_string_machine":
        return (
            f'Read "{case["source"]}" from left to right. Start in copy mode.\n'
            "In copy mode, write each letter as it is. In swap mode, write b for a and a for b.\n"
            "Each # switches between the two modes. Never write the # itself.\n"
            "After processing the whole string, keep only letters in positions 1, 3, 5 and so on.\n"
            'Return only a JSON object with the remaining string under "result".'
        )
    raise ValueError(f"Unknown task: {task}")


def _matches(value: int, predicate: str) -> bool:
    if predicate == "even":
        return value % 2 == 0
    if predicate == "odd":
        return value % 2 == 1
    if predicate.startswith("divisible by "):
        return value % int(predicate.removeprefix("divisible by ")) == 0
    if predicate.startswith("greater than "):
        return value > int(predicate.removeprefix("greater than "))
    if predicate.startswith("less than "):
        return value < int(predicate.removeprefix("less than "))
    raise ValueError(predicate)


def reference(task: str, case: dict) -> dict:
    if task == "retroactive_state_correction":
        state = {"A": "red", "B": "blue", "C": "green"}
        events = list(case["events"])
        events[case["correction"]["event"] - 1] = case["correction"]["replacement"]
        for event in events:
            if "move" in event:
                state[event["move"]] = event["to"]
            else:
                a, b = event["swap"]
                state[a], state[b] = state[b], state[a]
        return state
    if task == "final_rule_precedence":
        label = "base"
        for rule in case["rules"]:
            if _matches(case["value"], rule["if"]):
                label = rule["label"]
                if rule["final"]:
                    break
        return {"label": label}
    if task == "minimum_counterexample":
        return {"x": next((x for x in range(case["low"], case["high"] + 1)
                           if x % case["a_mod"] == case["a_rem"]
                           and x % case["b_mod"] != case["b_rem"]), None)}
    if task == "precedence_feasibility":
        remaining = set("ABCDE")
        order = []
        while remaining:
            ready = [x for x in remaining if all(b != x or a not in remaining
                                                for a, b in case["edges"])]
            if not ready:
                return {"order": "impossible"}
            chosen = min(ready)
            order.append(chosen)
            remaining.remove(chosen)
        return {"order": order}
    if task == "conditional_shortest_route":
        neighbors = {node: sorted(b for a, b in case["edges"] if a == node) for node in "ABCDEF"}
        start = case["start"]
        heap = [(0, (start,), start, start == case["trigger"])]
        seen = set()
        while heap:
            distance, path, node, triggered = heapq.heappop(heap)
            state = (node, triggered)
            if state in seen:
                continue
            seen.add(state)
            if node == case["goal"]:
                return {"path": list(path)}
            for next_node in neighbors[node]:
                if triggered and [node, next_node] == case["forbidden"]:
                    continue
                heapq.heappush(heap, (distance + 1, path + (next_node,),
                                      next_node, triggered or next_node == case["trigger"]))
        return {"path": None}
    if task == "mode_switch_string_machine":
        mode = 0
        emitted = []
        for char in case["source"]:
            if char == "#":
                mode = 1 - mode
            else:
                emitted.append(char if mode == 0 else ("b" if char == "a" else "a"))
        return {"result": "".join(emitted[::2])}
    raise ValueError(f"Unknown task: {task}")


def verify(task: str, case: dict, answer: object) -> dict:
    expected = reference(task, case)
    if task == "retroactive_state_correction":
        valid = isinstance(answer, dict) and set(answer) == {"A", "B", "C"} and all(
            type(answer[key]) is str and answer[key] in {"red", "blue", "green"}
            for key in "ABC")
    elif task == "final_rule_precedence":
        valid = isinstance(answer, dict) and set(answer) == {"label"} and type(answer["label"]) is str
    elif task == "minimum_counterexample":
        valid = isinstance(answer, dict) and set(answer) == {"x"} and (
            answer["x"] is None or type(answer["x"]) is int)
    elif task == "precedence_feasibility":
        valid = isinstance(answer, dict) and set(answer) == {"order"} and (
            answer["order"] == "impossible" or
            isinstance(answer["order"], list) and len(answer["order"]) == 5
            and all(type(value) is str for value in answer["order"]))
    elif task == "conditional_shortest_route":
        valid = isinstance(answer, dict) and set(answer) == {"path"} and (
            answer["path"] is None or isinstance(answer["path"], list)
            and all(type(value) is str for value in answer["path"]))
    elif task == "mode_switch_string_machine":
        valid = isinstance(answer, dict) and set(answer) == {"result"} and type(answer["result"]) is str
    else:
        raise ValueError(f"Unknown task: {task}")
    if not valid:
        return {"status": "invalid_format", "passed": False, "expected": expected}
    passed = answer == expected
    return {"status": "pass" if passed else "incorrect", "passed": passed, "expected": expected}
