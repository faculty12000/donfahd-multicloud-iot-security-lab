"""Read-only validation of Grafana provisioning and every dashboard Flux query."""
import base64
import csv
import io
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab import ROOT, env_values  # noqa: E402


def main() -> None:
    if not __debug__:
        raise RuntimeError("Monitoring verification requires assertions enabled")
    env = env_values()
    credential = base64.b64encode(
        f"{env['GRAFANA_ADMIN_USER']}:{env['GRAFANA_ADMIN_PASSWORD']}".encode()).decode()
    grafana = f"http://127.0.0.1:{env.get('GRAFANA_PORT', '3001')}"

    def get(path):
        request = urllib.request.Request(grafana + path, headers={"Authorization": "Basic " + credential})
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)

    assert get("/api/health")["database"] == "ok"
    assert get("/api/datasources/uid/lab-influxdb/health")["status"] == "OK"
    dashboard = get("/api/dashboards/uid/donfahd-iot-security")["dashboard"]
    results = []
    for panel in dashboard["panels"]:
        for target in panel.get("targets", []):
            query = target.get("query")
            if not query:
                continue
            for old, new in {"v.defaultBucket": json.dumps(env["INFLUX_BUCKET"]),
                             "v.timeRangeStart": "-30m", "v.timeRangeStop": "now()",
                             "v.windowPeriod": "5s", "${device:regex}": ".*",
                             "${source:regex}": ".*"}.items():
                query = query.replace(old, new)
            request = urllib.request.Request(
                "http://127.0.0.1:8086/api/v2/query?" + urllib.parse.urlencode({"org": env["INFLUX_ORG"]}),
                data=query.encode(), headers={"Authorization": "Token " + env["INFLUX_GRAFANA_TOKEN"],
                                               "Content-Type": "application/vnd.flux", "Accept": "application/csv"})
            with urllib.request.urlopen(request, timeout=30) as response:
                content = response.read().decode()
            rows = [row for row in csv.reader(io.StringIO(content))
                    if row and not row[0].startswith("#") and len(row) > 2 and row[1] != "result"]
            assert rows, f"No data for {panel['title']}; publish telemetry/anomalies first"
            results.append({"panel": panel["title"], "rows": len(rows), "result": "PASS"})
    assert results, "No query panels were provisioned"
    evidence = {"grafana_health": "PASS", "datasource_health": "PASS", "queries": results}
    output = ROOT / "security/test-results/monitoring.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
