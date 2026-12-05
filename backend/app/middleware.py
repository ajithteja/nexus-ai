import logging
import re
import time
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.logging_config import request_id_var

logger = logging.getLogger("app.access")

HEADER = "x-request-id"
# Only trust a client-supplied id if it looks harmless (stops log injection / huge values).
_SAFE_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def request_id_middleware(app: ASGIApp) -> ASGIApp:
    """Pure ASGI middleware as a function (like an Express middleware factory).

    Takes the next app and returns a new app that assigns a request id, exposes it,
    and logs one access line.
    """

    async def middleware(scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await app(scope, receive, send)
            return

        incoming = Headers(scope=scope).get(HEADER, "")
        request_id = incoming if _SAFE_ID.match(incoming) else uuid.uuid4().hex
        # request.state reads scope["state"], so handlers can read request.state.request_id
        scope.setdefault("state", {})["request_id"] = request_id
        token = request_id_var.set(request_id)

        status = 500
        start = time.perf_counter()

        async def send_with_header(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)["X-Request-ID"] = request_id
            await send(message)

        try:
            await app(scope, receive, send_with_header)
        finally:
            logger.info(
                "request",
                extra={
                    "method": scope["method"],
                    "path": scope["path"],
                    "status": status,
                    "duration_ms": round((time.perf_counter() - start) * 1000, 1),
                    "request_id": request_id,
                },
            )
            request_id_var.reset(token)

    return middleware
