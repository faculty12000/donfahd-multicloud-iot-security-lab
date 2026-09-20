# Threat model and security boundaries

**The anonymous broker is intentionally vulnerable. Run it only in the local lab.** Published ports bind to `127.0.0.1` by default. Host administrators, the Docker daemon and the machine's operating system are trusted. A user who controls them can read `.env`, mounted device keys, databases and containers.

## Assets and adversaries

Assets include device private keys, the CA signing key, trustworthy device/topic binding, telemetry confidentiality, command authorization, cloud credentials, and stored security evidence. The attacker demonstration represents an untrusted MQTT client. The compromised-device case has a valid device identity but should remain confined to its own topics. A stolen gateway identity is a higher-impact case because it may read all device telemetry and issue commands.

| Threat | Deliberately vulnerable path | Hardened path / remaining limitation |
| --- | --- | --- |
| Unauthorized subscriber | Anonymous `#` exposes telemetry | Client certificates and ACLs restrict delivery. TLS only protects data in transit. |
| Unauthorized publisher | Anonymous command publication changes a virtual actuator | Per-topic writes deny other devices and the limited tester. The gateway is an authorized controller. |
| Compromised device | No identity boundary | Certificate CN isolates device topics. The device can still lie about its own readings. |
| Credential theft | No credentials required | Unique leaf keys limit identity sharing; ignored generated secrets, minimal mounts and nonroot runtime reduce exposure. No hardware-backed key storage or automated revocation. |
| Insecure transport | Sensor/command contents travel in plaintext | Server chain/hostname verification and mTLS on port 8883. Metadata/timing can still be visible. |
| Excessive authorization | Broad anonymous topic access | Explicit allowlist ACL; everything else denied. Gateway permissions are intentionally broader than device permissions. |
| Malformed telemetry | Any client can send arbitrary input | Gateway checks size, schema and identity/topic match before storage. This is not anti-replay or physical-sensor attestation. |
| Cloud misconfiguration | Emulator APIs resemble real services | Local endpoint validation, dummy/local credentials and explicit real-mode gates. Emulators do not prove real-cloud IAM or network security. |
| Monitoring compromise | Local tools can display intentionally hostile data | UI credentials, bucket-scoped tokens and separate identity for Node-RED. Docker host compromise remains out of scope. |

## Identity and authorization

The local CA signs separate broker, `device01`, `device02`, `gateway`, `security-tester` and `nodered` identities. Only the CA certificate is distributed; the signing key is not mounted into runtime services. Broker SANs cover local hostnames and can be extended deliberately for a private-LAN hardware demo. Leaf keys/certificates are generated locally and excluded from Git.

| Identity | Read | Write |
| --- | --- | --- |
| `device01` | `devices/device01/commands` | Own telemetry and status |
| `device02` | `devices/device02/commands` | Own telemetry and status |
| `gateway` | All device telemetry/status and `security/#` | Device commands and `security/#` |
| `security-tester` | Its tester/health namespace | Its tester/health namespace |
| `nodered` | Device telemetry | `security/alerts` |

Gateway privilege supports the authorized command positive control. It does not make the gateway an untrusted attacker identity. A subscriber can receive a successful SUBACK for a broad filter while individual messages are filtered by ACL: the automated security tests check actual delivery and denial behavior, with positive controls proving the allowed path is alive.

## Evidence model

Security event JSON has `timestamp`, `event_type`, `severity`, `device_id`, `source` and `description`. The shared event vocabulary includes connection/disconnection claims, invalid payloads, unauthorized access, anomalies, commands, certificate errors and backend failures. Defining a name does not imply that every component automatically produces that event.

Gateway structured logs use `timestamp`, `device_id`, `source`, `event_type`, `severity`, and `message`. Validation errors omit raw hostile payloads. Mirror failures record exception types rather than credentials embedded in SDK error strings. Authentication/ACL denials are visible in Mosquitto logs and test reports; the dashboard is **not** a complete broker-denial ingestion pipeline or SIEM. The connectivity panel reports receipt age and must not be presented as a verified physical connection state.

Unit tests check parsing, local configuration guards and persistence behavior. Live MQTT tests exercise vulnerable disclosure, TLS trust, certificate-less rejection and cross-device ACLs. Packet inspection remains a separate Wireshark exercise; encrypted payload visibility is not claimed from an invented capture.

## Scope and lifecycle

Security scripts allow loopback by default. An explicit private-lab option permits approved RFC1918 addresses/Docker targets, with hostname resolution validated before network use. Public targets and broad public scans are outside scope. Demonstrations manipulate a virtual pump only.

Generated credentials live in `.env`; their environment-variable delivery is a development convenience, not a secret manager. A Docker administrator can inspect container environment variables. Protect the repository folder and backups with operating-system permissions. Rotate certificates/secrets after suspected disclosure; the lab does not ship CRL/OCSP automation. Stop containers before replacing an identity, update its consumers, then rerun the positive and negative controls.

No production availability, secure boot, signed OTA, device attestation, tamper-resistant storage, durable audit retention, or real-cloud validation is claimed. [NIST alignment](nist-alignment.md) maps learning evidence and gaps without asserting certification.
