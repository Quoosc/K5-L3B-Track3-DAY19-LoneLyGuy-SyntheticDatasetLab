"""Seeded scheduling environment for a single practical classroom."""

import json
import random
from copy import deepcopy
from itertools import combinations

PROMPT_VERSION = "vi-v1"
SELF_CHECK_PROMPT_VERSION = "vi-v2-selfcheck"
SELF_CHECK = (
    "Trước khi xuất JSON, hãy tự kiểm tra lịch: mỗi mã buổi xuất hiện đúng một lần, "
    "ca của mỗi buổi thuộc tập cho phép, các buổi không trùng ca và mọi quan hệ trước–sau đều đúng."
)
VERIFIER_VERSION = "strict-json-v1"


def _make_task(seed, session_count=3, precedence_count=1):
    """Plant a feasible schedule and return it separately for tests."""
    rng = random.Random(seed)
    slots = list(range(1, session_count + 2))
    names = list("ABCDE"[:session_count])
    reference = dict(zip(names, rng.sample(slots, session_count)))
    allowed = {
        name: sorted([slot, rng.choice([other for other in slots if other != slot])])
        for name, slot in reference.items()
    }
    ordered_names = sorted(reference, key=reference.get)
    candidates = list(combinations(ordered_names, 2))
    before = [list(pair) for pair in rng.sample(candidates, precedence_count)]
    task = {"slots": slots, "allowed": allowed, "before": before}
    return task, list(map(list, reference.items()))


class ScheduleEnv:
    def __init__(self, session_count=3, precedence_count=1):
        self.session_count = session_count
        self.precedence_count = precedence_count
        self.task = None
        self.done = False
        self.output = None
        self.result = None

    def reset(self, seed):
        self.task, _ = _make_task(seed, self.session_count, self.precedence_count)
        self.done = False
        self.output = None
        self.result = None
        return deepcopy(self.task)

    def step(self, output):
        if self.task is None or self.done:
            raise RuntimeError("Gọi reset(seed) trước khi nộp lịch mới.")
        self.result = verify(self.task, output)
        self.output = output
        self.done = True
        return self.result


def _invalid_json_constant(value):
    raise ValueError(f"hằng {value} ngoài chuẩn JSON")


def verify(task, output):
    """Return (PASS/FAIL, reason) for the entire response, with a first error."""
    if not isinstance(output, str) or not output.strip():
        return "FAIL", "Phản hồi rỗng hoặc không phải văn bản."
    try:
        pairs = json.loads(output, parse_constant=_invalid_json_constant)
    except (ValueError, RecursionError):
        return "FAIL", "Phản hồi không phải một giá trị JSON hợp lệ."
    if not isinstance(pairs, list):
        return "FAIL", "Lịch phải là một mảng JSON."

    chosen = {}
    occupied = {}
    for index, pair in enumerate(pairs, 1):
        if not isinstance(pair, list) or len(pair) != 2:
            return "FAIL", f"Cặp {index} phải có đúng hai phần tử."
        name, slot = pair
        if not isinstance(name, str) or name not in task["allowed"]:
            return "FAIL", f"Mã buổi ở cặp {index} không hợp lệ."
        if name in chosen:
            return "FAIL", f"Lặp mã buổi {name}."
        if type(slot) is not int:
            return "FAIL", f"Ca của buổi {name} phải là số nguyên."
        if slot not in task["allowed"][name]:
            return "FAIL", f"Ca {slot} không thuộc tập cho phép của buổi {name}."
        if slot in occupied:
            first, second = sorted((occupied[slot], name))
            return "FAIL", f"Buổi {first} và {second} trùng phòng ở ca {slot}."
        chosen[name] = slot
        occupied[slot] = name

    missing = sorted(task["allowed"].keys() - chosen.keys())
    if missing:
        return "FAIL", f"Thiếu buổi {', '.join(missing)}."
    for first, second in task["before"]:
        if chosen[first] >= chosen[second]:
            return "FAIL", f"Buổi {first} phải diễn ra trước {second}."
    return "PASS", "Lịch thỏa mọi ràng buộc."


def make_prompt(task, version=PROMPT_VERSION):
    slots = ", ".join(map(str, task["slots"]))
    lines = [
        f"Xếp lịch cho một phòng thực hành có các ca {slots}.",
        "Xếp mỗi buổi đúng một lần, mỗi ca tối đa một buổi.",
        "Ca được phép của từng buổi:",
    ]
    for name, allowed in task["allowed"].items():
        lines.append(f"- {name}: {', '.join(map(str, allowed))}.")
    for first, second in task["before"]:
        lines.append(f"- Ca của {first} phải nhỏ hơn ca của {second}.")
    if version == SELF_CHECK_PROMPT_VERSION:
        lines.append(SELF_CHECK)
    lines.append(
        'Chỉ trả một mảng JSON, mỗi phần tử là ["mã buổi", số ca nguyên]. '
        "Không dùng Markdown và không giải thích."
    )
    return "\n".join(lines)


if __name__ == "__main__":
    from lab19_runs import main

    main()
