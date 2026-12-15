# Local verification · 15 December 2026

## Results after updating the four images

Tested revision `81b2e53` in a separate Compose project with fresh volumes, the prior audit’s disposable local credentials and synthetic telemetry. The project-specific gateway image tag prevented changes to the original development image. The Windows host used Python 3.13.14 and the gateway used Python 3.13.18. All six core and monitoring services became healthy. The test stack was stopped afterward.

| Check | Result |
|---|---|
| Compose configuration and build | All profiles validated. Core and monitoring built from [pinned service bases](containers/Dockerfile) and a [pinned Python base](gateway/Dockerfile). Grafana ran as UID 472 |
| Ruff and unit tests | Passed, 69 tests |
| MQTT integration | 5 passed, including valid writes, certificate enforcement, restricted status publish denial and malformed input handling |
| Gateway recovery | The secure ingestion test passed again after restart. This repeat is excluded from the total |
| [Grafana checks](docs/evidence/monitoring-remediation.json) | Health and data source passed. All 14 panel queries returned rows through the Flux API. The earlier screenshot was retained. Browser rendering was not rechecked on 13.2.8 |
| [Cloud emulator tests](docs/multicloud.md) | 3 passed with the local AWS, Azure and GCP emulators. These exercised adapter readback. The full gateway-to-cloud script below was run only in the earlier review |
| Package consistency and advisories | Gateway pip check passed. pip-audit returned no known advisory matches for 55 installed gateway packages and 81 host environment packages. The host includes development tools |
| Image review | Docker Scout found 4, 50, 5 and 2 distinct high or critical IDs respectively in Mosquitto, InfluxDB, Grafana and the gateway. See [package details and applicability](docs/CONTAINER_ADVISORIES.md) |

The three pytest groups cover **77 distinct cases**. The build uses live distribution repositories and resolved transitive dependencies. Digest pins fix the starting images only. No production IAM, device firmware, existing-volume migration or sustained-load testing was performed.

Repeat the [README steps](README.md#run-a-local-experiment). To include the remaining tests, start the emulators with `docker compose --profile aws --profile azure --profile gcp up -d --wait localemu azurite pubsub` and use the host endpoint settings in [the emulator guide](docs/multicloud.md). Run `python -m pytest tests/test_cloud_integration.py -q` from the lab virtual environment. Do not display the generated storage key. Stop the stack with `python lab.py stop`.

For image scans, get the local image names from `docker compose --profile core --profile monitoring images` and run `docker scout cves --only-severity critical,high` with each image name. Use the built images, including the OS updates. The two broker images had identical filesystem layers. Counts are per-image and overlap.

## Earlier review before the image changes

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
| Python review | The initial audit identified pip 26.1.2 (PYSEC-2026-3721). After updating pip the installed environment audit returned no known advisories. At that revision setup and the gateway build requested pip ≥26.2 and <27 |

Repeat the [quick start](README.md#run-a-local-experiment). For the three emulator checks, run `.\.venv\Scripts\python.exe scripts/verify_cloud_pipeline.py` before stopping. Leave the backend selection to the script and avoid overriding it in the shell. Use normal Python with assertions enabled. The script selects each emulator and reconfigures the gateways, so use an isolated project. The three separately marked cloud pytest cases were not run. This review did not exercise the attack demo, Node-RED, OpenTofu, hardware or real provider services.

### Original container review

Docker Scout 1.28.0, filtered to high and critical, counted these distinct advisory IDs per local image. Counts are time-specific, can overlap and do not establish reachable defects.

| Image | Distinct IDs |
|---|---:|
| eclipse-mosquitto 2.1.2-alpine | 20 |
| InfluxDB 2.9.1 | 93 |
| Grafana 13.2.2 | 100 |
| Rebuilt gateway on python 3.13-slim | 12 |

These baseline findings are superseded by the remediation results above. Optional emulator and Node-RED images were outside this scan. No production assurance follows from these results.

Gitleaks 8.30.1 found no matches in the original reachable history. Bandit flagged subprocess boundaries, verifier assertions, temporary paths, SDK fixtures, SQL construction, URL handling and simulation randomness. The SQLite table names are internal and record values are bound. Local AWS credentials are dummy values. Trust the host, Docker daemon, executable search path and environment file. The checks cannot exclude every privacy or configuration risk.
