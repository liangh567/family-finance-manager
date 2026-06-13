from typing import Mapping


class AuthorizationError(PermissionError):
    pass


READ_ACTIONS = {"query", "report"}
WRITE_ACTIONS = {
    "onboard",
    "confirm",
    "adjust",
    "reverse",
    "configure",
    "run_daily",
}


def authorize(open_id: str, action: str, roles: Mapping[str, str]) -> str:
    role = roles.get(open_id)
    if role not in {"admin", "reader"}:
        raise AuthorizationError("User is not in the household allowlist")
    if action in READ_ACTIONS:
        return role
    if action in WRITE_ACTIONS and role == "admin":
        return role
    raise AuthorizationError(f"Role {role} cannot perform {action}")
