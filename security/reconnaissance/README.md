# Bounded port discovery

`python -m security.run_tests` checks only the configured lab host and the five known
ports 1883, 8883, 4566, 3001, and 8085. An INFO row records open/closed states. No subnet
enumeration or external targets are supported. Optional services being closed does
not fail MQTT security tests.
