# Presenting the lab

Lead with the question: **How does a local IoT system enforce device identity and preserve useful evidence when an untrusted client tries to read telemetry or issue commands?** Explain that the hydroponics data is simply the first understandable workload; the architecture applies to sensors, energy meters, industrial telemetry or asset tracking.

## Three-minute demonstration

Prepare with `python lab.py core` and `python lab.py monitoring`. Sign into Grafana locally before presenting; keep `.env` and private keys off screen. Start `python lab.py simulator --mode secure --device device02` in a separate terminal, then begin:

| Time | Show | Explain |
| --- | --- | --- |
| 0:00–0:30 | Grafana sensors and telemetry curves | Data comes from an identified MQTT client through schema validation into storage. Show the secure source filter. |
| 0:30–1:20 | `python lab.py attack-demo` | Anonymous wildcard telemetry reveals the device/topic convention; an unauthorized command changes a virtual pump on the vulnerable path. |
| 1:20–2:00 | Hardened half of the same demo | The restricted authenticated tester receives no device telemetry, its command publish is denied, and an authorized gateway positive control still succeeds. |
| 2:00–2:30 | `python lab.py security-test` and generated report | Verify missing-certificate rejection, server trust and cross-device boundaries. Explain why negative tests also need positive controls. |
| 2:30–3:00 | Architecture and source/event filters | Separate transport trust from cloud adapter choice. State one limit honestly: no durable cloud outbox and no real-cloud IAM assurance from emulator tests. |

The attack demo is self-contained and publishes its own samples. It does not control physical hardware. It infers the command topic from the lab's public topic convention, rather than claiming that unobserved command topics are automatically discoverable through MQTT.

## Longer multi-cloud demonstration

Use `python lab.py aws`, then `python lab.py cloud-test --backend aws`; repeat with `azure` and `gcp`. Send new simulator telemetry after each selection. Show the resulting SDK readback and explain that one gateway pipeline uses different adapters. Return to `python lab.py local` when finished. The [multi-cloud guide](multicloud.md) explains storage mappings, persistence and emulator limitations.

For an anomaly, run `python lab.py simulator --mode secure --device device01 --attack spike --count 8`. Compare the sensor curve with the anomaly count. A threshold breach is not proof of a cyberattack; stuck/drift simulations may require more sophisticated detectors than the included threshold rules.

## Evidence to include in a portfolio

- A clean architecture/trust-boundary diagram and the vulnerable-versus-hardened test report.
- A screenshot of the dashboard with source labels visible and no secrets, personal host information or authentication tokens.
- A short recording of the virtual actuator comparison, including the authorized positive control.
- The actual verification report listing executed, failed and unexecuted checks separately.
- A concise explanation of configuration guards, schema validation, least-privilege topics and the cloud adapter contract.

Do not present a local emulator as a real AWS/Azure/GCP deployment. Do not claim NIST certification or production readiness. An ESP32 compilation is not a hardware test. Being precise about those boundaries demonstrates engineering judgment.

## Interview discussion

Be ready to explain why TLS alone does not authorize topics; why broker identity, payload identity and physical truth differ; why a wildcard SUBACK does not prove message disclosure; why a stale dashboard is not reliable connection telemetry; and why MQTT QoS does not guarantee exactly-once cloud writes.

The most useful next improvement is a **durable gateway outbox with replay and idempotent delivery**, so backend outages can recover automatically while preserving the local audit trail. Scope and test this before adding larger infrastructure.
