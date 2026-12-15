"""Strict telemetry and normalized event contracts; never echo hostile payloads into logs."""
import json
from datetime import datetime, timezone

from jsonschema import Draft202012Validator, FormatChecker

TELEMETRY_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object", "additionalProperties": False,
    "required": ["device_id", "timestamp", "temperature_c", "humidity_pct", "water_temperature_c",
                 "moisture_pct", "water_level", "pump_state"],
    "properties": {
        "device_id": {"type": "string", "pattern": "^device[0-9]{2}$", "maxLength": 8},
        "timestamp": {"type": "string", "format": "date-time"},
        "temperature_c": {"type": "number", "minimum": -50, "maximum": 150},
        "humidity_pct": {"type": "number", "minimum": 0, "maximum": 100},
        "water_temperature_c": {"type": "number", "minimum": -10, "maximum": 100},
        "moisture_pct": {"type": "number", "minimum": 0, "maximum": 100},
        "water_level": {"enum": ["OK", "LOW", "EMPTY"]}, "pump_state": {"type": "boolean"},
    },
}
VALIDATOR = Draft202012Validator(TELEMETRY_SCHEMA, format_checker=FormatChecker())
EVENT_TYPES = {"DEVICE_CONNECTED", "DEVICE_DISCONNECTED", "INVALID_PAYLOAD", "UNAUTHORIZED_ACCESS",
               "ANOMALY_DETECTED", "COMMAND_RECEIVED", "CERTIFICATE_ERROR", "BACKEND_ERROR"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def reject_constant(value: str) -> None:
    raise ValueError("Non-finite JSON number")


def unique_fields(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("Duplicate JSON field")
        result[name] = value
    return result


def decode_message(payload: bytes):
    return json.loads(payload.decode("utf-8"), parse_constant=reject_constant, object_pairs_hook=unique_fields)


def validate_telemetry(payload: bytes, topic: str, source: str) -> dict:
    if len(payload) > 8192:
        raise ValueError("Payload exceeds 8192 bytes")
    record = decode_message(payload)
    VALIDATOR.validate(record)
    if topic != f"devices/{record['device_id']}/telemetry":
        raise ValueError("Payload identity does not match topic")
    return {**record, "ingested_at": utc_now(), "source": source}


def security_event(event_type: str, description: str, device_id: str = "gateway",
                   source: str = "mqtt", severity: str = "INFO") -> dict:
    if event_type not in EVENT_TYPES or severity not in {"INFO", "LOW", "MEDIUM", "HIGH"}:
        raise ValueError("Invalid security event classification")
    return {"timestamp": utc_now(), "event_type": event_type, "severity": severity,
            "device_id": device_id, "source": source, "description": description}
