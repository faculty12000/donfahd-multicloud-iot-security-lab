"""One gateway pipeline, independently selectable transport and cloud backend."""
import importlib
import logging
import queue
import re
import signal
import threading
from pathlib import Path

from .adapters.local import InfluxAdapter, LocalAdapter
from .config import Config
from .logging_config import configure_logging
from .mqtt import create_client
from .schemas import EVENT_TYPES, decode_message, security_event, validate_telemetry

LOG = logging.getLogger("iot-gateway")


class Pipeline:
    def __init__(self, local, mirrors=(), source="vulnerable"):
        self.local = local
        self.mirrors = mirrors
        self.source = source

    def deliver(self, kind: str, record: dict) -> None:
        method = f"write_{kind}"
        getattr(self.local, method)(record)
        for adapter in self.mirrors:
            try:
                getattr(adapter, method)(record)
            except Exception as exc:
                # Do not log exception messages: SDK errors can contain endpoints or credentials.
                event = security_event("BACKEND_ERROR", f"{type(adapter).__name__}: {type(exc).__name__}",
                                       source=self.source, severity="HIGH")
                self.local.write_event(event)
                LOG.error(event["description"], extra={"event_type": "BACKEND_ERROR", "source": self.source})

    def event(self, kind: str, description: str, device="gateway", severity="INFO") -> None:
        record = security_event(kind, description, device, self.source, severity)
        self.deliver("event", record)
        LOG.log(logging.WARNING if severity in {"MEDIUM", "HIGH"} else logging.INFO, description,
                extra={"event_type": kind, "device_id": device, "source": self.source})

    def process(self, topic: str, payload: bytes) -> bool:
        try:
            if topic == "security/alerts":
                if len(payload) > 4096:
                    raise ValueError("Event too large")
                event = decode_message(payload)
                required = {"timestamp", "event_type", "severity", "device_id", "source", "description"}
                if not isinstance(event, dict) or set(event) != required:
                    raise ValueError("Invalid event fields")
                if (any(not isinstance(v, str) for v in event.values())
                        or event["event_type"] not in EVENT_TYPES
                        or event["severity"] not in {"INFO", "LOW", "MEDIUM", "HIGH"}
                        or not re.fullmatch(r"device[0-9]{2}", event["device_id"])
                        or not event["description"].isprintable() or len(event["description"]) > 500):
                    raise ValueError("Invalid event values")
                # Receipt time/source are authoritative, not the publisher's claims.
                self.event(event["event_type"], event["description"], event["device_id"], event["severity"])
                return True
            if topic.endswith("/status"):
                if not re.fullmatch(r"devices/device[0-9]{2}/status", topic):
                    raise ValueError("Invalid status topic")
                if len(payload) > 512:
                    raise ValueError("Status too large")
                status = decode_message(payload)
                state = status.get("status") if isinstance(status, dict) else status
                if isinstance(status, dict) and status.get("device_id", topic.split("/")[1]) != topic.split("/")[1]:
                    raise ValueError("Status identity mismatch")
                if not isinstance(state, str) or state not in {"online", "offline"}:
                    raise ValueError("Unknown status")
                self.event("DEVICE_CONNECTED" if state == "online" else "DEVICE_DISCONNECTED",
                           f"Device reported {state}", topic.split("/")[1])
                return True
            record = validate_telemetry(payload, topic, self.source)
        except Exception:
            self.event("INVALID_PAYLOAD", "Rejected malformed, oversized or identity-mismatched payload",
                       severity="MEDIUM")
            return False
        self.deliver("telemetry", record)
        LOG.info("Telemetry stored", extra={"device_id": record["device_id"], "source": self.source,
                                            "event_type": "TELEMETRY_RECEIVED"})
        if record["temperature_c"] > 35 or record["water_level"] != "OK" or record["moisture_pct"] < 20:
            self.event("ANOMALY_DETECTED", "Reading exceeded demonstration threshold", record["device_id"], "MEDIUM")
        return True


def main() -> None:
    configure_logging()
    config = Config.from_env()
    local = LocalAdapter(config.database)
    mirrors = []
    if config.backend != "local":
        module = importlib.import_module(f"gateway.app.adapters.{config.backend}")
        mirrors.append(module.build_adapter())
    if config.influx_enabled:
        mirrors.append(InfluxAdapter())
    pipeline = Pipeline(local, mirrors, config.mode)
    inbox: queue.Queue = queue.Queue(maxsize=2000)
    stopped = threading.Event()
    connected = threading.Event()
    health = Path(config.health_file)
    health.unlink(missing_ok=True)
    client = create_client(config)

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            LOG.error("MQTT connection rejected")
            return
        topics = [("devices/+/telemetry", 1), ("devices/+/status", 1)]
        if config.mode == "secure":
            topics.append(("security/alerts", 1))
        client.subscribe(topics)
        LOG.info("Gateway connected", extra={"event_type": "DEVICE_CONNECTED", "source": config.mode})

    def on_disconnect(client, userdata, flags, reason_code, properties):
        connected.clear()
        health.unlink(missing_ok=True)

    def on_subscribe(client, userdata, mid, reason_codes, properties):
        if reason_codes and all(not reason.is_failure for reason in reason_codes):
            connected.set()
        else:
            LOG.error("Gateway subscription denied", extra={"event_type": "UNAUTHORIZED_ACCESS"})

    def on_message(client, userdata, msg):
        try:
            inbox.put_nowait((msg.topic, msg.payload))
        except queue.Full:
            LOG.error("Ingress queue full; message dropped", extra={"event_type": "BACKEND_ERROR"})

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_subscribe = on_subscribe
    client.on_message = on_message
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stopped.set())
    client.connect_async(config.host, config.port, 30)
    client.loop_start()
    try:
        while not stopped.is_set():
            if connected.is_set():
                health.touch()
            try:
                pipeline.process(*inbox.get(timeout=1))
            except queue.Empty:
                continue
    finally:
        client.disconnect()
        client.loop_stop()
        health.unlink(missing_ok=True)
        for adapter in [*mirrors, local]:
            if hasattr(adapter, "close"):
                adapter.close()


if __name__ == "__main__":
    main()
