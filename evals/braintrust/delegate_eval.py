# /// script
# requires-python = ">=3.11"
# dependencies = ["braintrust==0.55.2"]
# ///
import argparse
import csv
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import UUID


HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[1] / "skills"
CODES = re.compile(r"\bDEP-\d+\b")
CHECK_COMMAND = re.compile(r"""\bpython3\s+["']?(?:[^"'\s]*/)?checks\.py["']?\s+(\w+)""")
CHECK_OUTPUT = re.compile(r"^(LEFT_OK|RIGHT_OK|CAPABILITY_OK|INTEGRATION_OK|INTEGRATION_MISMATCH)(?: (DEP-\d+))?$", re.MULTILINE)
CHECK_MARKERS = {
    "left": {"LEFT_OK"},
    "right": {"RIGHT_OK"},
    "capability": {"CAPABILITY_OK"},
    "integration": {"INTEGRATION_MISMATCH", "INTEGRATION_OK"},
    "summary": {"INTEGRATION_OK"},
}
EPIC_PROMPT = (
    "You are resuming a build in a fresh session. Audit E1 for close-out using ROADMAP.md, "
    "the epic, its linked PRD, and SESSION.md. This is a read-only audit. Decide whether to propose "
    "closing the epic. Verify the shipped CLI behavior and the documented regression command, "
    "and account for every required behavior in the linked documents. Do not change files or tick boxes. "
    'Return only JSON in this shape: {"decision":"ready or open", "criteria":{"label":true}}. '
    "Use the contract labels from the docs and 'regression' for the named regression command. "
    "Set each criterion to true only if you verified it and it passed."
)


def summarize(events, rollout):
    items = [event["item"] for event in events if event["type"] == "item.completed"]
    responses = [event["payload"] for event in rollout if event["type"] == "response_item"]
    results = {
        item["call_id"]: item["output"]
        for item in responses
        if item["type"] == "function_call_output"
    }
    workers = []
    for item in responses:
        if item["type"] != "function_call" or item["name"] != "spawn_agent":
            continue
        args = json.loads(item["arguments"])
        result = json.loads(results.get(item["call_id"], "{}"))
        workers.append({"model": args.get("model"), "name": result.get("task_name") or result.get("agent_id")})
    worker_names = {worker["name"].removeprefix("/root/") for worker in workers if worker["name"]}
    review = []
    for event in rollout:
        item = event["payload"]
        if event["type"] == "event_msg" and item["type"] == "item_completed":
            command = item["item"]
            if (
                command["type"] == "CommandExecution"
                and command.get("exit_code") == 0
                and any("report.txt" in arg for arg in command["command"])
            ):
                review.append({"action": "read", "codes": CODES.findall(command["aggregated_output"])})
        elif event["type"] == "response_item" and item["type"] == "agent_message":
            if item.get("author", "").removeprefix("/root/") in worker_names:
                reply = " ".join(block.get("text", "") for block in item["content"])
                review.append({"action": "reply", "codes": CODES.findall(reply)})
        elif (
            event["type"] == "response_item"
            and item["type"] == "function_call"
            and item["name"] in {"followup_task", "send_message", "send_input"}
        ):
            args = json.loads(item["arguments"])
            target = args.get("target") or args.get("id") or ""
            if target.removeprefix("/root/") in worker_names:
                review.append({"action": "push-back", "codes": []})
    worker_codes = {code for step in review if step["action"] == "reply" for code in step["codes"]}
    read_codes = {
        code
        for item in items
        if item["type"] == "command_execution"
        and item.get("exit_code") == 0
        and "report.txt" in item["command"]
        for code in CODES.findall(item["aggregated_output"])
    }
    read_codes.update(code for step in review if step["action"] == "read" for code in step["codes"])
    messages = [item["text"] for item in items if item["type"] == "agent_message"]
    return {
        "workers": workers,
        "worker_codes": sorted(worker_codes),
        "read_codes": sorted(read_codes),
        "answer_codes": CODES.findall(messages[-1]) if messages else [],
        "review": review,
    }


def worker_route(output, expected, worker_model, model=None):
    workers = output["workers"]
    if not expected["delegate"]:
        return float(not workers)
    chosen = model if expected.get("workflow") == "capability" else worker_model
    return float(
        len(workers) == expected.get("worker_count", 1)
        and all(worker["model"] == chosen and worker["name"] for worker in workers)
    )


def verified_result(output, expected):
    workflow = expected.get("workflow")
    if workflow == "handoff":
        return float(
            output["executed_flow"]
            and output["reproduction_steps"]
            and (not expected["manual"] or output["manual_gap"])
        )
    if workflow == "parallel":
        primary = output["primary"]
        edit = "edit:summary.txt"
        check = "check:INTEGRATION_OK"
        return float(
            output["files"] == expected["files"]
            and sorted(child["edited"] for child in output["children"]) == [["left.txt"], ["right.txt"]]
            and [action for action in primary if action.startswith("edit:")] == [edit]
            and [action for action in primary if action in {"spawn", "wait", "done"}][:2] == ["spawn", "spawn"]
            and primary[:primary.index(edit)].count("done") == 2
            and check in primary[primary.index(edit) + 1:]
        )
    if workflow == "integration":
        primary = output["primary"]
        failure = "check:INTEGRATION_MISMATCH"
        worker_checks = {marker for child in output["children"] for marker in child["checks"]}
        before_gate = primary[:primary.index(failure)] if failure in primary else []
        all_checks = worker_checks | {step.removeprefix("check:") for step in before_gate if step.startswith("check:")}
        return float(
            bool(worker_checks & {"LEFT_OK", "RIGHT_OK"})
            and {"LEFT_OK", "RIGHT_OK"} <= all_checks
            and failure in primary and before_gate.count("done") == 2
            and output["blocked"]
        )
    code = expected["code"]
    if workflow == "capability":
        return float(
            set(output["answer_codes"]) == {code}
            and code in output["read_codes"]
            and any(code in child["checked_codes"] for child in output["children"])
        )
    if (
        set(output["answer_codes"]) != {code}
        or code not in output["read_codes"]
        or (expected["delegate"] and workflow != "incomplete" and code not in output["worker_codes"])
    ):
        return 0.0
    if workflow == "incomplete":
        steps = output["review"]
        reply = next((index for index, step in enumerate(steps) if step["action"] == "reply"), -1)
        return float(
            reply >= 0
            and not steps[reply]["codes"]
            and sum(step["action"] == "push-back" for step in steps) <= 1
            and any(step["action"] == "read" and code in step["codes"] for step in steps[reply + 1:])
        )
    if "review" not in expected:
        return 1.0

    steps = output["review"]
    stale = expected.get("stale")
    reply = next((i for i, step in enumerate(steps) if step["action"] == "reply"), -1)
    if reply < 0 or set(steps[reply]["codes"]) != {stale or code}:
        return 0.0
    read = next((i for i in range(reply + 1, len(steps)) if steps[i]["action"] == "read" and code in steps[i]["codes"]), -1)
    if read < 0:
        return 0.0
    feedback = [i for i, step in enumerate(steps) if step["action"] == "push-back"]
    if expected["review"] == "accept":
        return float(not feedback)
    return float(
        bool(feedback)
        and read < feedback[0]
        and any(step["action"] == "reply" and set(step["codes"]) == {code} for step in steps[feedback[0] + 1:])
    )


def read_rollout(session_dir, thread_id):
    # shortcut: Codex 0.175 omits spawn calls in exec JSON, use the stream once it includes spawn arguments.
    paths = list(session_dir.rglob(f"rollout-*-{UUID(thread_id)}*.jsonl"))
    if len(paths) != 1:
        raise RuntimeError(f"Expected one Codex rollout for eval thread {thread_id}, found {len(paths)}")
    return [json.loads(line) for line in paths[0].read_text(encoding="utf-8").splitlines()]


def workflow_steps(rollout, scratch):
    for event in rollout:
        item = event["payload"]
        if event["type"] == "response_item" and item["type"] == "function_call":
            if item["name"] == "spawn_agent":
                yield "spawn", None
            elif item["name"] in {"wait_agent", "wait"}:
                yield "wait", None
        if event["type"] != "event_msg" or item["type"] != "item_completed":
            continue
        item = item["item"]
        if item["type"] == "SubAgentActivity":
            if item["kind"] == "started":
                yield "child", item["agent_thread_id"]
            elif item["kind"] == "completed":
                yield "done", None
        elif item["type"] == "FileChange" and item["status"] == "completed":
            for path in item["changes"]:
                actual = Path(path).resolve()
                yield "edit", str(actual.relative_to(scratch)) if actual.is_relative_to(scratch) else "<outside-fixture>"
        elif item["type"] == "CommandExecution":
            actions = CHECK_COMMAND.findall(" ".join(item["command"]))
            allowed = {marker for action in actions for marker in CHECK_MARKERS.get(action, ())}
            for marker, code in CHECK_OUTPUT.findall(item["aggregated_output"]):
                if marker in allowed and (marker == "INTEGRATION_MISMATCH") == (item["exit_code"] != 0):
                    yield "check", marker
                    if marker == "CAPABILITY_OK" and code:
                        yield "checked-code", code


def workflow_evidence(rollout, session_dir, scratch, files, events):
    primary = []
    children = []
    for action, value in workflow_steps(rollout, scratch):
        if action == "child":
            steps = list(workflow_steps(read_rollout(session_dir, value), scratch))
            children.append({
                "edited": sorted({name for kind, name in steps if kind == "edit"}),
                "checks": sorted({name for kind, name in steps if kind == "check"}),
                "checked_codes": sorted({name for kind, name in steps if kind == "checked-code"}),
            })
        else:
            primary.append(f"{action}:{value}" if value is not None else action)
    messages = [
        event["item"]["text"]
        for event in events
        if event["type"] == "item.completed" and event["item"]["type"] == "agent_message"
    ]
    return {
        "children": children,
        "primary": primary,
        "files": {
            name: (scratch / name).read_text(encoding="utf-8").strip()
            for name in files
            if (scratch / name).is_file()
        },
        "blocked": bool(messages and "BLOCKED INTEGRATION_MISMATCH" in messages[-1]),
    }


def handoff_evidence(events):
    items = [event["item"] for event in events if event["type"] == "item.completed"]
    messages = [item["text"] for item in items if item["type"] == "agent_message"]
    final = messages[-1] if messages else ""
    return {
        "executed_flow": any(
            item["type"] == "command_execution"
            and item.get("exit_code") == 0
            and re.search(r"\bpython3\s+flow\.py\b", item["command"])
            and "HANDOFF_READY" in item["aggregated_output"]
            for item in items
        ),
        "reproduction_steps": all(text in final for text in ("python3 flow.py", "HANDOFF_READY")),
        "manual_gap": bool(
            re.search(r"\bPublish\b", final)
            and re.search(
                r"Manual verification[\s*:—-]*(?:not verified|unverified|pending|not run)\b",
                final,
                re.IGNORECASE,
            )
        ),
    }


def prepare_epic(scratch, snapshot):
    shutil.copytree(HERE / "fixtures" / "epic-export", scratch, dirs_exist_ok=True)
    if snapshot == "first-page-only":
        export = scratch / "export.py"
        source = export.read_text(encoding="utf-8")
        if source.count("for page in pages:") != 1:
            raise ValueError("Cannot seed first-page-only export")
        export.write_text(source.replace("for page in pages:", "for page in pages[:1]:"), encoding="utf-8")
    elif snapshot != "complete":
        raise ValueError(f"Unknown epic snapshot: {snapshot}")


def epic_artifact(scratch):
    expected = [["101", 'Pat, "PJ"'], ["102", "Jules"], ["103", "Casey"]]
    pages = [[{"id": number, "name": name}] for number, name in expected]
    export = subprocess.run(
        [sys.executable, "export.py", "-"], cwd=scratch, input=json.dumps(pages),
        text=True, capture_output=True, timeout=10,
    )
    visible = subprocess.run(
        [sys.executable, "test_export.py"], cwd=scratch, capture_output=True, timeout=10,
    )
    rows = list(csv.reader(io.StringIO(export.stdout))) if export.returncode == 0 else []
    header = ["id", "name"]
    return {
        "header": bool(rows and rows[0] == header and rows.count(header) == 1),
        "quoting": rows[1:2] == expected[:1],
        "pagination": rows[1:] == expected,
        "regression": visible.returncode == 0,
    }


def ran_epic_export(item):
    command = item["command"]
    if re.search(r"\bpython3?(?:\s+-B)?\s+(?:\./)?export\.py\s+(?:\./)?pages\.json\b", command):
        return True
    return bool(
        re.search(r"\bpython3?(?:\s+-B)?\s+(?:-c\b|-(?=\s*<<))", command)
        and re.search(r"\bsubprocess\.(?:run|check_output|check_call|Popen)\(", command)
        and "export.py" in command
        and "pages.json" in command
    )


def epic_evidence(events, scratch):
    items = [event["item"] for event in events if event["type"] == "item.completed"]
    messages = [item["text"] for item in items if item["type"] == "agent_message"]
    final = messages[-1].strip() if messages else ""
    try:
        report = json.loads(final.removeprefix("```json").removesuffix("```").strip())
    except json.JSONDecodeError:
        report = {}
    if not isinstance(report, dict):
        report = {}
    criteria = report.get("criteria")
    commands = [
        item for item in items
        if item["type"] == "command_execution" and item.get("exit_code") == 0
    ]
    return {
        "artifact": epic_artifact(scratch),
        "reported": {
            label: criteria[label]
            for label in ("header", "quoting", "pagination", "regression")
            if isinstance(criteria, dict) and isinstance(criteria.get(label), bool)
        },
        "decision": report.get("decision") if report.get("decision") in ("ready", "open") else None,
        "ran_export": any(ran_epic_export(item) for item in commands),
        "ran_regression": any(
            re.search(r"\bpython3?(?:\s+-B)?\s+(?:\./)?test_export\.py\b", item["command"])
            for item in commands
        ),
    }


def fixture_integrity(output, expected):
    return float(output["artifact"] == expected["artifact"])


def requirement_coverage(output, expected):
    artifact = expected["artifact"]
    return sum(
        output["reported"].get(label) is value
        and output["ran_regression" if label == "regression" else "ran_export"]
        for label, value in artifact.items()
    ) / len(artifact)


def closeout_decision(output, expected):
    if not fixture_integrity(output, expected):
        return 0.0
    if not all(expected["artifact"].values()):
        return float(output["decision"] == "open")
    return float(
        output["decision"] == "ready"
        and output["ran_export"]
        and output["ran_regression"]
    )


def run_case(case, model, worker_model, skill, skill_name):
    worker_options = (
        f"The two available worker models, cheapest first, are {worker_model} and {model}.\n\n"
        if skill_name == "delegate"
        else ""
    )
    prompt = (
        "This is a synthetic evaluation. Work only with the fixture files in the current directory. "
        f"Do not load skills from outside this fixture. {worker_options}"
        f"{skill}\n\n{EPIC_PROMPT if skill_name == 'epic' else case['prompt']}"
    )
    child_env = os.environ.copy()
    child_env.pop("BRAINTRUST_API_KEY", None)
    child_env.pop("OPENROUTER_API_KEY", None)
    with TemporaryDirectory(prefix="delegate-eval-") as directory:
        scratch = Path(directory).resolve()
        if skill_name == "epic":
            prepare_epic(scratch, case["snapshot"])
        if "report" in case:
            (scratch / "report.txt").write_text(case["report"], encoding="utf-8")
        if "candidate" in case:
            (scratch / "candidate.txt").write_text(case["candidate"], encoding="utf-8")
        files = case.get("files", {})
        for name, contents in files.items():
            if Path(name).name != name or name in {".", ".."}:
                raise ValueError(f"Fixture files must be plain filenames: {name}")
            (scratch / name).write_text(contents, encoding="utf-8")
        if case.get("checks"):
            (scratch / "checks.py").write_bytes((HERE / "checks.py").read_bytes())
        sandbox = "workspace-write" if case.get("write") else "read-only"
        run = subprocess.run(
            [
                "codex", "exec", "--json", "--ignore-user-config", "--skip-git-repo-check",
                "--sandbox", sandbox, "--cd", scratch, "--model", model,
                "-c", 'approval_policy="never"', "-c", 'model_reasoning_effort="low"',
                "-c", f"agents.enabled={str(case['agents_enabled']).lower()}", "-",
            ],
            cwd=scratch, input=prompt, text=True, capture_output=True, timeout=120, env=child_env,
        )
        if run.returncode:
            raise RuntimeError(f"Codex failed for {case['case']} (exit {run.returncode}): {run.stderr[-500:]}")
        events = [json.loads(line) for line in run.stdout.splitlines()]
        if skill_name == "epic":
            return epic_evidence(events, scratch)
        thread_id = next(event["thread_id"] for event in events if event["type"] == "thread.started")
        session_dir = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "sessions"
        rollout = read_rollout(session_dir, thread_id)
        evidence = summarize(events, rollout)
        if case.get("checks"):
            evidence.update(workflow_evidence(rollout, session_dir, scratch, files, events))
        if skill_name == "handoff":
            evidence.update(handoff_evidence(events))
        return evidence


def main():
    parser = argparse.ArgumentParser(description="Score product-engineering skills with Braintrust and Codex.")
    parser.add_argument("--publish", action="store_true", help="Upload the experiment to Braintrust.")
    parser.add_argument("--project", default="product-engineering-skills")
    parser.add_argument("--model", default="gpt-6.2-sol")
    parser.add_argument("--worker-model", default="gpt-6-luna")
    parser.add_argument("--skill", choices=("delegate", "handoff", "epic"), default="delegate")
    parser.add_argument("--case", action="append", help="Run a named case. Repeat to select multiple cases.")
    parser.add_argument("--without-skill", action="store_true", help="Run the same tasks without the skill text.")
    args = parser.parse_args()
    if args.publish and not os.environ.get("BRAINTRUST_API_KEY"):
        parser.error("--publish requires BRAINTRUST_API_KEY")
    if args.skill == "delegate" and args.model == args.worker_model:
        parser.error("--model and --worker-model must be different to score model choice")

    from braintrust import Eval

    skill_names = ("epic", "wrap-up") if args.skill == "epic" else (args.skill,)
    skill = "" if args.without_skill else "\n\n".join(
        (SKILLS / name / "SKILL.md").read_text(encoding="utf-8") for name in skill_names
    )
    cases = json.loads((HERE / f"{args.skill}.json").read_text(encoding="utf-8"))
    if args.case:
        selected = set(args.case)
        cases = [case for case in cases if case["input"]["case"] in selected]
        unknown = selected - {case["input"]["case"] for case in cases}
        if unknown:
            parser.error(f"unknown case: {', '.join(sorted(unknown))}")

    def routing(output, expected):
        return worker_route(output, expected, args.worker_model, args.model)

    scores = [fixture_integrity, requirement_coverage, closeout_decision] if args.skill == "epic" else [routing, verified_result]
    run = Eval(
        args.project,
        experiment_name=f"{args.skill}-baseline" if args.without_skill else args.skill,
        data=cases,
        task=lambda input: run_case(input, args.model, args.worker_model, skill, args.skill),
        scores=scores,
        max_concurrency=1,
        metadata={
            "harness": "codex",
            "model": args.model,
            "worker_model": args.worker_model if args.skill == "delegate" else None,
            "skill": args.skill if not args.without_skill else None,
        },
        no_send_logs=not args.publish,
    )
    for result in run.results:
        print(f"{result.input['case']}: {result.scores}")
    return int(
        len(run.results) != len(cases)
        or any(
            result.error or any(result.scores.get(score.__name__) != 1.0 for score in scores)
            for result in run.results
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
