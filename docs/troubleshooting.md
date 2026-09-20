# Troubleshooting

Run commands from the repository root. Begin with `python lab.py status` and `docker compose --profile '*' config --quiet`. Do not post full rendered Compose output or `.env` publicly: interpolation can reveal development secrets.

| Symptom | Check / remedy |
| --- | --- |
| Setup says Docker is unavailable | Start Docker Desktop with Linux containers, wait for the engine, then run `docker version`. The client executable alone does not mean the daemon is ready. |
| Port already in use | The default Grafana port is 3001, not 3000. Set `GRAFANA_PORT` in `.env` if needed and recreate Grafana. Inspect the owning process before stopping anything. |
| Containers healthy but localhost port fails | Check Docker host-port routing. Published services use role-specific bridge networks; an exclusively `internal: true` network can prevent host publication on some Docker versions. Keep the `127.0.0.1` binding. |
| Certificate/key permission denied | Rerun the service entrypoint rather than making keys world-readable. Secure broker/gateway/Node-RED copy only their own mounted identities and drop runtime privileges. Check host file sharing on Docker Desktop. |
| TLS hostname mismatch | Use `localhost`/`127.0.0.1` on the host and `mosquitto-secure` in Compose. A physical ESP32 needs a deliberate private-LAN hostname in the broker SAN. Never disable verification. |
| Certificate expired / incomplete pair | Preserve evidence, stop consumers and archive the affected identity before generating a replacement. The generator intentionally refuses incomplete/expired identities rather than silently overwriting keys. |
| Gateway cannot connect after `.env` edit | Recreate it with the appropriate `python lab.py` task; restart alone does not reload the container's environment. |
| Grafana dashboard empty | Run `python lab.py monitoring`, then send new telemetry. Earlier SQLite samples are not automatically backfilled to InfluxDB. Select All devices/sources and a recent time range. |
| Grafana unauthorized InfluxDB query | `monitoring` initializes scoped tokens before recreating services. Rerun that task after a database volume reset. Changing initial admin credentials in `.env` does not modify an already initialized InfluxDB volume. |
| Receipt age is stale/unknown | Send fresh telemetry and inspect the gateway logs. The panel infers activity from gateway receipt time, not a verified broker connection. Unknown means no matching data. |
| Security event count misses broker ACL denials | The dashboard only counts normalized events that reached storage. Inspect `docker compose logs mosquitto-secure` and the security test report for broker denials. |
| Node-RED editor requires login | Use `admin` and generated `NODERED_ADMIN_PASSWORD` in ignored `.env`. Blank/default credentials are intentionally rejected. |
| Node-RED edits disappear on restart | The image provisions the repository flow each start. Export edits, update the versioned flow and rebuild. Never export device keys or real credentials. |
| Cloud backend errors | Start the chosen emulator with its `lab.py` task, check its health, then use `cloud-test`. SQLite retains the accepted local record; cloud mirror retries are not durable. |
| Azurite request rejected | Keep the generated account/key consistent between gateway and Azurite; preserve `--disableProductStyleUrl` and supported Storage API versions. |
| Pub/Sub messages disappear after restart | Emulator state is ephemeral. Recreate topics/subscriptions using the bootstrap; republish new messages. Acknowledged messages will not appear again. |
| Local security test refuses a hostname | Test scope is enforced. Use localhost or an explicitly authorized private lab target with the documented private-lab flag. Do not bypass checks for public targets. |
| PlatformIO compiler `CreateProcess` failure on Windows | Use a short `PLATFORMIO_CORE_DIR`, for example a `work/pio` directory inside this repository. Long extracted toolchain paths can break the compiler launcher. Delete no unrelated caches. |
| ESP32 waits for time | Confirm its NTP server is reachable, or configure a private server. TLS remains paused until the clock is plausible. |

Useful targeted logs:

```sh
docker compose logs --tail 100 gateway-secure
docker compose logs --tail 100 gateway-vulnerable
docker compose logs --tail 100 mosquitto-secure
docker compose logs --tail 100 influxdb grafana
docker compose logs --tail 100 nodered
```

`python lab.py stop` removes containers/networks and preserves named data volumes. `python lab.py reset --yes` deletes this lab's named data volumes; preserve any evidence first. It keeps `.env` and generated certificates. After reset, rerun the monitoring task to reinitialize bucket-scoped tokens. Avoid `docker system prune` as a troubleshooting shortcut because it affects unrelated projects.
