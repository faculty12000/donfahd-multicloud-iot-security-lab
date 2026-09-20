"""Idempotent local provisioning: python -m cloud.gcp.bootstrap."""

from gateway.app.adapters.gcp import Adapter


def main() -> None:
    adapter = Adapter()
    try:
        adapter.bootstrap()
        print("Pub/Sub telemetry, security-events, alerts topics and demo subscriptions ready")
    finally:
        adapter.close()


if __name__ == "__main__":
    main()
