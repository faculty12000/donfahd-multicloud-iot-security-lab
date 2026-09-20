#!/bin/sh
set -eu
# Copy only broker materials from read-only mounts to private tmpfs storage.
# The CA signing key and device keys must never be mounted into this broker.
mkdir -p /tmp/mqtt-certs
cp /run/secrets/ca.crt /tmp/mqtt-certs/ca.crt
cp /run/secrets/broker.crt /tmp/mqtt-certs/broker.crt
cp /run/secrets/broker.key /tmp/mqtt-certs/broker.key
cp /run/secrets/security-tester.crt /tmp/mqtt-certs/security-tester.crt
cp /run/secrets/security-tester.key /tmp/mqtt-certs/security-tester.key
chown -R mosquitto:mosquitto /tmp/mqtt-certs
chmod 700 /tmp/mqtt-certs
chmod 600 /tmp/mqtt-certs/*
exec mosquitto -c /mosquitto/config/mosquitto.conf
