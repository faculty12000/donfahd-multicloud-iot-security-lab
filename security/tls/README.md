# TLS and packet comparison

Automated tests verify a valid local-CA client connection, hostname/chain verification,
rejection without a client certificate, rejection of a client certificate signed by
a different temporary CA, and client-side rejection when the local CA is not trusted.
The negotiated TLS version and cipher appear in actual test evidence.

For an optional manual comparison, install Wireshark with loopback capture support
(Npcap loopback on Windows). Capture your loopback adapter while running the simulator:

1. Use display filter `tcp.port == 1883`; run `python simulator/simulator.py --count 3`.
2. Decode MQTT if needed and inspect PUBLISH topic and JSON payload in packet bytes.
3. Use `tcp.port == 8883`; run `python simulator/simulator.py --mode secure --count 3`.
4. See TLS records. The topic/JSON are not visible without session secrets or decryption.

Packet headers, endpoints, sizes, and timing remain visible with TLS. No automated
capture result is claimed. Do not enable session-key logging for normal lab use and
do not publish captures containing credentials or unrelated traffic.
