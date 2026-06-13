from typing import Iterable, List


class InvalidTransition(ValueError):
    pass


TRANSITIONS = {
    "PREVIEWED": {"CONFIRMED"},
    "CONFIRMED": {"APPLYING"},
    "APPLYING": {"COMPLETED", "RECOVERY_REQUIRED"},
    "RECOVERY_REQUIRED": {"APPLYING"},
    "COMPLETED": {"COMPLETED"},
}


class OperationTracker:
    def __init__(
        self,
        operation_id: str,
        status: str = "PREVIEWED",
        completed_steps: Iterable[str] = (),
    ) -> None:
        self.operation_id = operation_id
        self.status = status
        self.completed_steps: List[str] = list(dict.fromkeys(completed_steps))

    def transition(self, new_status: str) -> None:
        if new_status not in TRANSITIONS.get(self.status, set()):
            raise InvalidTransition(f"{self.status} -> {new_status} is not allowed")
        self.status = new_status

    def complete_step(self, step: str) -> bool:
        if self.status != "APPLYING":
            raise InvalidTransition("Steps may only complete while APPLYING")
        if step in self.completed_steps:
            return False
        self.completed_steps.append(step)
        return True

    def remaining_steps(self, ordered_steps: Iterable[str]) -> List[str]:
        return [step for step in ordered_steps if step not in self.completed_steps]
