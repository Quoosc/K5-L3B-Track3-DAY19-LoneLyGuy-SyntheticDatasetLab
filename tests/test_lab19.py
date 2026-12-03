import json
from itertools import product
import unittest

from lab19 import SELF_CHECK, SELF_CHECK_PROMPT_VERSION, ScheduleEnv, _make_task, make_prompt, verify
from lab19_runs import RUNS, config_for, is_valid_json, model_prompt, summarize, task_for


EXAMPLE = {
    "slots": [1, 2, 3, 4],
    "allowed": {"A": [1, 3], "B": [2, 4], "C": [2, 3, 4]},
    "before": [["A", "B"]],
}
EXPECTED_EXAMPLE_SCHEDULES = {(1, 2, 3), (1, 2, 4), (1, 4, 2), (1, 4, 3), (3, 4, 2)}


class VerifierTests(unittest.TestCase):
    def test_all_64_example_assignments_against_five_known_solutions(self):
        cases = list(product(range(1, 5), repeat=3))
        self.assertEqual(len(cases), 64)
        counts = {"PASS": 0, "FAIL": 0}
        for slots in cases:
            output = json.dumps(list(zip("ABC", slots)))
            expected = "PASS" if slots in EXPECTED_EXAMPLE_SCHEDULES else "FAIL"
            with self.subTest(slots=slots, output=output):
                label, reason = verify(EXAMPLE, output)
                counts[label] += 1
                self.assertEqual(label, expected, reason)
        self.assertEqual(counts, {"PASS": 5, "FAIL": 59})

    def test_two_distinct_feasible_schedules(self):
        self.assertEqual(verify(EXAMPLE, '[["A",1],["B",2],["C",4]]')[0], "PASS")
        self.assertEqual(verify(EXAMPLE, '[["C",2],["B",4],["A",3]]')[0], "PASS")

    def test_collision_with_all_slots_individually_allowed(self):
        output = '[["A",1],["B",2],["C",2]]'
        observed = verify(EXAMPLE, output)
        self.assertEqual(observed, ("FAIL", "Buổi B và C trùng phòng ở ca 2."))

    def test_precedence_violation(self):
        self.assertEqual(verify(EXAMPLE, '[["A",3],["B",2],["C",4]]'),
                         ("FAIL", "Buổi A phải diễn ra trước B."))

    def test_missing_repeated_and_unknown_names(self):
        cases = [('[["A",1],["B",2]]', "Thiếu buổi C"),
                 ('[["A",1],["A",3],["B",2],["C",4]]', "Lặp mã buổi A"),
                 ('[["D",1],["B",2],["C",4]]', "Mã buổi ở cặp 1 không hợp lệ"),
                 ('[[["A"],1],["B",2],["C",4]]', "Mã buổi ở cặp 1 không hợp lệ")]
        for output, reason in cases:
            with self.subTest(output=output):
                label, message = verify(EXAMPLE, output)
                self.assertEqual(label, "FAIL")
                self.assertIn(reason, message)

    def test_slot_outside_allowed_and_noninteger(self):
        self.assertEqual(verify(EXAMPLE, '[["A",2],["B",4],["C",3]]'),
                         ("FAIL", "Ca 2 không thuộc tập cho phép của buổi A."))
        for value in ("true", "1.0", '"1"', "null"):
            with self.subTest(value=value):
                self.assertEqual(verify(EXAMPLE, f'[["A",{value}],["B",2],["C",4]]'),
                                 ("FAIL", "Ca của buổi A phải là số nguyên."))

    def test_invalid_json_shapes_and_extra_text(self):
        for output in ("", "  ", "[", "{}", "[null]", '[["A",1,3]]',
                       "[[NaN,1]]", '[["A",1],["B",2],["C",4]] thanks',
                       '```json\n[["A",1],["B",2],["C",4]]\n```'):
            with self.subTest(output=output):
                label, reason = verify(EXAMPLE, output)
                self.assertEqual(label, "FAIL")
                self.assertTrue(reason)


class EnvironmentTests(unittest.TestCase):
    def test_generated_task_accepts_two_distinct_schedules_through_step(self):
        env = ScheduleEnv()
        task = env.reset(3)
        names = list(task["allowed"])
        feasible = []
        for slots in product(*task["allowed"].values()):
            selected = dict(zip(names, slots))
            if len(set(slots)) == len(slots) and all(selected[a] < selected[b] for a, b in task["before"]):
                feasible.append(json.dumps(list(selected.items())))
        self.assertGreaterEqual(len(feasible), 2)
        for output in feasible[:2]:
            self.assertEqual(env.reset(3), task)
            self.assertFalse(env.done)
            self.assertIsNone(env.output)
            self.assertIsNone(env.result)
            self.assertEqual(env.step(output)[0], "PASS")
            self.assertEqual(env.output, output)
            self.assertTrue(env.done)
            with self.assertRaises(RuntimeError):
                env.step(output)

    def test_reference_passes_for_each_experiment_seed(self):
        for run in RUNS:
            config = config_for(run)
            for seed in config["seeds"]:
                with self.subTest(run=run, seed=seed):
                    task, reference = _make_task(seed, config["session_count"], config["precedence_count"])
                    self.assertEqual(verify(task, json.dumps(reference))[0], "PASS")
                    self.assertNotIn("reference", task)
                    self.assertNotIn(json.dumps(reference), make_prompt(task, config["prompt_version"]))

    def test_selfcheck_adds_only_one_instruction(self):
        baseline = model_prompt(EXAMPLE)
        improved = model_prompt(EXAMPLE, SELF_CHECK_PROMPT_VERSION)
        self.assertEqual(improved.count(SELF_CHECK), 1)
        self.assertEqual(improved.replace(SELF_CHECK + "\n", ""), baseline)


class ScoringTests(unittest.TestCase):
    def test_valid_json_metric_is_independent_of_schedule_validity(self):
        for output in ("null", "false", "{}", '[["A",1]]'):
            with self.subTest(output=output):
                self.assertTrue(is_valid_json(output))
                self.assertEqual(verify(EXAMPLE, output)[0], "FAIL")
        for output in ("", "[", "[NaN]", "[Infinity]", "```json\n[]\n```"):
            with self.subTest(output=output):
                self.assertFalse(is_valid_json(output))

    def test_duplicate_reordered_pairs_and_infrastructure_are_counted(self):
        config = config_for("smoke")
        config = {**config, "seeds": [3], "trials_per_seed": 5}
        task = task_for(config, 3)
        # These are hand-written test fixtures. They never enter the run logs.
        outputs = ['[["A",2],["B",3],["C",1]]', '[ ["C",1], ["B",3], ["A",2] ]',
                   '[["A",2],["B",4],["C",1]]', "", None]
        rows = [
            {"attempt_id": str(i), "task_id": "test-3", "seed": 3, "trial": i,
             "model": config["model"], "model_seed": config["model_seed_base"] + 300 + i,
             "task": task, "prompt": make_prompt(task), "sent_prompt": model_prompt(task),
             "status": "response" if output is not None else "infrastructure_error",
             "output": output, "error": "test timeout"}
            for i, output in enumerate(outputs, 1)
        ]
        summary, kept, rejected, infrastructure = summarize("test", config, rows)
        self.assertEqual([row["attempt_id"] for row in kept], ["1", "3"])
        self.assertEqual(rejected[0]["reason"], "duplicate_of=1")
        self.assertEqual(rejected[1]["verifier"], "FAIL")
        self.assertEqual(infrastructure[0]["attempt_id"], "5")
        self.assertEqual((summary["calls"], summary["responses"], summary["pass_rate"]), (5, 4, 0.75))
        self.assertEqual(summary["tasks_with_pass_and_fail"], 1)


if __name__ == "__main__":
    unittest.main()
