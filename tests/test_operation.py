import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from operation import InvalidTransition, OperationTracker


class OperationTrackerTest(unittest.TestCase):
    def test_happy_path_and_duplicate_completion_are_idempotent(self):
        tracker = OperationTracker("FM-20260613-0001")

        tracker.transition("CONFIRMED")
        tracker.transition("APPLYING")
        self.assertTrue(tracker.complete_step("transaction"))
        self.assertFalse(tracker.complete_step("transaction"))
        tracker.transition("COMPLETED")
        tracker.transition("COMPLETED")

        self.assertEqual("COMPLETED", tracker.status)
        self.assertEqual(["transaction"], tracker.completed_steps)

    def test_partial_failure_can_resume_from_last_step(self):
        tracker = OperationTracker("FM-20260613-0002")
        tracker.transition("CONFIRMED")
        tracker.transition("APPLYING")
        tracker.complete_step("transaction")
        tracker.transition("RECOVERY_REQUIRED")

        self.assertEqual(
            ["cash", "position", "operation_log"],
            tracker.remaining_steps(
                ["transaction", "cash", "position", "operation_log"]
            ),
        )

        tracker.transition("APPLYING")
        self.assertEqual("APPLYING", tracker.status)

    def test_invalid_transition_is_rejected(self):
        tracker = OperationTracker("FM-20260613-0003")

        with self.assertRaises(InvalidTransition):
            tracker.transition("COMPLETED")


if __name__ == "__main__":
    unittest.main()
