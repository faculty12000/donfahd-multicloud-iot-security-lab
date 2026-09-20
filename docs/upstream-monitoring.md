# Monitoring upstream verification

Checked **2026-09-19** using official documentation and release pages before implementation. Docker manifests were resolved successfully for all three pinned tags.

| Component | Pin | Evidence and decision |
| --- | --- | --- |
| Grafana OSS | `grafana/grafana:13.2.2` | [Official release](https://github.com/grafana/grafana/releases/tag/v13.2.2), [Docker installation](https://grafana.com/docs/grafana/latest/setup-grafana/installation/docker/). `grafana/grafana-oss` stops receiving updates from 12.4; use `grafana/grafana`. |
| InfluxDB OSS | `influxdb:2.9.1` | [v2 release notes](https://docs.influxdata.com/influxdb/v2/reference/release-notes/influxdb/) list 2.9.1, released May 11, 2026. [Compose documentation](https://docs.influxdata.com/influxdb/v2/install/use-docker-compose/) describes v2 setup and persistent volumes. Current v2 was deliberately selected for its Flux dashboard support and compact local initialization. |
| Node-RED | `nodered/node-red:5.0.7` | [Official release](https://github.com/node-red/node-red/releases/tag/5.0.7), [Docker documentation](https://nodered.org/docs/getting-started/docker), [editor authentication](https://nodered.org/docs/user-guide/runtime/securing-node-red). The Docker guide has old example output; the version pin comes from the release, not that example. |

InfluxDB 3 is the latest major family. Grafana's [current data-source documentation](https://grafana.com/docs/grafana/latest/datasources/influxdb/configure/) confirms that Flux applies to OSS 2.x and is unavailable on 3.x. Flux is a maintenance-mode query language. This repository does not claim 2.x is the newest major release; retain the explicit pin and review lifecycle/security updates before use beyond this local learning lab.

These are upstream release/manifest checks, not a blanket security guarantee or evidence that every image was executed. Runtime evidence belongs in the verification report.
