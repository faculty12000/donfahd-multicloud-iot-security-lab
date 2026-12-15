# DonFahd Multi-Cloud IoT Security Lab

![Python](https://img.shields.io/badge/Python-3.13-345675) ![MQTT](https://img.shields.io/badge/MQTT-mTLS-00695d) ![Docker](https://img.shields.io/badge/Docker-Compose-2563a5) ![Deployment](https://img.shields.io/badge/Cloud-local_emulators-52586a)

**Can an authenticated device write to another device’s topic? What evidence survives when a downstream service fails?** This lab uses simulated sensors to study MQTT permissions, telemetry integrity and monitoring on one computer. No hardware, cloud subscription or paid API is required.

[Beginner walkthrough](docs/walkthrough.md) · [Architecture](docs/architecture.md) · [Threat model](docs/security-model.md) · [Latest evidence](TEST_RESULTS.md)

![Running Grafana dashboard with synthetic readings and events from both local MQTT paths](docs/evidence/dashboard.png)

The screenshot comes from the earlier Grafana 13.2.2 local run with deliberate temperature spikes. Counts vary with the time window. Events are gateway observations. A threshold crossing alone cannot establish compromise.

## How it works

```mermaid
flowchart LR
    D[Python device simulator] -->|mTLS| S[Mosquitto with topic ACLs]
    D -->|Optional anonymous control| V[Plaintext broker]
    S --> GS[Secure gateway]
    V --> GV[Comparison gateway]
    GS --> A[(Secure SQLite)]
    GV --> B[(Comparison SQLite)]
    GS --> M[Optional mirrors]
    GV --> M
    M --> I[(InfluxDB)] --> G[Grafana]
    M --> C[One selected local cloud emulator]
```

Each Python gateway checks message size, JSON, topic identity and schema. It adds receipt metadata, writes to SQLite and then attempts optional mirrors. Malformed inputs produce rejection events. A failed mirror leaves local evidence but has no durable replay queue. Each broker has a separate gateway volume.

| Where to look | What it demonstrates |
|---|---|
| [Simulator](simulator/simulator.py) and [ESP32 example](esp32/README.md) | Synthetic data, virtual pump and optional firmware |
| [Certificate generator](scripts/generate_certs.py) and [broker ACL](mqtt/secure/acl) | Local CA, per-client identities and topic permissions |
| [Gateway](gateway/app/main.py) and [schema](gateway/app/schemas.py) | Validation, threshold rules, receipt time and event classification |
| [Adapters](gateway/app/adapters) and [cloud settings](cloud/settings.py) | SQLite, InfluxDB, LocalEmu, Azurite and Pub/Sub emulator |
| [Compose](docker-compose.yml), [monitoring](monitoring) and [tests](tests) | Service topology, Grafana provisioning, optional Node-RED and verification |

## Run a local experiment

Use Docker Compose with Linux containers, BuildKit and Python 3.13. Install dependencies and images with internet access. Use a clean checkout and a trusted local Docker host. The comparison broker on port 1883 intentionally accepts anonymous clients. Keep all published ports on loopback.

```powershell
python lab.py setup
python lab.py test
python lab.py monitoring
python lab.py integration-test
python lab.py simulator --mode secure --device device01 --count 15 --interval 0.5 --attack spike --seed 8
.\.venv\Scripts\python.exe scripts/verify_monitoring.py
```

Setup creates a virtual environment, replaces `GENERATE` placeholders in the ignored `.env` and creates private identities under `mqtt/certificates/`. Leave `CLOUD_MODE=local`, `CLOUD_BACKEND=local` and `ALLOW_REAL_CLOUD=false`. Use `python lab.py secure` alone for the protected MQTT path without the comparison broker on a fresh installation. The full exercise above starts both brokers and enables monitoring.

Open [Grafana](http://127.0.0.1:3001/d/donfahd-iot-security) with the locally generated admin credentials in `.env`. Compare the two ingestion sources. The secure path should show synthetic spikes and threshold events. See [configuration details](docs/technical-reference.md) and [troubleshooting](docs/troubleshooting.md). Finish with `python lab.py stop` to preserve local volumes. On Unix, substitute `.venv/bin/python` for the Windows interpreter path.

## Updating an existing lab

The [service images](containers/Dockerfile) and [gateway](gateway/Dockerfile) use pinned upstream digests. BuildKit applies distribution updates during the build. Save a restorable backup before using a newer database with existing volumes. The review used fresh volumes. Keep the earlier working images and backup until you confirm your own data migrated.

From the repository root after setup, run `docker compose --profile core --profile monitoring build --pull --no-cache`, then repeat the monitoring and test commands above. Review the [advisory register](docs/CONTAINER_ADVISORIES.md) before sharing images. Three critical IDs remain in InfluxDB. Use an isolated machine for the lab.

## What was verified

On 15 December 2026, 69 unit tests, 5 MQTT integration tests and 3 local emulator tests passed. Grafana and its data source were healthy. All 14 configured queries returned rows. The gateway resumed ingestion after restart. Each [local emulator](docs/multicloud.md) passed its adapter test. The earlier run also checked gateway readback one backend at a time. [Results and remaining image advisories](TEST_RESULTS.md) distinguish this run from [earlier work](docs/verification.md).

Real cloud IAM, physical devices and production availability remain unverified in this review. An authenticated sensor can still lie. Receipt age is an estimate of connectivity. Priorities include updating affected images, testing recovery with a durable outbox and validating physical devices separately.

## Contribution and research relevance

**[Fahad Mohammed Gibrine](https://github.com/faculty12000)** · Technology and Cybersecurity Consultant

I integrated simulated devices, certificate-based MQTT permissions, a Python validation gateway and storage adapters into a local lab. I used synthetic telemetry to compare access decisions with the evidence available to operators. The portfolio review, additional checks and documentation used AI assistance.

The same questions arise when an autonomous system invokes a tool. Which identity was accepted, which action was authorized, and what record would let an investigator reconstruct the outcome? The lab demonstrates those engineering patterns using MQTT. Its anomaly rules use fixed thresholds. It does not train or evaluate an AI model.

The project retains its [MIT license](LICENSE). Eclipse Mosquitto and Paho, Python cryptography and jsonschema, Docker, InfluxDB, Grafana, Node-RED, LocalEmu, Azurite and the Google Cloud SDK retain their own licenses. See the [MQTT](docs/upstream-mqtt.md), [monitoring](docs/upstream-monitoring.md) and [cloud](docs/upstream-cloud.md) upstream notes. Review third-party terms separately before distributing images.
