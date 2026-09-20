"""Publish one safe example to an already bootstrapped local topic."""

import argparse
from datetime import UTC, datetime

from gateway.app.adapters.gcp import TOPICS, Adapter


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topic", choices=TOPICS, default="iot.telemetry")
    args = parser.parse_args()
    adapter = Adapter()
    try:
        if adapter.settings.real:
            raise ValueError("This demonstration is restricted to the local Pub/Sub emulator")
        adapter.publish(args.topic, {"device_id": "device01", "source": "publisher-example",
                                    "timestamp": datetime.now(UTC).isoformat(),
                                    "message": "Local Pub/Sub example"})
        print(f"Published to {args.topic}")
    finally:
        adapter.close()


if __name__ == "__main__":
    main()
