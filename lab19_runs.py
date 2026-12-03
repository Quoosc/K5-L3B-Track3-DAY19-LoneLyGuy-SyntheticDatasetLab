"""Run the local model, score its original responses, and audit saved exports."""

import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener
from uuid import uuid4

from lab19 import (PROMPT_VERSION, SELF_CHECK_PROMPT_VERSION, VERIFIER_VERSION,
                   ScheduleEnv, _invalid_json_constant, make_prompt, verify)

ROOT = Path(__file__).resolve().parent
ORIGINAL_RUNS = ("smoke", "pilot", "main")
PROMPT_RUNS = ("prompt_baseline", "prompt_selfcheck")
RUNS = ORIGINAL_RUNS + PROMPT_RUNS
HTTP = build_opener(ProxyHandler({}))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def write_json(path, value):
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def write_text(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    try:
        temporary.write_text(content, encoding="utf-8", newline="\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_directory(run):
    return ROOT / "runs" / run


def config_for(run):
    config = read_json(run_directory(run) / "config.json")
    if (config["run"] != run or config["prompt_version"] not in (PROMPT_VERSION, SELF_CHECK_PROMPT_VERSION)
            or config["verifier_version"] != VERIFIER_VERSION):
        raise ValueError(f"{run}: config không khớp tên đợt hoặc phiên bản code.")
    return config


def task_for(config, seed):
    env = ScheduleEnv(config["session_count"], config["precedence_count"])
    return env.reset(seed)


def model_prompt(task, version=PROMPT_VERSION):
    return f"<|im_start|>user\n{make_prompt(task, version)}<|im_end|>\n<|im_start|>assistant\n"


def append_attempt(path, record):
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(record, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def request_json(url, payload=None, timeout=3):
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(url, data=body, headers={"Content-Type": "application/json"})
    with HTTP.open(request, timeout=timeout) as response:
        return json.load(response)


@contextmanager
def local_server(args, config):
    server = args.server.resolve(strict=True)
    weights = args.weights.resolve(strict=True)
    with weights.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != config["weights_sha256"]:
            raise ValueError("SHA-256 trọng số khác với config đã khóa.")
    log = ROOT / ".lab19-local" / f"server-{config['run']}.log"
    log.parent.mkdir(exist_ok=True)
    address = f"http://127.0.0.1:{args.port}"
    command = [str(server), "-m", str(weights), "--host", "127.0.0.1",
               "--port", str(args.port), "-ngl", "0", "-np", "1",
               "-c", str(config["context_size"]), "-t", str(config["threads"])]
    with log.open("ab") as stream, subprocess.Popen(
        command, stdout=stream, stderr=subprocess.STDOUT,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ) as process:
        try:
            deadline = time.monotonic() + 25
            while time.monotonic() < deadline and process.poll() is None:
                try:
                    health = request_json(address + "/health")
                except (URLError, TimeoutError):
                    time.sleep(0.3)
                    continue
                if health.get("status") == "ok" and process.poll() is None:
                    break
            else:
                raise RuntimeError(f"llama-server chưa sẵn sàng. Xem {log.relative_to(ROOT)}.")
            yield address
        finally:
            if process.poll() is None:
                process.terminate()


def generate(args):
    config = config_for(args.run)
    path = run_directory(args.run) / "raw.jsonl"
    previous = read_jsonl(path) if path.exists() else []
    already_run = {(row["seed"], row["trial"]) for row in previous
                   if args.run in PROMPT_RUNS or row["status"] == "response"}
    pending = [
        (seed, trial) for seed in config["seeds"]
        for trial in range(1, config["trials_per_seed"] + 1)
        if (seed, trial) not in already_run
    ]
    if not pending:
        print(f"{args.run}: mọi lượt cấu hình đã được xử lý.")
        return

    with local_server(args, config) as address:
        for seed, trial in pending:
            task = task_for(config, seed)
            version = config["prompt_version"]
            record = {
                "attempt_id": f"{args.run}-{seed}-{trial}-{uuid4().hex[:12]}",
                "task_id": f"{args.run}-{seed}", "seed": seed, "trial": trial,
                "task": task, "prompt": make_prompt(task, version), "sent_prompt": model_prompt(task, version),
                "model": config["model"], "model_seed": config["model_seed_base"] + seed * 100 + trial,
                "started_at": now(), "output": None,
            }
            payload = {**config["sampling"], "prompt": record["sent_prompt"], "seed": record["model_seed"]}
            try:
                response = request_json(address + "/completion", payload, timeout=90)
                output = response["content"]
                if not isinstance(output, str):
                    raise ValueError("Trường content không phải văn bản.")
                record.update(status="response", output=output, stop_type=response.get("stop_type"))
            except (OSError, KeyError, ValueError, KeyboardInterrupt) as error:
                record.update(status="infrastructure_error", error=f"{type(error).__name__}: {error}")
                if isinstance(error, KeyboardInterrupt):
                    raise
            finally:
                if "status" in record:
                    record["finished_at"] = now()
                    append_attempt(path, record)
            print(f"{record['attempt_id']} {record['status']}", flush=True)


def is_valid_json(output):
    try:
        json.loads(output, parse_constant=_invalid_json_constant)
    except (ValueError, RecursionError):
        return False
    return True


def summarize(run, config, rows):
    kept, rejected, infrastructure = [], [], []
    labels_by_task = {seed: Counter() for seed in config["seeds"]}
    ids, first_occurrence = set(), {}
    counts = Counter()
    first_fail_reasons = Counter()
    version = config["prompt_version"]

    for row in rows:
        attempt_id, seed, trial = row["attempt_id"], row["seed"], row["trial"]
        if not attempt_id or attempt_id in ids:
            raise ValueError(f"{run}: attempt_id trống hoặc trùng: {attempt_id}")
        ids.add(attempt_id)
        if seed not in labels_by_task or not 1 <= trial <= config["trials_per_seed"]:
            raise ValueError(f"{attempt_id}: seed hoặc lượt ngoài config.")
        task = task_for(config, seed)
        if (row["task_id"] != f"{run}-{seed}" or row["task"] != task
                or row["prompt"] != make_prompt(task, version)
                or row["sent_prompt"] != model_prompt(task, version)
                or row["model"] != config["model"]
                or row["model_seed"] != config["model_seed_base"] + seed * 100 + trial):
            raise ValueError(f"{attempt_id}: đề, prompt hoặc model khác với config.")

        exported = {key: row[key] for key in ("attempt_id", "task_id", "seed", "trial")}
        task_counts = labels_by_task[seed]
        if row["status"] == "infrastructure_error" and row["output"] is None:
            infrastructure.append({**exported, "error": row["error"]})
            task_counts["infrastructure_errors"] += 1
            continue
        if row["status"] != "response" or not isinstance(row["output"], str):
            raise ValueError(f"{attempt_id}: trạng thái không khớp output.")
        label, reason = verify(task, row["output"])
        counts[label] += 1
        task_counts[label] += 1
        if run in PROMPT_RUNS:
            counts["json_valid"] += is_valid_json(row["output"])
            if label == "FAIL":
                first_fail_reasons[reason] += 1
        if label == "PASS":
            schedule = sorted(json.loads(row["output"]))
            key = row["task_id"], tuple(map(tuple, schedule))
            if key not in first_occurrence:
                first_occurrence[key] = attempt_id
                kept.append({**exported, "task": task, "prompt": row["prompt"], "schedule": schedule})
                continue
            reason = f"duplicate_of={first_occurrence[key]}"
            counts["duplicates"] += 1
            task_counts["duplicates"] += 1
        rejected.append({**exported, "output": row["output"], "verifier": label, "reason": reason})

    responses = sum(row["status"] == "response" for row in rows)
    if not (len(rows) == responses + len(infrastructure)
            and responses == counts["PASS"] + counts["FAIL"]
            and len(kept) == counts["PASS"] - counts["duplicates"]
            and len(rejected) == counts["FAIL"] + counts["duplicates"] == responses - len(kept)):
        raise ValueError(f"{run}: đẳng thức đối soát không khớp.")

    summary = {
        "tasks_configured": len(config["seeds"]),
        "tasks_called": sum(bool(t) for t in labels_by_task.values()),
        "tasks_with_responses": sum(bool(t["PASS"] + t["FAIL"]) for t in labels_by_task.values()),
        "tasks_with_pass_and_fail": sum(bool(t["PASS"] and t["FAIL"]) for t in labels_by_task.values()),
        "calls": len(rows), "responses": responses, "infrastructure_errors": len(infrastructure),
        "pass": counts["PASS"], "fail": counts["FAIL"], "duplicates": counts["duplicates"],
        "kept": len(kept), "rejected": len(rejected),
        "pass_rate": counts["PASS"] / responses if responses else None,
        "by_seed": [
            {"seed": seed, "pass": t["PASS"], "fail": t["FAIL"], "duplicates": t["duplicates"],
             "infrastructure_errors": t["infrastructure_errors"]}
            for seed, t in labels_by_task.items()
        ],
    }
    if run in PROMPT_RUNS:
        summary.update(json_valid=counts["json_valid"],
                       json_valid_rate=counts["json_valid"] / responses if responses else None,
                       first_fail_reasons=dict(first_fail_reasons))
    return summary, kept, rejected, infrastructure


def exports_for(run):
    phases = ORIGINAL_RUNS if run == "main" else (run,)
    summaries = {}
    for phase in phases:
        summaries[phase], kept, rejected, infrastructure = summarize(
            phase, config_for(phase), read_jsonl(run_directory(phase) / "raw.jsonl")
        )
    return {"summary.json": summaries, "kept.jsonl": kept, "rejected.jsonl": rejected,
            "infrastructure_errors.jsonl": infrastructure}


def score_or_audit(run, audit):
    directory = ROOT / "data" if run == "main" else run_directory(run) / "scored"
    exports = exports_for(run)
    for filename, expected in exports.items():
        path = directory / filename
        if audit:
            actual = read_json(path) if path.suffix == ".json" else read_jsonl(path)
            if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
                raise ValueError(f"Audit lệch ở {path.relative_to(ROOT)}.")
        elif path.suffix == ".json":
            write_json(path, expected)
        else:
            write_text(path, "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in expected))
    print(f"{'AUDIT OK' if audit else 'SCORE OK'} {run}")
    print(json.dumps(exports["summary.json"], ensure_ascii=False))


def compare_prompts():
    baseline, selfcheck = (config_for(run) for run in PROMPT_RUNS)
    if (baseline["prompt_version"], selfcheck["prompt_version"]) != (PROMPT_VERSION, SELF_CHECK_PROMPT_VERSION):
        raise ValueError("Phiên bản prompt không khớp thiết kế thí nghiệm.")
    arm_keys = {"run", "prompt_version"}
    if ({k: v for k, v in baseline.items() if k not in arm_keys}
            != {k: v for k, v in selfcheck.items() if k not in arm_keys}):
        raise ValueError("Hai cấu hình đối chứng khác nhau ngoài prompt.")

    planned = [(seed, trial) for seed in baseline["seeds"]
               for trial in range(1, baseline["trials_per_seed"] + 1)]
    results, observed = {}, []
    for run, config in zip(PROMPT_RUNS, (baseline, selfcheck)):
        raw = read_jsonl(run_directory(run) / "raw.jsonl")
        if [(row["seed"], row["trial"]) for row in raw] != planned:
            raise ValueError(f"{run}: log phải có đúng một lần gọi cho mỗi lượt đã chốt.")
        results[run], kept, rejected, _ = summarize(run, config, raw)
        labels = {row["attempt_id"]: "PASS" for row in kept}
        labels.update({row["attempt_id"]: row["verifier"] for row in rejected})
        observed.append([labels.get(row["attempt_id"], "infrastructure_error") for row in raw])

    main_fail_reasons = Counter(row["reason"] for row in exports_for("main")["rejected.jsonl"]
                                if row["verifier"] == "FAIL")
    paired = Counter(f"{old}->{new}" for old, new in zip(*observed))
    print(json.dumps({"main_first_fail_reasons": main_fail_reasons, "runs": results,
                      "paired_outcomes": paired}, ensure_ascii=True, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("compare-prompts")
    for name in ("generate", "score", "audit"):
        command = commands.add_parser(name)
        command.add_argument("--run", required=True, choices=RUNS)
        if name == "generate":
            command.add_argument("--server", type=Path, required=True)
            command.add_argument("--weights", type=Path, required=True)
            command.add_argument("--port", type=int, default=18119)
    args = parser.parse_args()
    try:
        if args.command == "generate":
            generate(args)
        elif args.command == "compare-prompts":
            compare_prompts()
        else:
            score_or_audit(args.run, audit=args.command == "audit")
    except (OSError, RuntimeError, ValueError, KeyError) as error:
        parser.exit(1, f"{error}\n")
