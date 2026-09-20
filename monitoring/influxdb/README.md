# Time-series storage

The lab pins InfluxDB OSS **2.9.1**, using the v2 write API and Flux query API. The newest major line is InfluxDB 3; it does not execute Flux. Upgrading to 3 requires changing dashboard queries and provisioning, not just the image tag. See [upstream verification](../../docs/upstream-monitoring.md).

Setup initializes the organization and bucket from `INFLUXDB_ORG` and `INFLUXDB_BUCKET`. Persistent data lives in the Compose `influxdb_data` volume. Do not delete this volume unless you intend to reset the lab. Use limited bucket-write and bucket-read tokens for gateway and Grafana respectively; the initialization token is administrative.

| Measurement | Tags | Fields |
| --- | --- | --- |
| `telemetry` | `device_id`, `source` | `temperature_c`, `humidity_pct`, `moisture_pct`, `water_temperature_c`, `water_level`, `pump_state`, `ingested_at` |
| `security_events` | `event_type`, `severity`, `device_id`, `source` | `description` |

The point timestamp records the event time. `ingested_at` is the gateway's UTC receipt time. Sensor names include units, `pump_state` is boolean, and `water_level` is a string. The `source` tag distinguishes secure and deliberately vulnerable ingestion paths; the payload cannot override it.

Measurements are append-oriented, but InfluxDB overwrites matching measurement/tag/timestamp/field values. Counts therefore describe stored points, not exactly-once delivery or total MQTT packets. For forensic capture, use gateway structured logs in addition to these dashboard counts.
