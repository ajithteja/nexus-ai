import json
import logging
import sys
from contextvars import ContextVar
from datetime import UTC, datetime

# Holds the current request's id. A ContextVar is per-async-task, so concurrent
# requests never see each other's value (a plain global would).
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)

# Extra fields we allow callers to attach via logger.info("msg", extra={...}).
_EXTRA_FIELDS = ("method", "path", "status", "duration_ms")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        data: dict[str, object] = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            # explicit extra wins (needed when the contextvar is already reset), else contextvar
            "request_id": getattr(record, "request_id", None) or request_id_var.get(),
        }
        for field in _EXTRA_FIELDS:
            if hasattr(record, field):
                data[field] = getattr(record, field)
        if record.exc_info:
            data["exc"] = self.formatException(record.exc_info)
        return json.dumps(data, default=str)


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    handler._nexus = True  # type: ignore[attr-defined]  # marks "ours" so reconfiguring is idempotent
    root = logging.getLogger()
    # Remove only our own previous handler (not pytest's or other libraries' handlers).
    root.handlers[:] = [h for h in root.handlers if not getattr(h, "_nexus", False)] + [handler]
    root.setLevel(level)
    # We emit our own access log line (with request_id); silence uvicorn's duplicate.
    logging.getLogger("uvicorn.access").disabled = True
