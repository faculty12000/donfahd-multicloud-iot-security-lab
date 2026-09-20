# DonFahd Multi-Cloud IoT Security Lab

## Start here — what have we built?

We built a small IoT system on your computer so you can **watch devices send data,
try an unauthorized action, and then see security controls block it**.

An IoT device could be a sensor, smart meter or connected machine. Our Python simulator
pretends to be that device. It sends made-up but changing readings and has a virtual
pump. The plant/water readings are just an example; this is an IoT security lab, not a
farming application. You need no physical sensors, ESP32 or paid cloud account to start.

**Already logged into Grafana?** Open PowerShell and run this:

```powershell
cd 'H:\my code\donfahd-multicloud-iot-security-lab'
python lab.py simulator --mode secure --device device01
```

Leave the terminal running. In Grafana, choose **All** devices, **All** ingestion sources
and **Last 30 minutes**. Readings should start updating. If the services are stopped,
do Step 1 below first.

## How the system works

```text
Simulated device → MQTT broker → Python gateway → InfluxDB → Grafana
                                     ↓
                               SQLite evidence
                                     +
                         Optional local cloud copy
```

The device sends a reading. The broker passes it to the gateway. The gateway checks
the message and stores it. Grafana displays the stored readings; it does not create
them. Even with a cloud backend selected, Grafana continues to read InfluxDB.

| Tool | What it does here | Why we chose it |
|---|---|---|
| Docker + Compose | Runs services in containers and starts the groups you select. | Repeatable setup without installing every server on Windows. |
| Python simulator | Pretends to be a sensor and virtual pump. | Learn and test without buying hardware. |
| Mosquitto | Receives MQTT messages and passes them to subscribers. | Small broker with TLS and topic permissions. |
| Python gateway | Validates messages, adds receipt time, stores readings and records events. | One pipeline can use different cloud adapters. |
| SQLite | Keeps local telemetry and security-event evidence. | No separate database server needed for the basic demo. |
| InfluxDB | Stores time-stamped readings for charts. | Suits values that change over time; we use v2 for Flux queries. |
| Grafana | Displays sensor values, trends and recorded events. | A ready-made dashboard makes results visible. |

### A few useful words

- **Telemetry:** readings sent by a device, such as temperature.
- **MQTT:** the messaging protocol used to send those readings.
- **Topic:** a message address, such as `devices/device01/telemetry`.
- **Publish / subscribe:** send a message / ask to receive matching messages.
- **TLS:** encrypts traffic and lets a client verify the server.
- **mTLS:** both sides present certificates; the broker verifies the device too.
- **Certificate:** a signed identity document. Its private key must remain secret.
- **ACL:** the permission list that decides which topics an identity may use.
- **Adapter:** code that sends the same validated data to a different backend.

## Step 1 — Start the lab

Open Docker Desktop and wait until its engine is running. In PowerShell:

```powershell
cd 'H:\my code\donfahd-multicloud-iot-security-lab'
python lab.py monitoring
python lab.py status
```

`monitoring` starts the brokers, gateways, InfluxDB and Grafana. Status should show
them as **healthy**. Setup is already complete on this computer. On a fresh clone,
install Python 3.13+ and Docker, then run `python lab.py setup` once first. Setup
generates local passwords and certificates; no real cloud credentials are needed.
You do not need to activate a Python environment when using `python lab.py`.

Open [Grafana](http://127.0.0.1:3001/d/donfahd-iot-security). Username: `admin`.
The password is `GRAFANA_ADMIN_PASSWORD` in the local `.env`. Since you are already
logged in, keep your existing browser tab open.

## Step 2 — Send normal readings

```powershell
python lab.py simulator --mode secure --device device01
```

Each JSON line in PowerShell is a reading. `temperature_c` means degrees Celsius;
`humidity_pct` means humidity percentage; `pump_state` is the virtual pump's on/off state.

In Grafana, choose **device01** and **secure**, or leave both filters at **All**.
Use **Last 30 minutes** and the five-second refresh. Watch the sensor values and graphs.

| Panel | How to read it |
|---|---|
| Temperature, humidity, moisture, water temperature | Latest stored values. The graphs show their history. |
| Accepted MQTT telemetry | Validated readings stored by the gateway, not every broker packet. |
| Security events / detected anomalies | Events recorded by our rules, not every possible attack. |
| Receipt age | How long ago data arrived. It suggests activity; it is not proof of a live hardware connection. |
| Virtual pump state | A software boolean. No physical pump is controlled. |

Press **Ctrl+C** to stop the simulator. Docker services keep running. Charts retain
old readings within the time range; stopping a device does not erase its history.
If you see **No data**, send new readings and check the device/source/time filters.

## Step 3 — Make an unusual reading appear

Stop the previous simulator, then run:

```powershell
python lab.py simulator --mode secure --device device01 --attack spike --count 15
```

This sends 15 samples and exits. Every fifth sample has an artificial temperature
spike. Watch the temperature graph and anomaly count. Here, `attack` means simulated
sensor behavior; it does not attack another computer. A strange reading is not proof
of a cyberattack.

You can also try `--attack stuck` for a fixed temperature or `--attack drift` for a
gradually increasing temperature. Our simple threshold rules do not yet have a
special detector for every stuck or drifting sensor.

## Step 4 — See why security matters

We built two brokers deliberately:

| | Vulnerable | Hardened |
|---|---|---|
| Port | 1883 | 8883 |
| Traffic | Plaintext | Encrypted TLS |
| Identity | Anonymous access allowed | Trusted client certificate required |
| Topic permissions | Broad access | Restricted per device |

For example, device01 may send its telemetry and receive its commands. It must not
read device02's private topics or send device02 commands.

Stop any simulator first, keep the lab running, and run:

```powershell
python lab.py attack-demo
python lab.py security-test
```

The demo creates its own temporary simulated clients. On the vulnerable broker,
an anonymous client reads telemetry and sends an unauthorized command: you will see
`PUMP STATE CHANGED TO ON`. On the hardened broker, the restricted client cannot
read the telemetry and its command is blocked. An authorized command still succeeds.

The tests print PASS/FAIL evidence and save reports in `security/test-results/`.
**TLS protects the connection; ACLs restrict topic access. Both matter.** Broker
denials appear in reports/logs; not every denied attempt is counted in Grafana.

**LAB ONLY:** keep the vulnerable broker on loopback. Never expose it to the public
Internet or run these exercises against other people's systems. The pump is virtual.

## Step 5 — Try a local cloud backend

These tools run on your computer, not in paid cloud accounts. Try one at a time.

| Tool | What it demonstrates |
|---|---|
| LocalEmu | AWS-compatible S3 object storage and DynamoDB records. |
| Azurite | Azure Blob, Queue and Table Storage. It does **not** emulate Azure IoT Hub. |
| Google Pub/Sub emulator | Messaging topics for telemetry, security events and alerts. |

We chose emulators so you can learn cloud SDKs without a recurring cloud bill.
Start with AWS:

```powershell
python lab.py aws
python lab.py simulator --mode secure --device device01 --count 5
python lab.py cloud-test
```

The first command starts LocalEmu and selects the AWS adapter. The second sends new
readings through the gateway. The third runs independent write/read checks and should
report PASS. You can inspect [LocalEmu's dashboard](http://127.0.0.1:4566/_localemu/dashboard).

Repeat those three commands with `azure` or `gcp` instead of `aws` to try the others.
`cloud-test` checks the currently selected backend. SQLite evidence and enabled
InfluxDB monitoring continue alongside it.

`python lab.py local` returns the gateway to local storage. It does not stop existing
optional containers. `python lab.py stop` stops all lab services. Your backend and
monitoring choices persist in `.env` and are restored next time you start.

Emulators are useful for practice, but their success does not prove production IAM,
cloud networking or managed IoT security. See [multi-cloud details](docs/multicloud.md).

## What about the other tools?

| Tool | Why it is here / how to use it |
|---|---|
| Node-RED | Optional visual automation: receives secure telemetry, checks thresholds and sends an alert. Run `python lab.py nodered`, then open http://127.0.0.1:1880. User `admin`; password `NODERED_ADMIN_PASSWORD` in `.env`. Skip it initially. |
| OpenTofu | Infrastructure as Code: defines resources in files rather than creating them manually. The AWS example creates local S3/DynamoDB resources. Azure/GCP examples describe local contracts, not actual emulator provisioning. See [instructions](docs/multicloud.md#opentofu). |
| ESP32 + PlatformIO | Optional real-device firmware and its build tool. This can replace the Python simulator later. The code compiled; physical hardware was not tested. See [ESP32 guide](esp32/README.md). |
| pytest + Ruff | Automated behavior tests and Python code checks. Run `python lab.py test`. With core running, `python lab.py integration-test` checks the actual telemetry path. |
| Gitleaks + pip-audit | Check for accidentally committed secrets and known dependency vulnerabilities. Helpful checks, not a guarantee of security. |
| Git + GitHub Actions | Git saves code history. Actions runs the configured checks after a push to GitHub; it does not deploy paid cloud infrastructure. |

## Files to know

| File/folder | Contents |
|---|---|
| `lab.py` / `docker-compose.yml` | Commands, services, ports, networks and optional profiles. |
| `simulator/` / `mqtt/` | Sensor behavior, broker settings and topic permissions. |
| `gateway/` | Validation, storage and cloud adapters. |
| `cloud/` / `infrastructure/` | Emulator examples/tests and OpenTofu files. |
| `monitoring/` | Grafana dashboard, InfluxDB notes and Node-RED flow. |
| `security/` / `tests/` | Controlled exercises and automated checks. |
| `.env` | Generated local passwords/settings. **Never commit or share it.** |
| `mqtt/certificates/` | Generated identities and private keys. **Never commit or share private keys.** |

## Daily use: five commands to remember

```powershell
python lab.py monitoring                                # Start core + dashboard
python lab.py simulator --mode secure --device device01  # Send readings; Ctrl+C stops it
python lab.py attack-demo                               # Compare both security modes
python lab.py status                                    # Check health
python lab.py stop                                      # Stop services; preserve data
```

Use `stop` for normal shutdown. `reset --yes` and `clean --yes` delete the lab's stored
Docker-volume data, so use them only when you intend to start with empty storage.

Start with Steps 1–4. Learn where a reading travels and why identity, encryption and
permissions are separate controls. Then try one cloud backend. You do not need every
optional tool at once.

The initial build passed 70 tests plus live security and dashboard checks. Read the
[verification record](docs/verification.md) for the exact scope and limitations.
The next useful improvement is retry/replay when an optional backend is offline.

Further reading: [technical reference](docs/technical-reference.md) ·
[troubleshooting](docs/troubleshooting.md) · [interview demo](docs/portfolio-guide.md).
