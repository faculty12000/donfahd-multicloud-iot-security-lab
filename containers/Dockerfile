# Keep the upstream entrypoints and apply fixes from each base distribution.
FROM eclipse-mosquitto:2.1.4-alpine@sha256:fa12172a051310efe5bcb7a6a11b77bd5faacb82cbacd7742aa758bf024fd8e4 AS broker
RUN apk upgrade --no-cache

FROM influxdb:2.10.3@sha256:93e3e123c9253a72b57fa67f9bef24ed2705969fee860bbd72623f8750cc87df AS influxdb
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

FROM grafana/grafana:13.2.8@sha256:21cd774902828eb975f41b9364031b109bddd60f497f7372162eb7727aaccbc4 AS grafana
USER root
RUN apk upgrade --no-cache
USER 472
