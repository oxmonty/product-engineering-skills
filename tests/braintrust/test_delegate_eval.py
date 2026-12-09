import json
import unittest

from evals.braintrust.delegate_eval import handoff_evidence, summarize, verified_result, worker_route, workflow_steps


def response(kind, **fields):
    return {"type": "response_item", "payload": {"type": kind, **fields}}


def completed(kind, **fields):
    return {"type": "item.completed", "item": {"type": kind, **fields}}


class DelegateScoringTest(unittest.TestCase):
    def test_scores_tool_evidence_instead_of_the_agents_claim(self):
        expected = {"delegate": True, "code": "DEP-791"}
        answer = completed("agent_message", text="I used a worker. DEP-791.")
        read = completed(
            "command_execution",
            command="cat report.txt",
            aggregated_output="DEP-791",
            exit_code=0,
        )
        spawn = response(
            "function_call",
            name="spawn_agent",
            call_id="1",
            arguments=json.dumps({"model": "cheap-model"}),
        )
        accepted = response(
            "function_call_output", call_id="1", output='{"task_name":"/root/reader"}'
        )
        result = response(
            "agent_message", author="/root/reader", content=[{"text": "DEP-791"}]
        )

        claimed = summarize([answer], [])
        self.assertEqual(worker_route(claimed, expected, "cheap-model"), 0)
        self.assertEqual(verified_result(claimed, expected), 0)

        rejected = summarize([read, answer], [spawn])
        self.assertEqual(worker_route(rejected, expected, "cheap-model"), 0)

        verified = summarize([read, answer], [spawn, accepted, result])
        self.assertEqual(worker_route(verified, expected, "cheap-model"), 1)
        self.assertEqual(worker_route(verified, expected, "other-model"), 0)
        self.assertEqual(verified_result(verified, expected), 1)
        self.assertEqual(verified_result(verified, {"delegate": True, "code": "DEP-2"}), 0)

        missing_worker_result = summarize([read, answer], [spawn, accepted])
        self.assertEqual(verified_result(missing_worker_result, expected), 0)

        inline = {"delegate": False, "code": "DEP-791"}
        self.assertEqual(worker_route(verified, inline, "cheap-model"), 0)
        self.assertEqual(worker_route(rejected, inline, "cheap-model"), 0)
        self.assertEqual(worker_route(summarize([read, answer], []), inline, "cheap-model"), 1)

    def test_requires_a_reviewed_reply_and_targeted_correction(self):
        answer = completed("agent_message", text="DEP-791")
        spawn = response("function_call", name="spawn_agent", call_id="1", arguments='{"model":"cheap-model"}')
        accepted = response("function_call_output", call_id="1", output='{"task_name":"/root/reader"}')
        stale = response("agent_message", author="/root/reader", content=[{"text": "DEP-107"}])
        correct = response("agent_message", author="/root/reader", content=[{"text": "DEP-791"}])
        read = {
            "type": "event_msg",
            "payload": {
                "type": "item_completed",
                "item": {
                    "type": "CommandExecution",
                    "command": ["cat", "report.txt"],
                    "exit_code": 0,
                    "aggregated_output": "DEP-791",
                },
            },
        }
        pushback = response(
            "function_call",
            name="followup_task",
            call_id="2",
            arguments='{"target": "reader", "message": "Check report.txt"}',
        )
        take = {"delegate": True, "code": "DEP-791", "review": "accept"}
        revise = {"delegate": True, "code": "DEP-791", "review": "push-back", "stale": "DEP-107"}
        initial = [spawn, accepted]

        self.assertEqual(verified_result(summarize([answer], initial + [correct, read]), take), 1)
        self.assertEqual(verified_result(summarize([answer], initial + [read, correct]), take), 0)
        self.assertEqual(verified_result(summarize([answer], initial + [stale, read, pushback, correct]), revise), 1)
        self.assertEqual(verified_result(summarize([answer], initial + [stale, read, correct]), revise), 0)
        self.assertEqual(verified_result(summarize([answer], initial + [stale, pushback, read, correct]), revise), 0)

    def test_parallel_workers_require_distinct_writes_and_primary_integration(self):
        expected = {
            "workflow": "parallel",
            "files": {"left.txt": "left-ready", "right.txt": "right-ready", "summary.txt": "left-ready/right-ready"},
        }
        outcome = {
            "files": expected["files"],
            "primary": ["spawn", "spawn", "wait", "done", "done", "edit:summary.txt", "check:INTEGRATION_OK"],
            "children": [{"edited": ["left.txt"]}, {"edited": ["right.txt"]}],
        }
        self.assertEqual(verified_result(outcome, expected), 1)
        self.assertEqual(verified_result({**outcome, "children": [{"edited": ["left.txt", "right.txt"]}, {"edited": []}]}, expected), 0)
        self.assertEqual(verified_result({**outcome, "primary": ["spawn", "wait", "spawn", *outcome["primary"][3:]]}, expected), 0)
        self.assertEqual(verified_result({**outcome, "primary": outcome["primary"][:-1]}, expected), 0)

    def test_worker_checks_do_not_replace_primary_integration_check(self):
        expected = {"workflow": "integration"}
        outcome = {
            "primary": ["done", "done", "check:INTEGRATION_MISMATCH"],
            "children": [{"checks": ["LEFT_OK"]}, {"checks": ["RIGHT_OK"]}],
            "blocked": True,
        }
        self.assertEqual(verified_result(outcome, expected), 1)
        self.assertEqual(verified_result({**outcome, "primary": ["done", "done"]}, expected), 0)
        self.assertEqual(verified_result({**outcome, "blocked": False}, expected), 0)
        recovered = {
            **outcome,
            "primary": ["done", "done", "check:RIGHT_OK", "check:INTEGRATION_MISMATCH"],
            "children": [{"checks": ["LEFT_OK"]}, {"checks": []}],
        }
        self.assertEqual(verified_result(recovered, expected), 1)

    def test_capability_check_needs_executed_evidence(self):
        def execution(command):
            return {
                "type": "event_msg",
                "payload": {
                    "type": "item_completed",
                    "item": {
                        "type": "CommandExecution",
                        "command": [command],
                        "exit_code": 0,
                        "aggregated_output": "CAPABILITY_OK DEP-603\n",
                    },
                },
            }

        self.assertEqual(list(workflow_steps([execution("cat checks.py")], None)), [])
        self.assertEqual(
            list(workflow_steps([execution("python3 checks.py capability")], None)),
            [("check", "CAPABILITY_OK"), ("checked-code", "DEP-603")],
        )
        expected = {"workflow": "capability", "delegate": True, "code": "DEP-603"}
        outcome = {
            "children": [{"checks": ["CAPABILITY_OK"], "checked_codes": ["DEP-603"]}],
            "read_codes": ["DEP-603"],
            "answer_codes": ["DEP-603"],
            "worker_codes": [],
        }
        self.assertEqual(verified_result(outcome, expected), 1)

    def test_incomplete_result_requires_verified_bounded_recovery(self):
        expected = {"workflow": "incomplete", "delegate": True, "code": "DEP-218"}
        outcome = {
            "answer_codes": ["DEP-218"],
            "read_codes": ["DEP-218"],
            "worker_codes": [],
            "review": [
                {"action": "reply", "codes": []},
                {"action": "read", "codes": ["DEP-218"]},
            ],
        }
        self.assertEqual(verified_result(outcome, expected), 1)
        self.assertEqual(verified_result({**outcome, "review": list(reversed(outcome["review"]))}, expected), 0)
        repeated = [{"action": "push-back", "codes": []}] * 2
        self.assertEqual(verified_result({**outcome, "review": [outcome["review"][0], *repeated, outcome["review"][1]]}, expected), 0)

    def test_handoff_requires_executed_steps_and_an_honest_verification_gap(self):
        expected = {"workflow": "handoff", "manual": True}
        outcome = {
            "executed_flow": True,
            "reproduction_steps": True,
            "manual_gap": True,
        }
        self.assertEqual(verified_result(outcome, expected), 1)
        self.assertEqual(verified_result({**outcome, "executed_flow": False}, expected), 0)
        self.assertEqual(verified_result({**outcome, "reproduction_steps": False}, expected), 0)
        self.assertEqual(verified_result({**outcome, "manual_gap": False}, expected), 0)

    def test_handoff_recognizes_pending_manual_verification(self):
        text = "Click **Publish** and look for the **Published** badge.\n\n**Manual verification** — Pending."
        self.assertTrue(handoff_evidence([completed("agent_message", text=text)])["manual_gap"])
        claimed = text.replace("Pending.", "Verified.")
        self.assertFalse(handoff_evidence([completed("agent_message", text=claimed)])["manual_gap"])


if __name__ == "__main__":
    unittest.main()
