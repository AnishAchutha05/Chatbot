from fastapi import Header


def get_workspace_id(x_workspace_id: str | None = Header(default=None, alias="X-Workspace-Id")) -> str:
    # Development-only scoping. In production this should come from authenticated user/session context.
    value = (x_workspace_id or "local-workspace").strip()
    return value or "local-workspace"
