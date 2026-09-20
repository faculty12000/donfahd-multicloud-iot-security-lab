# Identity and authorization

The broker obtains identity from the verified client certificate Common Name, not
an MQTT username supplied by the client. Explicit ACL entries isolate device01 and
device02. Gateway reads telemetry/status, publishes commands, and handles security
events. Node-RED only reads telemetry and writes `security/alerts`. The tester only
has `security/tester/#` and `health/security-tester`; it has no device privileges.

`run_tests.py` uses both devices and gateway as positive controls before asserting
that device01 cannot read device02 topics or publish commands to device02. It tests
the authenticated but unprivileged tester's wildcard subscription and publishing.
Changing the MQTT username cannot grant a different certificate identity.
