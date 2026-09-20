"""Execute actual MQTT authentication/authorization tests against this local lab."""

from __future__ import annotations

import argparse
import shutil
import ssl
import tempfile
import uuid
from contextlib import ExitStack
from pathlib import Path

from security.common import CERTS, ROOT, Probe, discover, report, resolve_target
from scripts.generate_certs import generate


def run_suite(host: str = "localhost", vulnerable_port: int = 1883, secure_port: int = 8883,
              certs: Path = CERTS, allow_private: bool = False) -> list[dict]:
    if not __debug__:
        raise RuntimeError("Security assertions require normal Python; do not use -O or PYTHONOPTIMIZE")
    resolve_target(host, allow_private)
    results: list[dict] = []

    def check(name, operation):
        try:
            evidence = operation()
            results.append({"test": name, "status": "PASS", "evidence": evidence})
        except Exception as exc:
            results.append({"test": name, "status": "FAIL", "evidence": f"{type(exc).__name__}: {exc}"})

    def probe(identity=None, secure=False, trusted=True):
        return Probe(host, secure_port if secure else vulnerable_port, identity=identity,
                     secure=secure, certs=certs, allow_private=allow_private, trusted=trusted)

    def vulnerable():
        token = uuid.uuid4().hex
        with probe() as attacker, probe() as device:
            assert attacker.subscribe("#")[0] < 128
            telemetry = "devices/device01/telemetry"
            assert device.publish(telemetry, {"lab_probe": token}) < 128
            assert attacker.matching(telemetry, token), "Anonymous wildcard subscriber did not receive telemetry"
            device.subscribe("devices/device02/commands")
            code = attacker.publish("devices/device02/commands", {"lab_probe": token})
            assert code < 128 and device.matching("devices/device02/commands", token), "Command injection not delivered"
            return "Anonymous CONNECT accepted; # delivered telemetry; cross-device command delivered (harmless probe)."

    def missing_certificate():
        # A missing listener must never be reported as a successful security control.
        with probe("device01", True):
            pass
        candidate = probe(secure=True)
        try:
            candidate.connect()
        except (ssl.SSLError, ConnectionError) as exc:
            return f"Valid client positive control succeeded; certificate-less client rejected: {type(exc).__name__}"
        finally:
            candidate.close()
        raise AssertionError("Certificate-less connection was accepted")

    def untrusted_server():
        with probe("device01", True):
            pass
        candidate = probe("device01", True, trusted=False)
        try:
            candidate.connect()
        except ssl.SSLCertVerificationError:
            return "System trust rejected local broker CA; valid local-CA client succeeds."
        finally:
            candidate.close()
        raise AssertionError("An untrusted broker certificate was accepted")

    def tls_valid():
        with probe("device01", True) as device:
            sock = device.client.socket()
            assert isinstance(sock, ssl.SSLSocket)
            return {"version": sock.version(), "cipher": sock.cipher()[0],
                    "subject": sock.getpeercert().get("subject"), "hostname_verified": True}

    def rogue_client():
        with probe("device01", True):
            pass
        with tempfile.TemporaryDirectory(prefix="donfahd-rogue-pki-") as directory:
            temporary = Path(directory)
            generate(temporary)
            # Trust the real broker, but present a device certificate from a different CA.
            shutil.copyfile(certs / "ca.crt", temporary / "ca.crt")
            candidate = Probe(host, secure_port, identity="device01", secure=True,
                              certs=temporary, allow_private=allow_private)
            try:
                candidate.connect()
            except (ssl.SSLError, ConnectionError):
                return "Broker rejected an identically named client identity signed by a different CA; trusted device control succeeded."
            finally:
                candidate.close()
        raise AssertionError("Broker accepted a rogue client certificate")

    def authorization():
        token = uuid.uuid4().hex
        with ExitStack() as stack:
            device1, device2, gateway, tester = [stack.enter_context(probe(identity, True))
                                                 for identity in ("device01", "device02", "gateway", "security-tester")]
            assert device1.subscribe("devices/device01/commands")[0] < 128
            device1.subscribe("devices/device02/#")
            device1.subscribe("#")
            assert device2.subscribe("devices/device02/commands")[0] < 128
            assert gateway.subscribe("devices/+/telemetry")[0] < 128
            tester.subscribe("#")
            # Positive controls prove that both publisher and receivers are alive.
            own = "devices/device01/commands"
            assert gateway.publish(own, {"probe": token, "target": "own"}) < 128
            assert device1.matching(own, token), "Device01 own command positive control failed"
            telemetry = "devices/device02/telemetry"
            assert device2.publish(telemetry, {"probe": token}) < 128
            assert gateway.matching(telemetry, token), "Gateway telemetry positive control failed"
            cross_command = "devices/device02/commands"
            assert gateway.publish(cross_command, {"probe": token, "target": "positive"}) < 128
            assert device2.matching(cross_command, token), "Device02 own command positive control failed"
            assert device1.matching(telemetry, token, 1) is None, "Device01 read device02 telemetry"
            assert device1.matching(cross_command, token, 1) is None, "Device01 read device02 commands"
            assert tester.matching(telemetry, token, 1) is None, "Tester wildcard read device telemetry"
            denied = uuid.uuid4().hex
            d1_code = device1.publish(cross_command, {"probe": denied})
            tester_code = tester.publish(cross_command, {"probe": denied})
            assert d1_code == 135, f"Expected Not authorized PUBACK=135, got {d1_code}"
            assert tester_code == 135, f"Expected Not authorized PUBACK=135, got {tester_code}"
            assert device2.matching(cross_command, denied, 1) is None, "Unauthorized command reached device02"
            return {"own_device_command": "delivered", "gateway_telemetry": "delivered",
                    "cross_device_read": "no delivery", "tester_wildcard": "no telemetry delivery",
                    "device01_cross_publish_puback": d1_code, "tester_publish_puback": tester_code,
                    "unauthorized_command": "no delivery", "absence_window_seconds": 1}

    results.append({"test": "Known local ports (optional services may be closed)", "status": "INFO",
                    "evidence": discover(host, allow_private)})
    check("Vulnerable anonymous access, wildcard disclosure and unauthorized publishing", vulnerable)
    check("Verified TLS with trusted device certificate", tls_valid)
    check("Hardened broker blocks client without certificate", missing_certificate)
    check("Client rejects untrusted broker certificate", untrusted_server)
    check("Hardened broker rejects client certificate from an untrusted CA", rogue_client)
    check("Least privilege and cross-device ACL enforcement", authorization)
    results.append({"test": "Packet visibility", "status": "MANUAL",
                    "evidence": "Wireshark capture required; see security/tls/README.md. No capture was fabricated."})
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
    results = run_suite(args.host, args.vulnerable_port, args.secure_port, args.certs, args.allow_private_lab)
    report(results, "mqtt-security", args.output)
    raise SystemExit(1 if any(result["status"] == "FAIL" for result in results) else 0)


if __name__ == "__main__":
    main()
