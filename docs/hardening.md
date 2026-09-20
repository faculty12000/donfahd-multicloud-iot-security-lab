# Hardened MQTT model

The secure listener on port 8883 requires TLS 1.2 or newer and a certificate issued
by this lab's CA. Clients verify the broker CA and hostname. The broker verifies
the client certificate and maps its Common Name into the ACL username. Supplying
an arbitrary MQTT username therefore cannot impersonate a different device.

| Certificate identity | Allowed read | Allowed write |
|---|---|---|
| device01 | devices/device01/commands | devices/device01/telemetry, devices/device01/status |
| device02 | devices/device02/commands | devices/device02/telemetry, devices/device02/status |
| gateway | devices/+/telemetry, devices/+/status, security/# | devices/+/commands, security/# |
| security-tester | security/tester/#, health/security-tester | security/tester/#, health/security-tester |
| nodered | devices/+/telemetry | security/alerts |

Everything else is denied. The broker and CA certificates are not client identities.
The tester's authenticated broker health check does not use the gateway's command
privileges. Node-RED has its own narrow identity.

Generate certificates with:

```sh
python scripts/generate_certs.py
```

Existing complete pairs are preserved. Incomplete or expired pairs fail visibly.
The CA is valid for ten years and leaf certificates for one year, capped by CA
expiry. The default server SANs include localhost, 127.0.0.1, ::1, and
mosquitto-secure. For an extra private hostname, use `--broker-dns lab-host` in a
fresh certificate output directory; existing certificates are intentionally not
silently replaced. Do not install this CA in the operating system trust store.

Private keys are ignored by Git and created with mode 0600 on POSIX. On Windows,
protect the repository directory with the user's NTFS ACLs. The signing key is
never mounted in a service. Secure broker startup copies only its server materials
and restricted health-check identity from read-only mounts into private tmpfs
storage, then Mosquitto drops to its service account. Keep backup PKI material
private and do not include it in portfolio screenshots or exports.

For certificate rotation in this local lab, stop affected services, archive the
old certificate directory securely, create a new CA and leaves in a new directory,
update the service/client mount paths, and restart. This invalidates old trust and
is disruptive by design. Version 1 does not implement an enrollment authority,
automated renewal, CRLs/OCSP, hardware-backed keys, secure boot, or attestation.

Run `python -m security.run_tests` after any broker, ACL, client-library or PKI
change. Tests check successful own-device operations and gateway delivery, then
cross-device non-delivery and denied publish PUBACKs. Read authorization must be
checked by actual delivery; a successful SUBACK is not proof of permission to
receive every topic matching that subscription.

TLS protects transport, not a compromised device's authorized messages. Schema
validation rejects mismatched device IDs and malformed telemetry, but cannot prove
that a plausible sensor value is truthful. Device keys grant that device's limited
rights until revoked/rotated. This repository demonstrates controls and their
limits; it is not a production security certification.
