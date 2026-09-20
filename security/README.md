# Local security exercises

These scripts only exercise the intentionally vulnerable lab. They do not scan ranges,
brute-force credentials, exploit software, flood brokers, or control hardware.
The virtual pump is Python state, with no GPIO integration.

From the repository root, after starting both brokers:

```sh
python -m security.run_tests
python -m security.attack_demo
```

The self-contained demo uses the same `SensorModel` as the simulator and creates fresh
MQTT client IDs, so it does not disconnect an already running simulator. It subscribes
an anonymous client to `#`, sees telemetry, derives the command-topic convention and
publishes one virtual ON command. It repeats with a valid but unprivileged tester
certificate on the hardened broker. It checks actual delivery and MQTT5 PUBACK codes,
then proves an authorized gateway can still operate the virtual actuator.

Evidence is generated as timestamped JSON and Markdown under `test-results/` (ignored
by Git). A nonzero exit status means an assertion failed. Reports contain observations,
not a prewritten expected-pass matrix. Do not confuse PASS for a vulnerable behavior
with a security endorsement: PASS means the expected experiment occurred.

Default target: loopback only. To use an explicitly authorized RFC1918 lab host or
private Docker hostname, add `--host <lab-host> --allow-private-lab`. All DNS answers
are checked, the actual socket address is pinned, and public/link-local/metadata
addresses are rejected even with that flag. TLS hostname verification stays enabled;
generate a matching broker SAN before using an extra hostname. These exercises are
not a general-purpose security scanner.

The network check only touches ports 1883, 8883, 4566, 3001, and 8085 once each.
Optional cloud/monitoring profiles may legitimately be closed.

Limitations: delivery absence is observed within a documented finite test window;
this is an integration regression test, not a mathematical proof of broker behavior.
SUBACK success alone is not sufficient evidence of read access: Mosquitto may accept
a wildcard subscription and filter unauthorized messages on delivery. The tests use
positive controls, unique payload markers, and denied MQTT5 PUBACK=135 plus absence
of unauthorized command delivery. See [TLS capture instructions](tls/README.md).
