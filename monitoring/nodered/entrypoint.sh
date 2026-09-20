#!/bin/sh
set -eu
# Host private keys stay mode 0600. Root copies only this service's identity,
# then permanently drops to the image's node-red account before runtime.
mkdir -p /tmp/nodered-certs
cp /certs/ca.crt /tmp/nodered-certs/ca.crt
cp /certs/nodered.crt /tmp/nodered-certs/nodered.crt
cp /certs/nodered.key /tmp/nodered-certs/nodered.key
chmod 700 /tmp/nodered-certs
chmod 600 /tmp/nodered-certs/*
chown -R node-red:node-red /tmp/nodered-certs
chown node-red:node-red /data
cp /opt/lab/flows.json /data/flows.json
chown node-red:node-red /data/flows.json
exec su-exec node-red:node-red "$@"
