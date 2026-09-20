# NISTIR 8259A learning alignment

This is an educational mapping to the six device cybersecurity capabilities in [NISTIR 8259A, IoT Device Cybersecurity Capability Core Baseline](https://csrc.nist.gov/pubs/ir/8259/a/final). It is **not certification, compliance attestation, or a complete implementation** of the baseline. The reference describes device capabilities; several lab controls live in the surrounding broker/gateway platform and are identified as such.

| Baseline capability | Evidence in this lab | Gap / qualification |
| --- | --- | --- |
| Device Identification | Unique device certificate CN; device IDs; topic/payload binding; separate simulated devices | No manufacturing identity, inventory lifecycle service or hardware root of trust. A software private key can be copied. |
| Device Configuration | Explicit device host/port/ID and trust configuration; generated secret templates; versioned broker ACLs | Most changes are local file/build operations. No authenticated remote device configuration service or protected recovery workflow. |
| Data Protection | Verified TLS/mTLS; certificate-bound MQTT permissions; InfluxDB read/write token separation | SQLite/InfluxDB host storage is not encrypted by this project. Plaintext lab transport is deliberate. ESP32 flash key extraction is not prevented. |
| Logical Access to Interfaces | Default loopback binding, client authentication, per-topic least privilege, Node-RED admin authentication | Docker networks are shared bridges, not a complete microsegmentation policy. Debug interfaces and firmware flash protection are not hardened. |
| Software Update | Versioned repository, pinned dependencies and reproducible container/firmware builds enable reviewable updates | No signed OTA, rollback protection, update authorization protocol or secure boot. This capability is not implemented on the device. |
| Cybersecurity State Awareness | Normalized events, structured logs, test evidence and provisioned monitoring | Threshold rules are illustrative. Device status can be false; connectivity is inferred. Broker denials are not all normalized automatically. No tamper-resistant evidence sink or fleet attestation. |

Use the mapping to explain engineering decisions and identify the next controls to build. A production assessment would need a concrete device model, intended environment, lifecycle/support commitments, stakeholder requirements and independent validation beyond this repository.
