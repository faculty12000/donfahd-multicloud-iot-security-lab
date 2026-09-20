"""Always-on SQLite evidence store and optional InfluxDB time-series mirror."""
import json
import os
import sqlite3
from pathlib import Path


class LocalAdapter:
    def __init__(self, database: str):
        Path(database).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(database, check_same_thread=False)
        self.connection.execute("PRAGMA journal_mode=WAL")
        for table in ("telemetry", "security_events"):
            self.connection.execute(f"CREATE TABLE IF NOT EXISTS {table} "
                                    "(id INTEGER PRIMARY KEY, timestamp TEXT, device_id TEXT, source TEXT, payload TEXT)")
        self.connection.commit()

    def _write(self, table: str, record: dict) -> None:
        self.connection.execute(f"INSERT INTO {table}(timestamp,device_id,source,payload) VALUES (?,?,?,?)",
                                (record["timestamp"], record["device_id"], record["source"], json.dumps(record)))
        self.connection.commit()

    def write_telemetry(self, record: dict) -> None:
        self._write("telemetry", record)

    def write_event(self, event: dict) -> None:
        self._write("security_events", event)

    def close(self) -> None:
        self.connection.close()


class InfluxAdapter:
    def __init__(self):
        from influxdb_client import InfluxDBClient
        from influxdb_client.client.write_api import SYNCHRONOUS
        self.bucket = os.getenv("INFLUX_BUCKET", "iot")
        self.org = os.getenv("INFLUX_ORG", "donfahd")
        self.client = InfluxDBClient(url=os.getenv("INFLUX_URL", "http://influxdb:8086"),
                                     token=os.environ["INFLUX_TOKEN"], org=self.org, timeout=5000)
        self.writer = self.client.write_api(write_options=SYNCHRONOUS)

    def write_telemetry(self, record: dict) -> None:
        from influxdb_client import Point
        point = Point("telemetry").tag("device_id", record["device_id"]).tag("source", record["source"])
        for field in ("temperature_c", "humidity_pct", "moisture_pct", "water_temperature_c"):
            point.field(field, float(record[field]))
        point.field("water_level", record["water_level"]).field("pump_state", record["pump_state"])
        point.field("ingested_at", record["ingested_at"])
        self.writer.write(bucket=self.bucket, org=self.org, record=point.time(record["timestamp"]))

    def write_event(self, event: dict) -> None:
        from influxdb_client import Point
        point = Point("security_events")
        for tag in ("event_type", "severity", "device_id", "source"):
            point.tag(tag, event[tag])
        point.field("description", event["description"]).field("count", 1).time(event["timestamp"])
        self.writer.write(bucket=self.bucket, org=self.org, record=point)

    def close(self) -> None:
        self.writer.close()
        self.client.close()
