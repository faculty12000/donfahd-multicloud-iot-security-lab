# Architecture and data flow

Version 1 is a local security laboratory. The plant-style fields are a readable demonstration workload; the reusable pieces are device identities, MQTT authorization, validation, cloud adapter boundaries and evidence collection. No physical sensors or cloud account are required.

```mermaid
flowchart LR
    SIM[Python simulator / optional ESP32]
    V[LAB ONLY Mosquitto :1883]
    S[Hardened Mosquitto :8883]
    GV[Gateway vulnerable instance]
    GS[Gateway secure instance]
    L[(Separate SQLite audit volumes)]
    I[(Optional InfluxDB)]
    G[Provisioned Grafana :3001]
    N[Optional Node-RED :1880]
    AWS[LocalEmu S3 + DynamoDB]
    AZ[Azurite Blob + Table + Queue]
    GC[Pub/Sub emulator]
    SIM -->|anonymous plaintext| V --> GV
    SIM -->|X.509 mTLS| S --> GS
    GV --> L
    GS --> L
    GV --> I
    GS --> I
    I --> G
    S -->|read telemetry| N
    N -->|security/alerts| S
    GV & GS -->|one selected cloud adapter| AWS & AZ & GC
```

Both gateway instances run the same implementation. Separating transport instances keeps each record's `source` controlled by the trusted gateway configuration rather than accepting a payload-provided trust label. `CLOUD_BACKEND` selects at most one cloud adapter for an instance. InfluxDB is an independent optional mirror. SQLite is always written first, so a cloud outage does not remove the local evidence already stored.

## Processing contract

1. A simulator/device publishes `devices/<device_id>/telemetry`. The secure broker derives the authorization principal from the client certificate common name and evaluates ACLs.
2. The MQTT callback places messages in a bounded queue. The worker rejects oversized or malformed JSON, wrong types/ranges, additional properties, invalid timestamps and a device ID that does not match the topic.
3. The gateway adds its own UTC `ingested_at` and configured `source`. It persists the record to SQLite and attempts enabled mirrors.
4. Instrumented threshold and validation failures emit normalized events. Backend failures retain local evidence and a backend-error event, but Version 1 does not replay failed mirror writes automatically.
5. Grafana queries a provisioned InfluxDB bucket through a read-only token. The Node-RED flow independently illustrates supplementary threshold alerts using its own MQTT identity.

The schema's accepted numeric range is wider than the demonstration anomaly thresholds: a physically unusual but well-formed sample can be stored and flagged. An anomaly is evidence to investigate, not proof of compromise. MQTT status messages are device claims, not hardware attestation. Grafana's connectivity panel uses gateway receipt age and labels the inference explicitly.

## Storage and delivery limitations

SQLite stores full JSON payloads with metadata columns in separate secure/vulnerable volumes. InfluxDB stores field/tag measurements described in [its schema documentation](../monitoring/influxdb/README.md). Cloud mirrors use native SDKs behind a shared adapter interface; see [multi-cloud behavior](multicloud.md).

The in-memory MQTT queue is bounded and can drop messages under sustained overload. SQLite and cloud writes are not a distributed transaction. InfluxDB can overwrite a point with matching tags and timestamp. QoS does not make all downstream writes exactly-once. There is no durable cloud outbox, device sequence-number verification or replay prevention in Version 1. These are explicit limits on interpreting message counts and evidence completeness.

## Service selection

| Task | Services / purpose |
| --- | --- |
| `python lab.py core` | Both brokers and both gateway instances |
| `python lab.py vulnerable` | Deliberately vulnerable transport and its gateway |
| `python lab.py secure` | Hardened transport and its gateway |
| `python lab.py monitoring` | InfluxDB initialization, scoped tokens, Grafana, and gateway mirror configuration |
| `python lab.py nodered` | Optional authenticated flow editor/runtime plus secure transport |
| `python lab.py aws`, `azure`, `gcp` | Selected emulator plus recreation of gateways with that adapter |
| `python lab.py local` | Return gateways to SQLite plus any enabled InfluxDB mirror |

Docker Compose profiles also exist, but the task runner performs required token/configuration steps for monitoring and backend selection. The Python simulator is an explicit host command so demonstrations can choose identity, mode and anomaly profile.

## Network boundaries

```mermaid
flowchart TB
    subgraph HOST[Trusted local host / loopback-published ports]
        USER[Operator / local test runner]
    end
    subgraph VNET[iot_device_net · untrusted demo]
        V[Vulnerable broker]
    end
    subgraph SNET[iot_secure_net · certificate-authenticated ingress]
        S[Secure broker]
        NR[Node-RED dedicated identity]
    end
    subgraph BACK[iot_backend_net · bridge across ingress and processing]
        GW[Gateways]
    end
    subgraph MON[monitoring_net · evidence and UI]
        I[InfluxDB]
        G[Grafana]
    end
    subgraph CLOUD[cloud_lab_net · local emulators]
        C[LocalEmu / Azurite / PubSub]
    end
    USER -->|loopback only| V & S & NR & G & I & C
    V --> GW
    S --> GW
    S <--> NR
    GW --> I & C
    G --> I
```

Named Docker networks express service roles; this is not a firewall policy engine. `iot_device_net`, `iot_secure_net`, `monitoring_net` and `cloud_lab_net` are ordinary bridge networks to support Docker Desktop host-port routing. Only `iot_backend_net` is marked internal. Both brokers and both gateways join that backend network, so the brokers are not fully firewalled from each other. Gateways also join monitoring and cloud networks. Parser validation, fixed source labeling, broker mTLS/ACLs and UI authentication enforce boundaries across those shared paths. These bridges do not provide an egress firewall or contain a compromised Docker host/administrator. Inspect actual Compose membership before modifying the design.
