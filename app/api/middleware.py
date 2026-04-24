from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send


class AuthMiddleware:
    def __init__(self, app: ASGIApp, admin_key: str, read_key: str):
        self.app = app
        self.admin_key = admin_key
        self.read_key = read_key

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive)
        auth_header = request.headers.get("Authorization", "")
        key = auth_header.removeprefix("Bearer ")

        if not key:
            response = JSONResponse(status_code=401, content={"detail": "missing authorization header"})
            await response(scope, receive, send)
            return

        if key == self.admin_key:
            scope["state"] = {**scope.get("state", {}), "role": "admin"}
        elif key == self.read_key:
            scope["state"] = {**scope.get("state", {}), "role": "reader"}
        else:
            response = JSONResponse(status_code=403, content={"detail": "invalid API key"})
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)


def require_admin(request: Request):
    role = getattr(request.state, "role", None)
    if role != "admin":
        raise HTTPException(status_code=403, detail="admin access required")
