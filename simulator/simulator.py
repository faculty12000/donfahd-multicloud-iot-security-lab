"""Sensor telemetry and a virtual pump; this program never operates hardware."""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import ssl
import threading
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt

ROOT = Path(__file__).resolve().parents[1]


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class SensorModel:
    def __init__(self, device: str, attack: str | None = None, seed: int | None = None):
        if not re.fullmatch(r"device[0-9]{2}", device):
            raise ValueError("Device ID must match deviceNN, for example device01")
        self.device = device
        self.attack = attack
        self.random = random.Random(seed)
        self.step = 0
        self.pump_state = False

    def command(self, payload: bytes) -> bool:
        if len(payload) > 4096:
            raise ValueError("Command too large")
        data = json.loads(payload)
        if not isinstance(data, dict) or set(data) != {"command", "state"}:
            raise ValueError("Expected only command and state")
        if data["command"] != "pump" or data["state"] not in ("ON", "OFF"):
            raise ValueError("Only the virtual pump ON/OFF command is supported")
        self.pump_state = data["state"] == "ON"
        return self.pump_state

    def sample(self) -> dict:
        self.step += 1
        wave = math.sin(self.step / 12)
        temperature = 25 + wave + self.random.uniform(-0.2, 0.2)
        if self.attack == "spike":
            temperature += 35 if self.step % 5 == 0 else 0
        elif self.attack == "stuck":
            temperature = 26.8
        elif self.attack == "drift":
            temperature += min(self.step * 0.3, 30)
        return {
            "device_id": self.device,
            "timestamp": timestamp(),
            "temperature_c": round(temperature, 2),
            "humidity_pct": round(67 + wave * 3 + self.random.uniform(-1, 1), 2),
            "water_temperature_c": round(23 + wave * 0.5, 2),
            "moisture_pct": round(62 + wave * 4, 2),
            "water_level": "LOW" if self.step % 60 >= 55 else "OK",
            "pump_state": self.pump_state,
        }


def run(args: argparse.Namespace) -> None:
    model = SensorModel(args.device, args.attack, args.seed)
    connected, subscribed, stop = threading.Event(), threading.Event(), threading.Event()
    failure: list[str] = []
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id=f"sim-{args.device}-{args.mode}", protocol=mqtt.MQTTv5)
    client.reconnect_delay_set(1, 15)
    status_topic = f"devices/{args.device}/status"

    def status(state: str) -> str:
        return json.dumps({"device_id": args.device, "timestamp": timestamp(), "status": state})

    client.will_set(status_topic, status("offline"), qos=1, retain=True)
    if args.mode == "secure":
        context = ssl.create_default_context(cafile=str(args.certs / "ca.crt"))
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(str(args.certs / f"{args.device}.crt"), str(args.certs / f"{args.device}.key"))
        client.tls_set_context(context)

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            failure.append(str(reason_code))
        else:
            client.subscribe(f"devices/{args.device}/commands", qos=1)
            client.publish(status_topic, status("online"), qos=1, retain=True)
        connected.set()

    def on_subscribe(client, userdata, mid, reason_codes, properties):
        if any(code.is_failure for code in reason_codes):
            failure.append("Command subscription denied")
        subscribed.set()

    def on_message(client, userdata, message):
        try:
            state = model.command(message.payload)
            print(json.dumps({"timestamp": timestamp(), "device_id": args.device,
                              "source": "simulator", "event_type": "COMMAND_RECEIVED",
                              "severity": "INFO", "message": f"PUMP STATE CHANGED TO {'ON' if state else 'OFF'}"}), flush=True)
        except (ValueError, TypeError, UnicodeError) as exc:
            print(json.dumps({"event_type": "INVALID_PAYLOAD", "severity": "WARNING",
                              "message": str(exc)}), flush=True)

    client.on_connect, client.on_subscribe, client.on_message = on_connect, on_subscribe, on_message
    client.connect(args.host, args.port or (8883 if args.mode == "secure" else 1883), keepalive=30)
    client.loop_start()
    try:
        if not connected.wait(10) or not subscribed.wait(5) or failure:
            raise RuntimeError("MQTT connection/subscription failed: " + ", ".join(failure))
        count = 0
        while not stop.is_set() and (not args.count or count < args.count):
            payload = model.sample()
            info = client.publish(f"devices/{args.device}/telemetry", json.dumps(payload), qos=1)
            info.wait_for_publish(timeout=5)
            if not info.is_published():
                raise RuntimeError("Telemetry publish timed out")
            print(json.dumps(payload), flush=True)
            count += 1
            if not args.count or count < args.count:
                stop.wait(args.interval)
    except KeyboardInterrupt:
        pass
    finally:
        if client.is_connected():
            client.publish(status_topic, status("offline"), qos=1, retain=True).wait_for_publish(3)
        client.disconnect()
        client.loop_stop()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="device01")
    parser.add_argument("--mode", choices=("vulnerable", "secure"), default="vulnerable")
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int)
    parser.add_argument("--certs", type=Path, default=ROOT / "mqtt" / "certificates")
    parser.add_argument("--attack", choices=("spike", "stuck", "drift"))
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--count", type=int, default=0, help="Samples; 0 runs until Ctrl+C")
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    if args.interval < 0.1 or args.count < 0:
        parser.error("interval must be >= 0.1 seconds and count >= 0")
    run(args)


if __name__ == "__main__":
    main()
