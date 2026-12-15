# Container advisory register · 15 December 2026

Docker Scout 1.28.0 scanned four rebuilt Linux amd64 images for high and critical advisories. Counts use distinct advisory IDs within each image. Multiple component locations can share an ID. Fix targets come from the scanner and may be unavailable on the pinned distribution. See the table below each image for affected components.

| Image | Before | After | Critical | High |
|---|---:|---:|---:|---:|
| Mosquitto 2.1.4-alpine | 20 | 4 | 0 | 4 |
| InfluxDB 2.10.3 | 93 | 50 | 3 | 47 |
| Grafana 13.2.8 | 100 | 5 | 0 | 5 |
| Gateway on Python 3.13.18 slim | 12 | 2 | 0 | 2 |

## Applicability and remaining work

- **InfluxDB** has three critical IDs. Scout associates CVE-2026-78663 with both the running influxd binary and dasel. CVE-2026-39821 and CVE-2026-56857 match the Go runtime in dasel. The utility is present in the image. These matches do not prove that the affected code paths ran. OS updates cannot patch Go code compiled into a binary. Use signed upstream replacements when available, then repeat Flux and provisioning checks. Keep database access local, restrict tokens by bucket, and use only trusted configuration and synthetic input.
- **Mosquitto** retains cJSON, musl and BusyBox findings after Alpine updates. The scanner lists no cJSON fix and the other targets were unavailable from the selected repositories during this build. Keep the anonymous comparison path isolated and use the secure profile for routine work.
- **Grafana** has OpenFGA in the server and two Tempo plugin findings plus musl and BusyBox. The supplied dashboard uses InfluxDB. No Tempo data source is provisioned. Keep sign-up disabled, restrict access and review the next compatible server and plugin releases.
- **Gateway** has a Debian Perl finding and CVE-2025-47273 in the pip vendor manifest. The latter does not appear as a separately installed setuptools distribution. Avoid runtime package installation and review updates to the vendor bundle and base image.

Rebuild from the pinned Dockerfiles with a fresh package cache and rescan before distributing images. The comparison excludes optional emulator, Node-RED and infrastructure images. Only the application and service checks recorded in TEST_RESULTS.md were performed.

## Mosquitto 2.1.4-alpine

| Severity | ID | Package | Evidence | Scanner fix target |
|---|---|---|---|---|
| HIGH | CVE-2026-107891 | `pkg:apk/alpine/musl@1.2.6-r3` | System package | 1.2.6-r6 |
| HIGH | CVE-2026-140044 | `pkg:apk/alpine/busybox@1.37.0-r32` | System package | 1.38.0-r9 |
| HIGH | CVE-2026-67215 | `pkg:apk/alpine/cjson@1.7.19-r1` | System package | not fixed |
| HIGH | CVE-2026-67216 | `pkg:apk/alpine/cjson@1.7.19-r1` | System package | not fixed |

## InfluxDB 2.10.3

| Severity | ID | Package | Evidence | Scanner fix target |
|---|---|---|---|---|
| CRITICAL | CVE-2026-39821 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.13 |
| CRITICAL | CVE-2026-56857 | `pkg:golang/stdlib@1.25.8` | dasel | 1.26.9 |
| CRITICAL | CVE-2026-78663 | `pkg:golang/golang.org/x/net@0.58.0` | influxd | 0.60.0 |
| CRITICAL | CVE-2026-78663 | `pkg:golang/stdlib@1.25.8` | dasel | 1.26.9 |
| HIGH | CVE-2026-107493 | `pkg:deb/debian/openssl@3.0.22-1~deb12u2` | System package | not fixed |
| HIGH | CVE-2026-107496 | `pkg:deb/debian/openssl@3.0.22-1~deb12u2` | System package | not fixed |
| HIGH | CVE-2026-112314 | `pkg:deb/debian/krb5@1.20.1-2%2Bdeb12u5` | System package | not fixed |
| HIGH | CVE-2026-112320 | `pkg:deb/debian/krb5@1.20.1-2%2Bdeb12u5` | System package | not fixed |
| HIGH | CVE-2026-112321 | `pkg:deb/debian/krb5@1.20.1-2%2Bdeb12u5` | System package | not fixed |
| HIGH | CVE-2026-112322 | `pkg:deb/debian/krb5@1.20.1-2%2Bdeb12u5` | System package | not fixed |
| HIGH | CVE-2026-112323 | `pkg:deb/debian/krb5@1.20.1-2%2Bdeb12u5` | System package | not fixed |
| HIGH | CVE-2026-116591 | `pkg:golang/github.com/klauspost/compress@1.18.7` | influxd | 1.20.2 |
| HIGH | CVE-2026-119079 | `pkg:deb/debian/krb5@1.20.1-2%2Bdeb12u5` | System package | not fixed |
| HIGH | CVE-2026-119373 | `pkg:deb/debian/sqlite3@3.40.1-2%2Bdeb12u2` | System package | not fixed |
| HIGH | CVE-2026-119379 | `pkg:deb/debian/sqlite3@3.40.1-2%2Bdeb12u2` | System package | not fixed |
| HIGH | CVE-2026-146837 | `pkg:deb/debian/glibc@2.36-9%2Bdeb12u15` | System package | not fixed |
| HIGH | CVE-2026-146838 | `pkg:deb/debian/glibc@2.36-9%2Bdeb12u15` | System package | not fixed |
| HIGH | CVE-2026-148636 | `pkg:deb/debian/perl@5.36.0-7%2Bdeb12u4` | System package | not fixed |
| HIGH | CVE-2026-32280 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.9 |
| HIGH | CVE-2026-32281 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.9 |
| HIGH | CVE-2026-32283 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.9 |
| HIGH | CVE-2026-33811 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.10 |
| HIGH | CVE-2026-33814 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.10 |
| HIGH | CVE-2026-33818 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.13 |
| HIGH | CVE-2026-39820 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.10 |
| HIGH | CVE-2026-39822 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.12 |
| HIGH | CVE-2026-39836 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.10 |
| HIGH | CVE-2026-42499 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.10 |
| HIGH | CVE-2026-42504 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.11 |
| HIGH | CVE-2026-46377 | `pkg:golang/github.com/tomwright/dasel/v3@3.4.1` | dasel | not fixed |
| HIGH | CVE-2026-46378 | `pkg:golang/github.com/tomwright/dasel/v3@3.4.1` | dasel | 3.10.1 |
| HIGH | CVE-2026-56851 | `pkg:golang/golang.org/x/text@0.28.0` | dasel | 0.41.0 |
| HIGH | CVE-2026-56851 | `pkg:golang/golang.org/x/text@0.3.8` | influx | 0.41.0 |
| HIGH | CVE-2026-56852 | `pkg:golang/golang.org/x/text@0.28.0` | dasel | 0.39.0 |
| HIGH | CVE-2026-56852 | `pkg:golang/golang.org/x/text@0.3.8` | influx | 0.39.0 |
| HIGH | CVE-2026-56853 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.13 |
| HIGH | CVE-2026-56855 | `pkg:golang/golang.org/x/crypto@0.55.0` | influxd | 0.56.0 |
| HIGH | CVE-2026-56859 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.13 |
| HIGH | CVE-2026-56862 | `pkg:golang/stdlib@1.25.8` | dasel | 1.25.13 |
| HIGH | CVE-2026-56866 | `pkg:golang/stdlib@1.25.8` | dasel | 1.26.9 |
| HIGH | CVE-2026-76844 | `pkg:deb/debian/zlib@1%3A1.2.13.dfsg-1%2Bdeb12u1` | System package | not fixed |
| HIGH | CVE-2026-78659 | `pkg:golang/golang.org/x/net@0.58.0` | influxd | 0.60.0 |
| HIGH | CVE-2026-78659 | `pkg:golang/stdlib@1.25.8` | dasel | 1.26.9 |
| HIGH | CVE-2026-78660 | `pkg:golang/golang.org/x/net@0.58.0` | influxd | 0.60.0 |
| HIGH | CVE-2026-78660 | `pkg:golang/stdlib@1.25.8` | dasel | 1.26.9 |
| HIGH | CVE-2026-78661 | `pkg:golang/golang.org/x/net@0.58.0` | influxd | 0.62.0 |
| HIGH | CVE-2026-78662 | `pkg:golang/golang.org/x/crypto@0.55.0` | influxd | 0.56.0 |
| HIGH | CVE-2026-78667 | `pkg:golang/stdlib@1.25.8` | dasel | 1.26.9 |
| HIGH | CVE-2026-78669 | `pkg:golang/golang.org/x/net@0.58.0` | influxd | 0.60.0 |
| HIGH | CVE-2026-78669 | `pkg:golang/stdlib@1.25.8` | dasel | 1.26.9 |
| HIGH | CVE-2026-84243 | `pkg:deb/debian/glibc@2.36-9%2Bdeb12u15` | System package | not fixed |
| HIGH | CVE-2026-84786 | `pkg:deb/debian/openssl@3.0.22-1~deb12u2` | System package | not fixed |
| HIGH | CVE-2026-94439 | `pkg:golang/stdlib@1.25.8` | dasel | 1.26.9 |
| HIGH | CVE-2026-94440 | `pkg:golang/stdlib@1.25.8` | dasel | 1.26.9 |
| HIGH | CVE-2026-97031 | `pkg:golang/stdlib@1.25.8` | dasel | 1.26.9 |
| HIGH | CVE-2026-97032 | `pkg:golang/golang.org/x/net@0.58.0` | influxd | 0.60.0 |
| HIGH | CVE-2026-97032 | `pkg:golang/stdlib@1.25.8` | dasel | 1.26.9 |

## Grafana 13.2.8

| Severity | ID | Package | Evidence | Scanner fix target |
|---|---|---|---|---|
| HIGH | CVE-2026-107891 | `pkg:apk/alpine/musl@1.2.6-r3` | System package | 1.2.6-r6 |
| HIGH | CVE-2026-137181 | `pkg:golang/github.com/openfga/openfga@1.18.3` | grafana | 1.23.0 |
| HIGH | CVE-2026-140044 | `pkg:apk/alpine/busybox@1.37.0-r32` | System package | 1.38.0-r9 |
| HIGH | CVE-2026-21728 | `pkg:golang/github.com/grafana/tempo@1.5.1-0.20260910130453-bcfe9f230c1d` | gpx_grafana-tempo-datasource_linux_amd64 | 2.8.4 |
| HIGH | CVE-2026-28377 | `pkg:golang/github.com/grafana/tempo@1.5.1-0.20260910130453-bcfe9f230c1d` | gpx_grafana-tempo-datasource_linux_amd64 | 2.10.3 |

## Gateway on Python 3.13.18 slim

| Severity | ID | Package | Evidence | Scanner fix target |
|---|---|---|---|---|
| HIGH | CVE-2025-47273 | `pkg:pypi/setuptools@70.3.0` | pip vendor manifest | 78.1.1 |
| HIGH | CVE-2026-148636 | `pkg:deb/debian/perl@5.40.1-6%2Bdeb13u1` | System package | not fixed |
