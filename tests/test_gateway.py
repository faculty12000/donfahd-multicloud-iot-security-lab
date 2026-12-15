import json

import pytest

from gateway.app.adapters.local import LocalAdapter
from gateway.app.config import Config
from gateway.app.main import Pipeline
from gateway.app.schemas import validate_telemetry


@pytest.fixture
def telemetry():
    return {"device_id": "device01", "timestamp": "2026-09-19T12:00:00Z", "temperature_c": 26.8,
            "humidity_pct": 68.3, "water_temperature_c": 24.9, "moisture_pct": 62,
            "water_level": "OK", "pump_state": False}


def test_ingest_adds_source_and_time(telemetry):
    result = validate_telemetry(json.dumps(telemetry).encode(), "devices/device01/telemetry", "secure")
    assert result["source"] == "secure" and result["ingested_at"].endswith("Z")


@pytest.mark.parametrize("change", [{"humidity_pct": 101}, {"pump_state": "false"},
                                  {"device_id": "device02"}, {"timestamp": "yesterday"},
                                  {"secret": "should not enter storage"}, {"temperature_c": float("nan")}])
def test_rejects_invalid_values(telemetry, change):
    with pytest.raises(Exception):
        validate_telemetry(json.dumps({**telemetry, **change}).encode(), "devices/device01/telemetry", "secure")


def test_rejects_oversize():
    with pytest.raises(ValueError):
        validate_telemetry(b" " * 8193, "devices/device01/telemetry", "secure")


def test_invalid_payload_logged_not_stored(tmp_path):
    local = LocalAdapter(str(tmp_path / "lab.db"))
    pipeline = Pipeline(local)
    assert not pipeline.process("devices/device01/telemetry", b'{"password":"secret"}')
    assert local.connection.execute("SELECT count(*) FROM telemetry").fetchone()[0] == 0
    event = json.loads(local.connection.execute("SELECT payload FROM security_events").fetchone()[0])
    assert event["event_type"] == "INVALID_PAYLOAD"
    assert "secret" not in str(event)
    local.close()


def test_backend_failure_preserves_local_evidence(tmp_path, telemetry):
    class Broken:
        def write_telemetry(self, record):
            raise RuntimeError("private credentials must not be logged")

    local = LocalAdapter(str(tmp_path / "lab.db"))
    pipeline = Pipeline(local, [Broken()])
    assert pipeline.process("devices/device01/telemetry", json.dumps(telemetry).encode())
    assert local.connection.execute("SELECT count(*) FROM telemetry").fetchone()[0] == 1
    event = local.connection.execute("SELECT payload FROM security_events").fetchone()[0]
    assert "BACKEND_ERROR" in event and "private credentials" not in event
    local.close()


def test_anomaly_event(tmp_path, telemetry):
    local = LocalAdapter(str(tmp_path / "lab.db"))
    Pipeline(local).process("devices/device01/telemetry", json.dumps({**telemetry, "temperature_c": 47}).encode())
    assert "ANOMALY_DETECTED" in local.connection.execute("SELECT payload FROM security_events").fetchone()[0]
    local.close()


def test_config_safe_default(monkeypatch):
    for key in ("MQTT_MODE", "CLOUD_MODE", "CLOUD_BACKEND", "ALLOW_REAL_CLOUD"):
        monkeypatch.delenv(key, raising=False)
    assert Config.from_env().backend == "local"
    monkeypatch.setenv("CLOUD_MODE", "real")
    with pytest.raises(ValueError):
        Config.from_env()


@pytest.mark.parametrize("topic, payload", [
    ("devices/device01/status", b'{"status":"offline","status":"online"}'),
    ("devices/device01/status", b'{"status":"online","extra":NaN}'),
    ("devices/device01/telemetry", b'{"device_id":"device02","device_id":"device01"}'),
    ("security/alerts", json.dumps({"timestamp": "2026-09-19T12:00:00Z", "device_id": "device01",
                                   "severity": "HIGH", "event_type": "ANOMALY_DETECTED",
                                   "source": "secure", "description": "line\nforged entry"}).encode()),
])
def test_invalid_messages_leave_only_rejection_evidence(tmp_path, topic, payload):
    local = LocalAdapter(str(tmp_path / "lab.db"))
    try:
        assert not Pipeline(local, source="secure").process(topic, payload)
        rows = local.connection.execute("SELECT payload FROM security_events").fetchall()
        assert [json.loads(row[0])["event_type"] for row in rows] == ["INVALID_PAYLOAD"]
        assert "forged entry" not in rows[0][0]
    finally:
        local.close()


def test_duplicate_reading_rejected_even_when_last_value_valid(telemetry):
    payload = json.dumps(telemetry).replace("{", '{"humidity_pct": 1,', 1)
    with pytest.raises(ValueError, match="Duplicate"):
        validate_telemetry(payload.encode(), "devices/device01/telemetry", "secure")
