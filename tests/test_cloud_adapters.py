"""Exercise forwarding contracts with recording SDK stubs (no network)."""

import json
from types import SimpleNamespace
from unittest.mock import Mock

from gateway.app.adapters.aws import Adapter as AWSAdapter
from gateway.app.adapters.gcp import Adapter as GCPAdapter


def test_aws_archives_payload_and_indexes_without_float_conversion():
    adapter = AWSAdapter.__new__(AWSAdapter)
    adapter.settings = SimpleNamespace(bucket="telemetry", table="records")
    adapter.s3, adapter.dynamo = Mock(), Mock()
    record = {"device_id": "device01", "temperature_c": 26.8, "timestamp": "2026-01-01T12:00:00Z"}
    adapter.write_telemetry(record)
    obj = adapter.s3.put_object.call_args.kwargs
    item = adapter.dynamo.put_item.call_args.kwargs["Item"]
    assert json.loads(obj["Body"]) == record
    assert json.loads(item["payload"]["S"]) == record
    assert item["device_id"] == {"S": "device01"}
    assert item["object_key"]["S"] == obj["Key"]
    adapter.write_telemetry(record)
    assert adapter.s3.put_object.call_args.kwargs["Key"] == obj["Key"]


def test_gcp_high_severity_routes_to_both_event_and_alert_topics():
    adapter = GCPAdapter.__new__(GCPAdapter)
    adapter.publish = Mock()
    event = {"event_type": "ANOMALY_DETECTED", "severity": "HIGH"}
    adapter.write_event(event)
    assert [call.args[0] for call in adapter.publish.call_args_list] == ["iot.security.events", "iot.alerts"]
    adapter.publish.reset_mock()
    adapter.write_event({"severity": "INFO"})
    adapter.publish.assert_called_once()


def test_gcp_publish_waits_for_acknowledgement():
    adapter = GCPAdapter.__new__(GCPAdapter)
    adapter.settings = SimpleNamespace(project="donfahd-iot-lab")
    adapter.publisher = Mock()
    adapter.publisher.topic_path.return_value = "projects/donfahd-iot-lab/topics/iot.telemetry"
    adapter.write_telemetry({"device_id": "device01"})
    adapter.publisher.publish.return_value.result.assert_called_once_with(timeout=10)


def test_local_aws_uses_dummy_credentials_even_with_ambient_credentials(monkeypatch):
    import boto3

    from cloud.settings import AWSSettings

    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "ambient-must-not-be-used")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "ambient-secret-must-not-be-used")
    factory = Mock()
    monkeypatch.setattr(boto3, "client", factory)
    adapter = AWSAdapter(AWSSettings("http://localemu:4566", "us-east-1", "telemetry", "records", False))
    try:
        assert factory.call_count == 2
        for call in factory.call_args_list:
            assert call.kwargs["aws_access_key_id"] == "local-lab"
            assert call.kwargs["aws_secret_access_key"] == "local-lab"
            assert call.kwargs["endpoint_url"] == "http://localemu:4566"
    finally:
        adapter.close()
