"""Executable end-to-end assertions against the running Compose project."""
import json
import subprocess
import sys
import time
from pathlib import Path

import paho.mqtt.publish as publish
import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.integration


def query(service: str, sql: str) -> int:
    code = f"import sqlite3; print(sqlite3.connect('/data/lab.db').execute({sql!r}).fetchone()[0])"
    result = subprocess.run(["docker", "compose", "exec", "-T", service, "python", "-c", code],
                            cwd=ROOT, check=True, capture_output=True, text=True)
    return int(result.stdout.strip())


def wait_count(service, sql, minimum):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        count = query(service, sql)
        if count >= minimum:
            return count
        time.sleep(0.25)
    raise AssertionError(f"Gateway did not persist expected records ({minimum})")


@pytest.mark.parametrize("mode", ["vulnerable", "secure"])
def test_simulator_to_mqtt_to_gateway_storage(mode):
    service = f"gateway-{mode}"
    sql = "SELECT count(*) FROM telemetry WHERE device_id='device01'"
    before = query(service, sql)
    subprocess.run([sys.executable, "simulator/simulator.py", "--device", "device01", "--mode", mode,
                    "--count", "3", "--interval", "0.2"], cwd=ROOT, check=True, capture_output=True)
    assert wait_count(service, sql, before + 3) >= before + 3


def test_malformed_message_rejected_and_logged():
    service = "gateway-vulnerable"
    events = "SELECT count(*) FROM security_events WHERE json_extract(payload,'$.event_type')='INVALID_PAYLOAD'"
    telemetry = "SELECT count(*) FROM telemetry"
    before_events, before_records = query(service, events), query(service, telemetry)
    publish.single("devices/device01/telemetry", payload=json.dumps({"bogus": True}), hostname="127.0.0.1", qos=1)
    assert wait_count(service, events, before_events + 1) >= before_events + 1
    assert query(service, telemetry) == before_records
