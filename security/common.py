"""Shared scope guard, MQTT5 evidence client, and report writer."""

from __future__ import annotations

import ipaddress
import json
import socket
import ssl
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import paho.mqtt.client as mqtt

ROOT = Path(__file__).resolve().parents[1]
CERTS = ROOT / "mqtt" / "certificates"
RFC1918 = tuple(ipaddress.ip_network(cidr) for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


def resolve_target(host: str, allow_private: bool = False) -> str:
    """Return one vetted address. Never allow public, link-local or metadata IPs."""
    addresses = list(dict.fromkeys(item[4][0] for item in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)))
    if not addresses:
        raise ValueError("Lab target did not resolve")
    for value in addresses:
        address = ipaddress.ip_address(value)
        if address.is_loopback:
            continue
        if allow_private and isinstance(address, ipaddress.IPv4Address) and any(address in network for network in RFC1918):
            continue
        raise ValueError("Security tools allow loopback only unless --allow-private-lab explicitly enables an RFC1918 lab host")
    # Prefer IPv4: the Docker host mappings are explicitly 127.0.0.1.
    return next((value for value in addresses if ipaddress.ip_address(value).version == 4), addresses[0])


def tls_context(certs: Path, identity: str | None, *, trusted: bool = True) -> ssl.SSLContext:
    context = ssl.create_default_context(cafile=str(certs / "ca.crt") if trusted else None)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    if identity:
        context.load_cert_chain(str(certs / f"{identity}.crt"), str(certs / f"{identity}.key"))
    return context


class PinnedClient(mqtt.Client):
    """Keep the vetted connection IP separate from the hostname used for TLS.

    Paho 2.1 provides no public socket factory. This narrow override preserves SNI
    and hostname verification while preventing DNS re-resolution after the guard.
    An upgrade of Paho should rerun the integration tests before changing its pin.
    """

    def __init__(self, address: str):
        super().__init__(mqtt.CallbackAPIVersion.VERSION2,
                         client_id=f"lab-test-{uuid.uuid4().hex[:12]}", protocol=mqtt.MQTTv5)
        self.address = address

    def _create_socket_connection(self):
        return socket.create_connection((self.address, self._port), timeout=self._connect_timeout)


class Probe:
    def __init__(self, host: str = "localhost", port: int = 1883, *, identity: str | None = None,
                 certs: Path = CERTS, secure: bool = False, allow_private: bool = False,
                 trusted: bool = True):
        self.host, self.port = host, port
        self.client = PinnedClient(resolve_target(host, allow_private))
        self.condition = threading.Condition()
        self.connected = False
        self.connection_code: int | None = None
        self.subacks: dict[int, list[int]] = {}
        self.pubacks: dict[int, int] = {}
        self.messages: list[tuple[str, bytes]] = []
        if secure:
            self.client.tls_set_context(tls_context(certs, identity, trusted=trusted))
        self.client.on_connect = self._on_connect
        self.client.on_subscribe = self._on_subscribe
        self.client.on_publish = self._on_publish
        self.client.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, reason, properties):
        with self.condition:
            self.connection_code = reason.value
            self.connected = not reason.is_failure
            self.condition.notify_all()

    def _on_subscribe(self, client, userdata, mid, reasons, properties):
        with self.condition:
            self.subacks[mid] = [reason.value for reason in reasons]
            self.condition.notify_all()

    def _on_publish(self, client, userdata, mid, reason, properties):
        with self.condition:
            self.pubacks[mid] = reason.value
            self.condition.notify_all()

    def _on_message(self, client, userdata, message):
        with self.condition:
            self.messages.append((message.topic, message.payload))
            self.condition.notify_all()

    def connect(self, timeout: float = 4) -> "Probe":
        self.client.connect(self.host, self.port, keepalive=20)
        self.client.loop_start()
        with self.condition:
            self.condition.wait_for(lambda: self.connection_code is not None, timeout)
        if not self.connected:
            self.close()
            raise ConnectionError(f"MQTT connection rejected or timed out (code={self.connection_code})")
        return self

    def subscribe(self, topic: str) -> list[int]:
        result, mid = self.client.subscribe(topic, qos=1)
        if result != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(f"SUBSCRIBE failed: {result}")
        with self.condition:
            if not self.condition.wait_for(lambda: mid in self.subacks, 4):
                raise TimeoutError("SUBACK missing")
            return self.subacks[mid]

    def publish(self, topic: str, payload: dict | str, *, retain: bool = False) -> int:
        raw = payload if isinstance(payload, str) else json.dumps(payload)
        info = self.client.publish(topic, raw, qos=1, retain=retain)
        with self.condition:
            if not self.condition.wait_for(lambda: info.mid in self.pubacks, 4):
                raise TimeoutError("PUBACK missing")
            return self.pubacks[info.mid]

    def wait_message(self, predicate: Callable[[str, bytes], bool], timeout: float = 2) -> tuple[str, bytes] | None:
        with self.condition:
            self.condition.wait_for(lambda: any(predicate(*message) for message in self.messages), timeout)
            return next((message for message in self.messages if predicate(*message)), None)

    def matching(self, topic: str, token: str, timeout: float = 2) -> tuple[str, bytes] | None:
        return self.wait_message(lambda incoming, payload: incoming == topic and token.encode() in payload, timeout)

    def close(self) -> None:
        self.client.disconnect()
        self.client.loop_stop()

    def __enter__(self) -> "Probe":
        return self.connect()

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()


def report(results: list[dict], name: str, output: Path) -> Path:
    output.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    payload = {"generated_at": datetime.now(timezone.utc).isoformat(), "scope": "LOCAL LAB ONLY",
               "results": results}
    path = output / f"{name}-{stamp}.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = [f"# {name.replace('-', ' ').title()}", "", f"Executed: {payload['generated_at']}",
             "", "Scope: isolated local lab. PASS means the expected lab behavior was observed.",
             "", "| Check | Result | Observed evidence |", "|---|---|---|"]
    for result in results:
        evidence = str(result.get("evidence", "")).replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {result['test']} | {result['status']} | {evidence} |")
    path.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    print(f"Evidence: {path}")
    return path


def discover(host: str, allow_private: bool = False) -> dict[int, bool]:
    address = resolve_target(host, allow_private)
    states = {}
    for port in (1883, 8883, 4566, 3001, 8085):
        try:
            with socket.create_connection((address, port), timeout=0.5):
                states[port] = True
        except OSError:
            states[port] = False
    return states
