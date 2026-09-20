# Version 1 verification record

Verified on **2026-09-19 and 2026-09-20** using Windows, Docker Desktop's Linux engine
29.6.2 / Compose 5.3.1, Python 3.14.6 on the host and Python 3.13 in gateway containers.
This report describes **LOCAL EMULATION**, not real AWS/Azure/GCP validation.

## Built

- Two Mosquitto configurations, loopback publication, mTLS, a generated local CA,
  unique client certificates and per-device topic ACLs.
- Python simulator with changing sensor readings, spike/stuck/drift modes, online/
  offline status and a harmless virtual pump. No hardware is required.
- Shared Python gateway validation pipeline; structured logs/events; persistent
  SQLite evidence; optional InfluxDB, S3/DynamoDB, Azure Storage and Pub/Sub adapters.
- LocalEmu, Azurite, official Pub/Sub emulator, provisioned Grafana, optional Node-RED.
- OpenTofu modules, PlatformIO ESP32 example, cross-platform task runner, CI,
  security test reports, threat model, NIST mapping and interview demonstration guide.

## Actually tested

| Check | Observed result |
|---|---|
| Setup rerun | Existing certificates preserved; Compose validation passed |
| `docker compose --profile '*' config --quiet` | Passed |
| Ruff | Passed |
| Full pytest suite with local cloud profiles enabled | **70 passed in 12.01 seconds** (64 unit + 3 MQTT pipeline + 3 cloud integration) |
| MQTT telemetry path | Both simulators → brokers → gateways → persistent SQLite passed |
| Malformed telemetry | Rejected, recorded as `INVALID_PAYLOAD`, absent from telemetry storage |
| Vulnerable broker | Anonymous CONNECT, wildcard disclosure and harmless unauthorized command delivery passed |
| Hardened broker | Trusted TLS 1.3; missing certificate, untrusted server CA and rogue client CA rejected |
| Topic authorization | Authorized own-device command and gateway telemetry delivered; cross-device reads absent and unauthorized publishes denied with MQTT5 PUBACK 135 |
| Virtual actuator demo | Vulnerable pump changed to ON; hardened unauthorized command blocked; authorized positive control worked |
| InfluxDB/Grafana | Authenticated datasource healthy, **all 14 panel queries returned data**, dashboard opened and visually checked in BrowserOS |
| Node-RED | Healthy, mTLS connection established; threshold alert reached secure gateway SQLite storage |
| AWS adapter | S3 and DynamoDB telemetry/event round-trip passed |
| Azure adapter | Blob and Table telemetry/event round-trip, Queue receive/delete passed |
| GCP adapter | All three topics publish/pull/ack passed |
| Full cloud paths | Actual secure simulator → MQTT → gateway → exact cloud record readback passed for AWS, Azure and GCP |
| OpenTofu | All three configurations validated; local AWS plan/apply created `donfahd-iac-demo` S3 bucket and DynamoDB table |
| ESP32 | PlatformIO build succeeded; RAM 39,492/327,680 bytes, flash 639,441/1,310,720 bytes |
| Dependency audit | `pip-audit -r requirements.txt`: no known vulnerabilities reported at verification time |
| Secret scan | Gitleaks 8.30.1 scanned staged source without findings; generated `.env`, keys, certificates, state and local evidence excluded |

The core negative tests include successful authorized operations. A missing broker
therefore cannot be counted as proof of access denial. A successful SUBACK alone is
not treated as a successful unauthorized read: the test checks actual message delivery.
Absence checks use a bounded one-second window and are lab evidence, not a formal proof.

Snapshot evidence is in [evidence/](evidence/). Fresh runs write JSON/Markdown to ignored
`security/test-results/`. The cloud pipeline verifier restores `CLOUD_BACKEND=local`
after exercising each cloud. Scoped InfluxDB tokens are preserved across restart;
the one-time token-return behavior has a regression test.

## Fixed during verification

1. Exclusively internal Docker networks did not publish host ports on this engine.
   Published roles now use separate bridge networks; only the shared backend network
   is internal. Every host bind remains `127.0.0.1`.
2. Python's strict X.509 checks rejected certificates missing AKI/SKI. The generator
   now produces correct extensions; verification was never disabled.
3. Current Pub/Sub SDK generated transports use `google.pubsub_v1`; imports were fixed.
4. InfluxDB 2.9 redacts existing tokens on GET. Setup now preserves locally saved
   tokens by authorization ID instead of replacing them with an empty string.
5. The task runner now restores configured cloud/monitoring dependencies before
   restarting gateways. Basic setup still starts no optional components.
6. ESP32 compilation required a shorter PlatformIO cache path on Windows; a source
   type mismatch was corrected and compilation completed.

## Failed / unresolved / not executed

No known failures remain in the exercised Version 1 paths. The following are deliberate
limits, and are **not** claimed as tested:

- Real cloud accounts, production IAM/RBAC, AWS IoT Core or Azure IoT Hub.
- Physical ESP32 upload, Wi-Fi/sensor behavior, hardware TLS or actuation.
- Manual Wireshark packet capture comparison.
- GitHub-hosted execution of the supplied Actions workflow; checks were run locally.
- Production load, adversarial resource exhaustion, HA, certificate revocation
  distribution, firmware signing/OTA, secure boot or attestation.
- Durable replay to unavailable optional mirrors. SQLite keeps accepted local evidence,
  but cloud/InfluxDB writes are best effort and can be lost until manually replayed.

## Resource snapshot

`docker stats --no-stream` on 2026-09-20, during this small demonstration:

| Component group | Observed container memory |
|---|---:|
| Two brokers + two gateways | About 99 MiB |
| InfluxDB + Grafana | About 414 MiB |
| Node-RED | About 148 MiB |
| LocalEmu | About 301 MiB |
| Azurite | About 132 MiB |
| Pub/Sub emulator | About 300 MiB |
| All measured lab containers | About 1.46 GiB |

These are process snapshots, not minimum machine requirements or capacity benchmarks.
Docker's VM reported a 23.08 GiB memory ceiling; an 8 GiB host was not separately tested.
Allow substantial additional memory for Docker/WSL, the OS, builds and browser. Selected
images occupy roughly 7–9 GB before caches/state, with shared layers affecting totals.
The base lab target remains an 8 GB RAM / 4-thread laptop; optional profiles increase use.

## Local URLs and credentials

| Component | URL | Credentials |
|---|---|---|
| Grafana | http://127.0.0.1:3001/d/donfahd-iot-security | `admin`; `GRAFANA_ADMIN_PASSWORD` in `.env` |
| InfluxDB | http://127.0.0.1:8086 | `INFLUX_USERNAME` / `INFLUX_PASSWORD` in `.env` |
| Optional Node-RED | http://127.0.0.1:1880 | `admin`; `NODERED_ADMIN_PASSWORD` in `.env` |
| Optional LocalEmu dashboard | http://127.0.0.1:4566/_localemu/dashboard | Local-only emulator dashboard |

The completed workspace keeps core + monitoring running. Optional cloud emulators and
Node-RED are stopped after verification to conserve resources; their tasks start them
again. LocalEmu/Azurite data volumes persist; Pub/Sub emulator state is ephemeral.
All generated credentials and private keys remain local and are omitted from Git and
the source archive. No real cloud credentials were required.

## First commands and exact demo sequence

From the repository root, setup is already complete on the implementation host. A
fresh clone needs `python lab.py setup` first. GNU Make equivalents are also available.

```powershell
cd 'H:\my code\donfahd-multicloud-iot-security-lab'
python lab.py core
python lab.py monitoring
python lab.py simulator --device device01
```

Leave the simulator running and open Grafana. In a second terminal at the same path:

```powershell
# Compare vulnerable command delivery and hardened denial using a virtual actuator.
python lab.py attack-demo
python lab.py security-test

# Show normal mTLS telemetry followed by a simulated anomaly.
python lab.py simulator --mode secure --device device02 --count 5
python lab.py simulator --mode secure --device device02 --attack spike --count 10

# Local AWS integration.
python lab.py aws
python lab.py simulator --mode secure --count 5
python lab.py cloud-test

# Local Azure integration.
python lab.py azure
python lab.py simulator --mode secure --count 5
python lab.py cloud-test

# Local GCP integration.
python lab.py gcp
python lab.py simulator --mode secure --count 5
python lab.py cloud-test

# Return to local storage; stop everything when finished.
python lab.py local
python lab.py stop
```

For exhaustive cloud pipeline evidence, run the repository virtualenv Python on
`scripts/verify_cloud_pipeline.py`. To check current dashboard queries after publishing
data, run it on `scripts/verify_monitoring.py`.

## Single most useful next improvement

Add a durable adapter outbox with retry/replay and delivery status, so an emulator or
monitoring outage cannot silently leave optional destinations behind the local evidence.
