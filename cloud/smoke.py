"""Exercise actual local cloud storage and message readback, without pytest."""

import argparse
import json
import os
import uuid
from dataclasses import replace
from datetime import UTC, datetime

from cloud.settings import AzureSettings, encoded_record, real_cloud_enabled


def sample() -> dict:
    return {"device_id": "device01", "timestamp": datetime.now(UTC).isoformat(),
            "source": "cloud-smoke", "temperature_c": 26.8, "humidity_pct": 68.3,
            "water_temperature_c": 24.9, "moisture_pct": 62, "water_level": "OK",
            "pump_state": False, "test_id": str(uuid.uuid4())}


def check_aws() -> dict:
    from gateway.app.adapters.aws import build_adapter

    adapter = build_adapter()
    value = sample()
    event = {**value, "event_type": "ANOMALY_DETECTED", "severity": "HIGH"}
    try:
        for kind, record, write in (("telemetry", value, adapter.write_telemetry),
                                     ("security", event, adapter.write_event)):
            write(record)
            _, digest = encoded_record(record)
            key = f"{kind}/device01/{digest}.json"
            obj = adapter.s3.get_object(Bucket=adapter.settings.bucket, Key=key)
            assert json.loads(obj["Body"].read()) == record, "S3 record readback differed"
            item_key = {"device_id": {"S": "device01"}, "record_id": {"S": f"{kind}#{digest}"}}
            saved = adapter.dynamo.get_item(TableName=adapter.settings.table, Key=item_key,
                                            ConsistentRead=True)
            assert json.loads(saved["Item"]["payload"]["S"]) == record, "DynamoDB readback differed"
            adapter.s3.delete_object(Bucket=adapter.settings.bucket, Key=key)
            adapter.dynamo.delete_item(TableName=adapter.settings.table, Key=item_key)
        return {"backend": "aws", "result": "PASS", "checks": ["S3 telemetry/event readback", "DynamoDB telemetry/event readback"]}
    finally:
        adapter.close()


def check_azure() -> dict:
    from gateway.app.adapters.azure import Adapter

    # A unique queue proves exact delivery without consuming the demo backlog.
    settings = replace(AzureSettings.from_env(), queue=f"smoke-{uuid.uuid4().hex}")
    adapter = Adapter(settings)
    created = False
    try:
        adapter.bootstrap()
        created = True
        value = sample()
        event = {**value, "event_type": "ANOMALY_DETECTED", "severity": "HIGH"}
        for kind, record, write in (("telemetry", value, adapter.write_telemetry),
                                     ("security", event, adapter.write_event)):
            write(record)
            _, digest = encoded_record(record)
            key = f"{kind}/device01/{digest}.json"
            assert json.loads(adapter.container.download_blob(key).readall()) == record, "Blob readback differed"
            saved = adapter.table.get_entity("device01", f"{kind}-{digest}")
            assert json.loads(saved["record_json"]) == record, "Table readback differed"
            adapter.container.delete_blob(key)
            adapter.table.delete_entity("device01", f"{kind}-{digest}")
        messages = list(adapter.queue.receive_messages(messages_per_page=1))
        assert messages and json.loads(messages[0].content) == event, "Queue event readback differed"
        adapter.queue.delete_message(messages[0])
        return {"backend": "azure", "result": "PASS", "checks": ["Blob telemetry/event readback", "Table telemetry/event readback", "Queue event receive/delete"]}
    finally:
        if created:
            adapter.queue.delete_queue()
        adapter.close()


def check_gcp() -> dict:
    from gateway.app.adapters.gcp import TOPICS, build_adapter

    adapter = build_adapter()
    subscriptions = {}
    try:
        for topic in TOPICS:
            name = adapter.subscriber.subscription_path(adapter.settings.project, f"smoke-{uuid.uuid4().hex}")
            adapter.subscriber.create_subscription(request={"name": name, "topic": adapter.topic(topic)}, timeout=10)
            subscriptions[topic] = name
        value = sample()
        event = {**value, "event_type": "ANOMALY_DETECTED", "severity": "HIGH"}
        adapter.write_telemetry(value)
        adapter.write_event(event)
        for topic, subscription in subscriptions.items():
            result = adapter.subscriber.pull(request={"subscription": subscription, "max_messages": 10}, timeout=10)
            expected = value if topic == "iot.telemetry" else event
            assert any(json.loads(item.message.data) == expected for item in result.received_messages), f"{topic} readback differed"
            adapter.subscriber.acknowledge(request={"subscription": subscription,
                                                   "ack_ids": [item.ack_id for item in result.received_messages]}, timeout=10)
        return {"backend": "gcp", "result": "PASS", "checks": ["telemetry publish/pull/ack", "security event publish/pull/ack", "alert routing publish/pull/ack"]}
    finally:
        for name in subscriptions.values():
            adapter.subscriber.delete_subscription(request={"subscription": name}, timeout=10)
        adapter.close()


def run_check(backend: str) -> dict:
    if real_cloud_enabled():
        raise ValueError("Cloud smoke tests are restricted to local emulation")
    return {"aws": check_aws, "azure": check_azure, "gcp": check_gcp}[backend]()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=["aws", "azure", "gcp", "all"],
                        default=os.getenv("CLOUD_BACKEND", "local"))
    args = parser.parse_args()
    if args.backend == "local":
        parser.error("Enable a cloud profile first or specify --backend aws|azure|gcp|all")
    for backend in (["aws", "azure", "gcp"] if args.backend == "all" else [args.backend]):
        print(json.dumps(run_check(backend)), flush=True)


if __name__ == "__main__":
    main()
