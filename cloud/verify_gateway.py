"""Read back the gateway's most recent stored telemetry from its selected local cloud."""
import json
import os
import sqlite3
import time

from cloud.settings import encoded_record, real_cloud_enabled


def main() -> None:
    if real_cloud_enabled():
        raise ValueError("Verification is local-only")
    backend = os.getenv("CLOUD_BACKEND", "local")
    if backend not in {"aws", "azure", "gcp"}:
        raise ValueError("Select a cloud backend and publish telemetry first")
    connection = sqlite3.connect(os.getenv("SQLITE_PATH", "/data/lab.db"))
    row = connection.execute("SELECT payload FROM telemetry ORDER BY id DESC LIMIT 1").fetchone()
    connection.close()
    if row is None:
        raise ValueError("Publish a simulator sample first")
    record = json.loads(row[0])
    _, digest = encoded_record(record)
    key = f"telemetry/{record['device_id']}/{digest}.json"
    if backend == "aws":
        from gateway.app.adapters.aws import build_adapter
        adapter = build_adapter()
        stored = json.loads(adapter.s3.get_object(Bucket=adapter.settings.bucket, Key=key)["Body"].read())
        assert stored == record
    elif backend == "azure":
        from gateway.app.adapters.azure import build_adapter
        adapter = build_adapter()
        assert json.loads(adapter.container.download_blob(key).readall()) == record
    else:
        from gateway.app.adapters.gcp import build_adapter
        adapter = build_adapter()
        matched = False
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline and not matched:
            result = adapter.subscriber.pull(request={"subscription": adapter.subscription("iot.telemetry"),
                                                       "max_messages": 100}, timeout=10)
            matched = any(json.loads(item.message.data) == record for item in result.received_messages)
            if result.received_messages:
                adapter.subscriber.acknowledge(request={"subscription": adapter.subscription("iot.telemetry"),
                    "ack_ids": [item.ack_id for item in result.received_messages]}, timeout=10)
        assert matched, "Latest gateway record did not reach Pub/Sub"
    adapter.close()
    print(json.dumps({"backend": backend, "result": "PASS", "device_id": record["device_id"],
                      "timestamp": record["timestamp"], "path": "Simulator -> MQTT -> gateway -> cloud readback"}))


if __name__ == "__main__":
    main()
