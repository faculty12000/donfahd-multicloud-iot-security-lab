# MQTT experiments

The implementation is in `security/run_tests.py` and `security/attack_demo.py`.
Both use MQTT 5, QoS 1 and fresh client IDs. Do not infer authorization from a
successful local `publish()` call: it only queues bytes. We wait for broker PUBACK
and also verify message delivery using independent clients.
