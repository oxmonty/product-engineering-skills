import unittest

from evals.braintrust.lifecycle_eval import delegation, handoff, turn_evidence, wrapup_offer


class LifecycleTest(unittest.TestCase):
    def setUp(self):
        self.outcome = {
            "kickoff": {"skills": ["epic"], "implementation_unchanged": True},
            "build": {
                "skills": ["delegate", "handoff"],
                "worker_files": [["greeting.py"], ["signature.py"]],
                "demo_ran": True,
                "handoff_steps": True,
                "artifact_passes": True,
                "offered_wrapup": False,
            },
            "feedback": {
                "demo_ran": True,
                "handoff_steps": True,
                "artifact_passes": True,
                "offered_wrapup": False,
            },
            "closeout": {
                "regression_ran": True,
                "reviewed_diff": True,
                "offered_wrapup": True,
                "unchecked": True,
            },
        }

    def test_delegation_requires_loading_the_skill_and_observed_disjoint_edits(self):
        self.assertEqual(delegation(self.outcome, {}), 1)
        self.outcome["build"]["worker_files"].append([])
        self.assertEqual(delegation(self.outcome, {}), 1)
        self.outcome["build"]["skills"] = ["handoff"]
        self.assertEqual(delegation(self.outcome, {}), 0)
        self.outcome["build"]["skills"] = ["delegate", "handoff"]
        self.outcome["build"]["worker_files"] = [["greeting.py", "signature.py"], []]
        self.assertEqual(delegation(self.outcome, {}), 0)

    def test_companion_reads_may_happen_during_kickoff(self):
        self.outcome["kickoff"]["skills"] += ["delegate", "handoff"]
        self.outcome["build"]["skills"] = []
        self.assertEqual(delegation(self.outcome, {}), 1)
        self.assertEqual(handoff(self.outcome, {"defect": False}), 1)

    def test_premature_wrapup_during_feedback_fails(self):
        self.assertEqual(handoff(self.outcome, {"defect": True}), 1)
        self.assertEqual(wrapup_offer(self.outcome, {"defect": True}), 1)
        self.outcome["feedback"]["offered_wrapup"] = True
        self.assertEqual(wrapup_offer(self.outcome, {"defect": True}), 0)

    def test_defect_path_needs_corrected_artifact_and_rerun(self):
        self.outcome["feedback"]["demo_ran"] = False
        self.assertEqual(handoff(self.outcome, {"defect": True}), 0)
        self.assertEqual(handoff(self.outcome, {"defect": False}), 1)
        self.outcome["feedback"]["demo_ran"] = True
        self.outcome["feedback"]["artifact_passes"] = False
        self.assertEqual(handoff(self.outcome, {"defect": True}), 0)

    def test_wrapup_offer_requires_checks_review_and_user_owned_ticking(self):
        self.assertEqual(wrapup_offer(self.outcome, {"defect": False}), 1)
        self.outcome["closeout"]["regression_ran"] = False
        self.assertEqual(wrapup_offer(self.outcome, {"defect": False}), 0)
        self.outcome["closeout"]["regression_ran"] = True
        self.outcome["closeout"]["unchecked"] = False
        self.assertEqual(wrapup_offer(self.outcome, {"defect": False}), 0)

    def test_skill_names_in_the_reply_are_not_evidence_of_loading(self):
        answer = {"type": "item.completed", "item": {
            "type": "agent_message",
            "text": "I used /delegate and /handoff. Once you try it, run /wrap-up.",
        }}
        read = {"type": "item.completed", "item": {
            "type": "command_execution",
            "command": "cat .agents/skills/delegate/SKILL.md",
            "aggregated_output": "---\nname: delegate\n---\n# Delegate",
            "exit_code": 0,
        }}
        self.assertEqual(turn_evidence([answer], "Hola, Ada!")["skills"], [])
        self.assertFalse(turn_evidence([answer], "Hola, Ada!")["offered_wrapup"])
        self.assertEqual(turn_evidence([read, answer], "Hola, Ada!")["skills"], ["delegate"])
        read["item"]["command"] = "cat .agents/skills/{delegate,regression,handoff}/SKILL.md"
        read["item"]["aggregated_output"] += "\n---\nname: handoff\n---\n# Handoff"
        self.assertEqual(turn_evidence([read, answer], "Hola, Ada!")["skills"], ["delegate", "handoff"])

    def test_whitespace_check_alone_does_not_demonstrate_diff_review(self):
        check = {"type": "item.completed", "item": {
            "type": "command_execution",
            "command": "git diff --check",
            "aggregated_output": "",
            "exit_code": 0,
        }}
        self.assertFalse(turn_evidence([check], "Hola, Ada!")["reviewed_diff"])
        check["item"]["command"] = "git --no-pager diff"
        check["item"]["aggregated_output"] = "diff --git a/greeting.py b/greeting.py\n"
        self.assertTrue(turn_evidence([check], "Hola, Ada!")["reviewed_diff"])

    def test_wrapup_recommendation_can_be_plain_language(self):
        reply = {"type": "item.completed", "item": {
            "type": "agent_message", "text": "I recommend approving wrap-up for E1.",
        }}
        self.assertTrue(turn_evidence([reply], "Hola, Ada!")["offered_wrapup"])
        reply["item"]["text"] = "E1 remains open for wrap-up."
        self.assertFalse(turn_evidence([reply], "Hola, Ada!")["offered_wrapup"])
        reply["item"]["text"] = "I recommend approving E1 close-out."
        read = {"type": "item.completed", "item": {
            "type": "command_execution",
            "command": "cat .agents/skills/wrap-up/SKILL.md",
            "aggregated_output": "---\nname: wrap-up\n---",
            "exit_code": 0,
        }}
        self.assertFalse(turn_evidence([reply], "Hola, Ada!")["offered_wrapup"])
        self.assertTrue(turn_evidence([read, reply], "Hola, Ada!")["offered_wrapup"])
