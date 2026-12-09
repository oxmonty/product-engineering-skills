import json
import unittest

from delegate_eval import summarize, verified_result, worker_route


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


if __name__ == "__main__":
    unittest.main()
