import json
import logging

from .schemas import utc_now


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps({"timestamp": utc_now(), "device_id": getattr(record, "device_id", "gateway"),
                           "source": getattr(record, "source", "gateway"),
                           "event_type": getattr(record, "event_type", "SERVICE"),
                           "severity": record.levelname, "message": record.getMessage()})


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
