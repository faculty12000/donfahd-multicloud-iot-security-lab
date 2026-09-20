import io
import json

from scripts import configure_influx


def test_setup_preserves_once_returned_tokens(monkeypatch):
    env = {"INFLUX_ADMIN_TOKEN": "admin-test", "INFLUX_ORG": "lab", "INFLUX_BUCKET": "iot",
           "INFLUX_TOKEN": "writer-test", "INFLUX_GRAFANA_TOKEN": "reader-test",
           "INFLUX_TOKEN_AUTH_ID": "writer-id", "INFLUX_GRAFANA_TOKEN_AUTH_ID": "reader-id"}
    responses = {
        "orgs": {"orgs": [{"name": "lab", "id": "org-id"}]},
        "buckets": {"buckets": [{"name": "iot", "id": "bucket-id"}]},
        "authorizations": {"authorizations": [
            {"description": "iot-gateway-writer", "status": "active", "id": "writer-id", "token": ""},
            {"description": "grafana-reader", "status": "active", "id": "reader-id", "token": ""},
        ]},
    }

    def urlopen(request, timeout):
        assert request.data is None, "Valid saved authorizations must not be recreated"
        return io.BytesIO(json.dumps(responses[request.full_url.rsplit("/", 1)[-1]]).encode())

    monkeypatch.setattr(configure_influx, "env_values", lambda: env)
    monkeypatch.setattr(configure_influx.urllib.request, "urlopen", urlopen)
    updates = []
    monkeypatch.setattr(configure_influx, "update_env", updates.append)
    configure_influx.main()
    assert updates == []
