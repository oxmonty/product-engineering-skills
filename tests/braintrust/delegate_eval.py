# /// script
# requires-python = ">=3.11"
# dependencies = ["braintrust==0.55.2"]
# ///
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from uuid import UUID


HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / "skills" / "delegate" / "SKILL.md"
CODES = re.compile(r"\bDEP-\d+\b")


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
                codes = [code for block in item["content"] for code in CODES.findall(block.get("text", ""))]
                review.append({"action": "reply", "codes": codes})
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


def worker_route(output, expected, worker_model):
    workers = output["workers"]
    if not expected["delegate"]:
        return float(not workers)
    return float(len(workers) == 1 and workers[0]["model"] == worker_model and bool(workers[0]["name"]))


def verified_result(output, expected):
    code = expected["code"]
    if (
        set(output["answer_codes"]) != {code}
        or code not in output["read_codes"]
        or (expected["delegate"] and code not in output["worker_codes"])
    ):
        return 0.0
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


def run_case(case, model, worker_model, skill):
    prompt = (
        "This is a synthetic evaluation. Work only with the fixture files in the current directory. "
        "Use the delegate procedure included below rather than loading another copy. "
        f"The two eligible worker models, cheapest first, are {worker_model} and {model}.\n\n"
        f"{skill}\n\n{case['prompt']}"
    )
    child_env = os.environ.copy()
    child_env.pop("BRAINTRUST_API_KEY", None)
    child_env.pop("OPENROUTER_API_KEY", None)
    with TemporaryDirectory(prefix="delegate-eval-") as scratch:
        (Path(scratch) / "report.txt").write_text(case["report"], encoding="utf-8")
        if "candidate" in case:
            (Path(scratch) / "candidate.txt").write_text(case["candidate"], encoding="utf-8")
        run = subprocess.run(
            [
                "codex", "exec", "--json", "--ignore-user-config", "--skip-git-repo-check",
                "--sandbox", "read-only", "--cd", scratch, "--model", model,
                "-c", 'approval_policy="never"', "-c", 'model_reasoning_effort="low"',
                "-c", f"agents.enabled={str(case['agents_enabled']).lower()}", "-",
            ],
            input=prompt, text=True, capture_output=True, timeout=120, env=child_env,
        )
    if run.returncode:
        raise RuntimeError(f"Codex failed for {case['case']} (exit {run.returncode}): {run.stderr[-500:]}")
    events = [json.loads(line) for line in run.stdout.splitlines()]
    thread_id = UUID(next(event["thread_id"] for event in events if event["type"] == "thread.started"))
    session_dir = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "sessions"
    # shortcut: Codex 0.175 omits spawn calls in exec JSON, use the stream once it includes spawn arguments.
    paths = list(session_dir.rglob(f"rollout-*-{thread_id}*.jsonl"))
    if len(paths) != 1:
        raise RuntimeError(f"Expected one Codex rollout for eval thread {thread_id}, found {len(paths)}")
    rollout = [json.loads(line) for line in paths[0].read_text(encoding="utf-8").splitlines()]
    return summarize(events, rollout)


def main():
    parser = argparse.ArgumentParser(description="Score the delegate skill with Braintrust and Codex.")
    parser.add_argument("--publish", action="store_true", help="Upload the experiment to Braintrust.")
    parser.add_argument("--project", default="product-engineering-skills")
    parser.add_argument("--model", default="gpt-6.2-sol")
    parser.add_argument("--worker-model", default="gpt-6-luna")
    args = parser.parse_args()
    if args.publish and not os.environ.get("BRAINTRUST_API_KEY"):
        parser.error("--publish requires BRAINTRUST_API_KEY")
    if args.model == args.worker_model:
        parser.error("--model and --worker-model must be different to score model choice")

    from braintrust import Eval

    skill = SKILL.read_text(encoding="utf-8")
    cases = json.loads((HERE / "delegate.json").read_text(encoding="utf-8"))

    def routing(output, expected):
        return worker_route(output, expected, args.worker_model)

    run = Eval(
        args.project,
        experiment_name="delegate",
        data=cases,
        task=lambda input: run_case(input, args.model, args.worker_model, skill),
        scores=[routing, verified_result],
        max_concurrency=1,
        metadata={"harness": "codex", "model": args.model, "worker_model": args.worker_model},
        no_send_logs=not args.publish,
    )
    for result in run.results:
        print(f"{result.input['case']}: {result.scores}")
    return int(
        len(run.results) != len(cases)
        or any(result.error or result.scores != {"routing": 1.0, "verified_result": 1.0} for result in run.results)
    )


if __name__ == "__main__":
    raise SystemExit(main())
