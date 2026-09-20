# Controlled MQTT security demonstration

All targets must be your isolated local lab. Host ports bind to loopback. The
intentionally vulnerable broker uses anonymous plaintext MQTT on port 1883 and
must never be published to the Internet. No real actuator is involved.

Start the broker profiles and generate the local certificates using the repository
setup command, then run the simulator in one terminal:

```sh
python simulator/simulator.py --device device01 --mode vulnerable
```

In another terminal, run the self-contained comparison:

```sh
python -m security.attack_demo
python -m security.run_tests
```

The demo starts temporary virtual device, observer and attacker clients. It leaves
any running simulator connected. On the vulnerable broker, an anonymous `#`
subscription discloses telemetry, including device identity and the topic convention.
The attacker derives `devices/device01/commands` and publishes:

```json
{"command":"pump","state":"ON"}
```

The virtual model reports `PUMP STATE CHANGED TO ON`. A separately running simulator
subscribed to the same command topic also shows the state change in its structured
log. That simulator has no hardware driver or physical output.

On the hardened broker, the attacker holds a real lab-issued `security-tester`
certificate. TLS authentication succeeds, but its ACL grants no device access. The
wildcard subscription delivers no telemetry, the unauthorized command receives
MQTT5 `Not authorized` (135), and the device receives no command. The demo sends an
authorized gateway command afterwards as a positive control, proving the virtual
device is working. This avoids confusing a dead listener or device with a successful
security control.

Run the normal secured workload with:

```sh
python simulator/simulator.py --device device01 --mode secure
```

Use `--attack spike`, `--attack stuck` or `--attack drift` to simulate sensor anomalies.
These options only alter generated readings. A spike appears every fifth sample;
stuck fixes temperature; drift gradually raises it. The initial threshold detector
does not identify every stuck sensor—advanced anomaly detection is future work.

Each security execution creates timestamped JSON and Markdown evidence in
`security/test-results/`. Inspect the actual result rows and exit status. Packet
visibility remains a manual Wireshark exercise documented in
[`security/tls/README.md`](../security/tls/README.md).

Private remote experiments require an explicit `--allow-private-lab` flag and a
matching server certificate SAN. Public IPs and link-local metadata addresses are
always rejected. The scripts test only the named host and known ports, not ranges.
