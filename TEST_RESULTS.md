# Local verification · 15 December 2026

The baseline was `ceeff68`. The [September record](docs/verification.md) is retained as historical evidence. The following checks used a separate checkout, a distinct Compose project and gateway image tag, fresh local certificates, disposable credentials and synthetic readings. Windows host, Python 3.13.14, Docker Desktop Linux engine 29.10.1. The Compose image name was isolated so an existing lab image would not be replaced. The stack was stopped afterward.

| Check | Observation |
|---|---|
| Setup and Compose configuration | Fresh setup generated a CA and six service/device identities. Six monitoring/core containers reached healthy state. No paid accounts |
| `python lab.py test` | Ruff passed. 69 passed, 8 deselected |
| `python lab.py integration-test` | 5 passed, 72 deselected. Both transports persisted readings. Malformed input produced an event without adding telemetry |
| [Identity and ACL](tests/test_secure_integration.py) | A valid device connected. The client without a certificate failed to connect. The restricted identity received MQTT reason 135 on device status while authorized writes succeeded |
| [Gateway tests](tests/test_gateway.py) | Includes duplicate keys, non-finite values, invalid descriptions, identity mismatch, backend error handling and threshold events |
| Restart | Restarted only gateway-secure, waited for healthy state and repeated the secure persistence case. 1 passed. No assertion about data during downtime |
| [Monitoring evidence](docs/evidence/monitoring-december.json) | Grafana API and data source healthy. All 14 queries returned rows using the default 30-minute window. The verifier submits panel Flux to InfluxDB directly. A separate [browser capture](docs/evidence/dashboard.png) shows the 10-minute view |
| [Cloud readback](docs/evidence/cloud-december.json) | The selected gateway record matched an S3-compatible object, an Azurite blob and a Pub/Sub emulator message in successive runs. The script restored the local backend |
| Python review | The initial audit identified pip 26.1.2 (PYSEC-2026-3721). After updating pip the installed environment audit returned no known advisories. Setup and gateway build now request pip ≥26.2 and <27 |

Repeat the [quick start](README.md#run-a-local-experiment). For the three emulator checks, run `.\.venv\Scripts\python.exe scripts/verify_cloud_pipeline.py` before stopping. Leave the backend selection to the script and avoid overriding it in the shell. Use normal Python with assertions enabled. The script selects each emulator and reconfigures the gateways, so use an isolated project. The three separately marked cloud pytest cases were not run. This review did not exercise the attack demo, Node-RED, OpenTofu, hardware or real provider services.

## Container review

Docker Scout 1.28.0, filtered to high and critical, counted these distinct advisory IDs per local image. Counts are time-specific, can overlap and do not establish reachable defects.

| Image | Distinct IDs |
|---|---:|
| eclipse-mosquitto 2.1.2-alpine | 20 |
| InfluxDB 2.9.1 | 93 |
| Grafana 13.2.2 | 100 |
| Rebuilt gateway on python 3.13-slim | 12 |

These remain open. Review affected packages and fixed releases, rebuild and repeat the control and compatibility tests before distribution. Optional emulator and Node-RED images were outside this scan. No production assurance follows from these results.

Gitleaks 8.30.1 found no matches in the original reachable history. Bandit flagged subprocess boundaries, verifier assertions, temporary paths, SDK fixtures, SQL construction, URL handling and simulation randomness. The SQLite table names are internal and record values are bound. Local AWS credentials are dummy values. Trust the host, Docker daemon, executable search path and environment file. The checks cannot exclude every privacy or configuration risk.
