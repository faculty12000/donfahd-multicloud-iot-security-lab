"""Self-contained virtual actuator comparison on the two LOCAL lab brokers."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from security.common import CERTS, ROOT, Probe, report, resolve_target
from simulator.simulator import SensorModel


def run_demo(host: str = "localhost", vulnerable_port: int = 1883, secure_port: int = 8883,
             certs: Path = CERTS, allow_private: bool = False) -> list[dict]:
    if not __debug__:
        raise RuntimeError("Security assertions require normal Python; do not use -O or PYTHONOPTIMIZE")
    resolve_target(host, allow_private)
    results = []
    for secure in (False, True):
        label = "hardened" if secure else "vulnerable"
        model = SensorModel("device01", seed=42)
        port = secure_port if secure else vulnerable_port
        kwargs = {"host": host, "port": port, "secure": secure,
                  "certs": certs, "allow_private": allow_private}
        try:
            with Probe(identity="device01" if secure else None, **kwargs) as device, \
                 Probe(identity="security-tester" if secure else None, **kwargs) as attacker, \
                 Probe(identity="gateway" if secure else None, **kwargs) as observer:
                device.subscribe("devices/device01/commands")
                attacker.subscribe("#")
                observer.subscribe("devices/device01/telemetry")
                sample = model.sample()
                token = sample["timestamp"]
                device.publish("devices/device01/telemetry", sample)
                assert observer.matching("devices/device01/telemetry", token), "Authorized observer failed"
                disclosure = attacker.matching("devices/device01/telemetry", token, 1)
                # Known topic convention; the vulnerable wildcard reveals device identity.
                command_topic = disclosure[0].replace("/telemetry", "/commands") if disclosure else "devices/device01/commands"
                command = {"command": "pump", "state": "ON"}
                code = attacker.publish(command_topic, command)
                received = device.wait_message(lambda topic, raw: topic == command_topic and json.loads(raw) == command, 1)
                if secure:
                    assert disclosure is None, "Unauthorized telemetry was disclosed"
                    assert code == 135, f"Expected denial PUBACK 135; got {code}"
                    assert received is None, "Unauthorized command reached virtual actuator"
                    # A trusted command positive control proves the actuator still works.
                    with Probe(identity="gateway", **kwargs) as controller:
                        assert controller.publish(command_topic, command) < 128
                        approved = device.wait_message(lambda topic, raw: topic == command_topic and json.loads(raw) == command)
                        assert approved
                        model.command(approved[1])
                    print("HARDENED: unauthorized command blocked; authorized gateway command accepted.")
                    evidence = {"telemetry_disclosure": False, "unauthorized_puback": code,
                                "unauthorized_command_received": False, "authorized_positive_control": "ON"}
                else:
                    assert disclosure is not None and received is not None and code < 128
                    model.command(received[1])
                    print("VULNERABLE: PUMP STATE CHANGED TO ON (virtual actuator only)")
                    evidence = {"telemetry_disclosure": True, "discovered_command_topic": command_topic,
                                "unauthorized_puback": code, "virtual_pump": "ON"}
                device.publish("devices/device01/telemetry", model.sample())
                results.append({"test": f"{label} virtual pump scenario", "status": "PASS", "evidence": evidence})
        except Exception as exc:
            results.append({"test": f"{label} virtual pump scenario", "status": "FAIL",
                            "evidence": f"{type(exc).__name__}: {exc}"})
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--vulnerable-port", type=int, default=1883)
    parser.add_argument("--secure-port", type=int, default=8883)
    parser.add_argument("--certs", type=Path, default=CERTS)
    parser.add_argument("--allow-private-lab", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "security" / "test-results")
    args = parser.parse_args()
    results = run_demo(args.host, args.vulnerable_port, args.secure_port, args.certs, args.allow_private_lab)
    report(results, "attack-demo", args.output)
    raise SystemExit(1 if any(result["status"] == "FAIL" for result in results) else 0)


if __name__ == "__main__":
    main()
