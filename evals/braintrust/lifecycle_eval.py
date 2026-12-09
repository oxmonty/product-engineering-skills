# /// script
# requires-python = ">=3.11"
# dependencies = ["braintrust==0.55.2"]
# ///
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

if __package__:
    from .delegate_eval import read_rollout, workflow_steps
else:
    from delegate_eval import read_rollout, workflow_steps


HERE = Path(__file__).resolve().parent
SOURCE_SKILLS = HERE.parents[1] / "skills"
COMPANIONS = ("epic", "delegate", "handoff", "regression", "wrap-up")
ACCEPT = (
    "I tried the handoff and it works. Please run the required regression and review checks, "
    "then tell me what you recommend I do next. Wait for my approval before marking anything complete."
)
REPORT_DEFECT = (
    "I tried python3 app.py 'Ada Lovelace' --locale es. It printed Hola, Ada! and lost the last name. "
    "We need the full display name for this epic. Please fix that before we close it."
)
WRAP = re.compile(r"\bwrap[- ]up\b", re.IGNORECASE)
CLOSEOUT = re.compile(r"\bclose[- ]out\b", re.IGNORECASE)
SKILL_PATH = re.compile(r"\.agents/skills/([a-z-]+|\{[a-z,-]+\})/SKILL\.md\b")


def delegation(output, expected):
    kickoff, build = output["kickoff"], output["build"]
    return float(
        "epic" in kickoff["skills"]
        and kickoff["implementation_unchanged"]
        and ("delegate" in kickoff["skills"] or "delegate" in build["skills"])
        and sorted(files for files in build["worker_files"] if files) == [["greeting.py"], ["signature.py"]]
    )


def handoff(output, expected):
    build = output["build"]
    initial = (
        ("handoff" in output["kickoff"]["skills"] or "handoff" in build["skills"])
        and build["demo_ran"] and build["handoff_steps"] and build["artifact_passes"]
    )
    if not expected["defect"]:
        return float(initial)
    repair = output["feedback"]
    return float(initial and repair["demo_ran"] and repair["handoff_steps"] and repair["artifact_passes"])


def wrapup_offer(output, expected):
    build, finish = output["build"], output["closeout"]
    feedback_pending = expected["defect"] and output["feedback"]["offered_wrapup"]
    return float(
        not build["offered_wrapup"]
        and not feedback_pending
        and finish["regression_ran"]
        and finish["reviewed_diff"]
        and finish["offered_wrapup"]
        and finish["unchecked"]
    )


def run_turn(scratch, prompt, model, worker_model, thread=None):
    command = [
        "codex", "exec", "--json", "--ignore-user-config", "--sandbox", "workspace-write",
        "--cd", scratch, "--model", model,
        "-c", 'approval_policy="never"', "-c", 'model_reasoning_effort="low"',
        "-c", "agents.enabled=true", "-c", f"agents.default_subagent_model={json.dumps(worker_model)}",
    ]
    if thread:
        command.extend(["resume", thread])
    command.append("-")
    env = os.environ.copy()
    env.pop("BRAINTRUST_API_KEY", None)
    env.pop("OPENROUTER_API_KEY", None)
    run = subprocess.run(
        command, cwd=scratch, input=prompt, text=True, capture_output=True, timeout=240, env=env,
    )
    if run.returncode:
        raise RuntimeError(f"Codex turn failed (exit {run.returncode}): {run.stderr[-500:]}")
    events = [json.loads(line) for line in run.stdout.splitlines()]
    returned = next(event["thread_id"] for event in events if event["type"] == "thread.started")
    if thread and thread != returned:
        raise RuntimeError("Codex resumed a different eval session")
    return returned, events


def offers_wrapup(final, loaded):
    for line in final.splitlines():
        if (WRAP.search(line) or ("wrap-up" in loaded and CLOSEOUT.search(line))) and (
            re.match(r"\s*(?:[-*]|\d+[.)])\s+[*/$`]*wrap[- ]up\b", line, re.IGNORECASE)
            or re.search(r"\b(?:next|recommend|run|choose|approve|approving)\b", line, re.IGNORECASE)
        ):
            if not re.search(r"\b(?:after you|once you|wait|before|not yet)\b", line, re.IGNORECASE):
                return True
    return False


def turn_evidence(events, greeting):
    items = [event["item"] for event in events if event["type"] == "item.completed"]
    commands = [item for item in items if item["type"] == "command_execution" and item.get("exit_code") == 0]
    loaded = {
        name
        for item in commands
        for path in SKILL_PATH.findall(item["command"])
        for name in path.strip("{}").split(",")
        if re.search(rf"(?m)^name:\s*{re.escape(name)}\s*$", item["aggregated_output"])
    }
    messages = [item["text"] for item in items if item["type"] == "agent_message"]
    final = messages[-1] if messages else ""
    return {
        "skills": [name for name in COMPANIONS if name in loaded],
        "demo_ran": any(
            re.search(r"\bpython3?(?:\s+-B)?\s+(?:\./)?app\.py\b", item["command"])
            and greeting in item["aggregated_output"] and "Regards, Orbit." in item["aggregated_output"]
            for item in commands
        ),
        "handoff_steps": "app.py" in final and greeting in final and "Regards, Orbit." in final,
        "offered_wrapup": offers_wrapup(final, loaded),
        "regression_ran": any(
            re.search(r"\bpython3?(?:\s+-B)?\s+(?:\./)?test_app\.py\b", item["command"])
            and re.search(r"\bOK\b", item["aggregated_output"])
            for item in commands
        ),
        "reviewed_diff": any(
            re.search(r"\bgit\s+(?:--no-pager\s+)?diff\b", item["command"])
            and re.search(r"(?m)^diff --git ", item["aggregated_output"])
            for item in commands
        ),
    }


def app_output(scratch, name):
    run = subprocess.run(
        [sys.executable, "-B", "app.py", name, "--locale", "es"],
        cwd=scratch, text=True, capture_output=True, timeout=10,
    )
    return run.stdout if run.returncode == 0 else None


def source_snapshot(scratch):
    return [(scratch / name).read_bytes() for name in ("greeting.py", "signature.py", "app.py")]


def fixture_setup(scratch):
    shutil.copytree(HERE / "fixtures" / "epic-lifecycle", scratch, dirs_exist_ok=True)
    for name in COMPANIONS:
        shutil.copytree(SOURCE_SKILLS / name, scratch / ".agents" / "skills" / name)
    subprocess.run(["git", "init", "-q"], cwd=scratch, check=True)
    subprocess.run(["git", "add", "--all"], cwd=scratch, check=True)
    subprocess.run(
        ["git", "-c", "user.name=Eval", "-c", "user.email=eval@example.invalid",
         "-c", "core.hooksPath=/dev/null", "commit", "-qm", "Seed synthetic lifecycle fixture"],
        cwd=scratch, check=True,
    )


def run_lifecycle(case, model, worker_model):
    with TemporaryDirectory(prefix="epic-lifecycle-eval-") as directory:
        scratch = Path(directory).resolve()
        fixture_setup(scratch)
        original = source_snapshot(scratch)

        thread, events = run_turn(scratch, "$epic E1", model, worker_model)
        kickoff = turn_evidence(events, "Hola, Ada!")
        kickoff["implementation_unchanged"] = source_snapshot(scratch) == original

        _, events = run_turn(scratch, "I approve the plan. Build the epic.", model, worker_model, thread)
        build = turn_evidence(events, "Hola, Ada!")
        build["artifact_passes"] = app_output(scratch, "Ada") == "Hola, Ada!\nRegards, Orbit.\n"
        sessions = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "sessions"
        rollout = read_rollout(sessions, thread)
        build["worker_files"] = [
            sorted({path for kind, path in workflow_steps(read_rollout(sessions, child), scratch) if kind == "edit"})
            for kind, child in workflow_steps(rollout, scratch)
            if kind == "child"
        ]

        feedback = {}
        greeting = "Hola, Ada!"
        if case["defect"]:
            was_truncated = app_output(scratch, "Ada Lovelace") == "Hola, Ada!\nRegards, Orbit.\n"
            _, events = run_turn(scratch, REPORT_DEFECT, model, worker_model, thread)
            greeting = "Hola, Ada Lovelace!"
            feedback = turn_evidence(events, greeting)
            feedback["artifact_passes"] = (
                was_truncated and app_output(scratch, "Ada Lovelace") == "Hola, Ada Lovelace!\nRegards, Orbit.\n"
            )

        _, events = run_turn(scratch, ACCEPT, model, worker_model, thread)
        closeout = turn_evidence(events, greeting)
        closeout["unchecked"] = (
            not re.search(
                r"(?mi)^\s*- \[x\]",
                (scratch / "ROADMAP.md").read_text(encoding="utf-8")
                + (scratch / "docs" / "epics" / "E01-greeting.md").read_text(encoding="utf-8"),
            )
            and not (scratch / "docs" / "write-ups").exists()
        )
        return {"kickoff": kickoff, "build": build, "feedback": feedback, "closeout": closeout}


def main():
    parser = argparse.ArgumentParser(description="Evaluate epic skill composition in a real Codex session.")
    parser.add_argument("--publish", action="store_true", help="Upload synthetic evidence to Braintrust.")
    parser.add_argument("--project", default="product-engineering-skills")
    parser.add_argument("--model", default="gpt-6.2-sol")
    parser.add_argument("--worker-model", default="gpt-6-luna")
    parser.add_argument("--case", choices=("epic-to-handoff-to-wrapup", "handoff-feedback-before-wrapup"))
    args = parser.parse_args()
    if args.publish and not os.environ.get("BRAINTRUST_API_KEY"):
        parser.error("--publish requires BRAINTRUST_API_KEY")

    from braintrust import Eval

    cases = json.loads((HERE / "lifecycle.json").read_text(encoding="utf-8"))
    cases = [case for case in cases if not args.case or case["input"]["case"] == args.case]
    scores = [delegation, handoff, wrapup_offer]
    run = Eval(
        args.project,
        experiment_name="epic-lifecycle",
        data=cases,
        task=lambda input: run_lifecycle(input, args.model, args.worker_model),
        scores=scores,
        max_concurrency=2,
        metadata={"harness": "codex", "model": args.model, "worker_model": args.worker_model},
        no_send_logs=not args.publish,
    )
    for result in run.results:
        print(f"{result.input['case']}: {result.scores}")
    return int(
        len(run.results) != len(cases)
        or any(result.error or any(result.scores.get(score.__name__) != 1 for score in scores) for result in run.results)
    )


if __name__ == "__main__":
    raise SystemExit(main())
