"""Issue scoped writer/reader tokens; keep bootstrap admin token out of gateway/Grafana."""
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab import env_values, update_env  # noqa: E402


def main() -> None:
    env = env_values()
    base = "http://127.0.0.1:8086/api/v2/"
    headers = {"Authorization": "Token " + env["INFLUX_ADMIN_TOKEN"], "Content-Type": "application/json"}

    def api(path, payload=None):
        request = urllib.request.Request(base + path, headers=headers,
                                         data=json.dumps(payload).encode() if payload is not None else None)
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.load(response)

    org = next(o for o in api("orgs")["orgs"] if o["name"] == env["INFLUX_ORG"])
    bucket = next(b for b in api("buckets")["buckets"] if b["name"] == env["INFLUX_BUCKET"])
    existing = api("authorizations")["authorizations"]
    for name, action, key in [("iot-gateway-writer", "write", "INFLUX_TOKEN"),
                               ("grafana-reader", "read", "INFLUX_GRAFANA_TOKEN")]:
        # InfluxDB 2.9 redacts tokens on GET. Reuse the locally saved token only
        # when its saved authorization still exists; never overwrite it with GET's empty token.
        authorization = next((a for a in existing if a.get("description") == name
                              and a["status"] == "active" and a["id"] == env.get(key + "_AUTH_ID")), None)
        if authorization is not None and env.get(key) not in {None, "", "GENERATE"}:
            continue
        authorization = api("authorizations", {"orgID": org["id"], "description": name,
                            "permissions": [{"action": action, "resource": {"type": "buckets",
                            "id": bucket["id"], "orgID": org["id"]}}]})
        if not authorization.get("token"):
            raise RuntimeError("InfluxDB did not return the newly created token")
        update_env({key: authorization["token"], key + "_AUTH_ID": authorization["id"]})
    print("Scoped InfluxDB gateway writer and Grafana reader tokens saved in .env.")


if __name__ == "__main__":
    main()
