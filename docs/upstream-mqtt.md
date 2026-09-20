# MQTT upstream verification

Verified on 2026-09-19 using BrowserOS neo before implementation.

| Source | Finding and choice |
|---|---|
| [Mosquitto downloads](https://mosquitto.org/download/) | Current release listed as 2.1.2. |
| [Official Docker image](https://hub.docker.com/_/eclipse-mosquitto) | Current 2.1 image tag is **2.1.2-alpine**, not bare 2.1.2. Use `eclipse-mosquitto:2.1.2-alpine`. |
| [Configuration manual](https://mosquitto.org/man/mosquitto-conf-5.html) | `require_certificate` plus `use_identity_as_username` maps verified certificate CN to ACL identity. `tls_version tlsv1.2` sets the minimum. |

`docker manifest inspect eclipse-mosquitto:2.1.2-alpine` succeeded for the chosen image,
including Linux amd64 and arm64. Bare `2.1.2` did not resolve. The 2.0.22 image remains
listed upstream, but this repository selects the newer current release.

The manual now suggests the ACL plugin for complex listener control. This small lab
uses the still-supported `acl_file` and one listener per isolated broker, avoiding
deprecated per-listener authentication settings or plugin dependencies. Credentials
are certificate-only; no password file or dynamically supplied MQTT username grants
additional privilege. The CA private key never enters any container.

Broker private key is copied from its read-only secret mount to private tmpfs storage
and owned by the Mosquitto service user before privilege drop. The secure health check
has only the tester identity, which cannot access device topics. Certificates are
local development artifacts, not a production PKI or certificate revocation system.
