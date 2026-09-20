"""Print and acknowledge local messages; bounded by default for demonstrations."""

import argparse
from concurrent.futures import TimeoutError

from gateway.app.adapters.gcp import TOPICS, Adapter


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topic", choices=TOPICS, default="iot.telemetry")
    parser.add_argument("--seconds", type=float, default=15)
    args = parser.parse_args()
    if args.seconds <= 0 or args.seconds > 3600:
        parser.error("--seconds must be between 0 and 3600")
    adapter = Adapter()
    try:
        if adapter.settings.real:
            raise ValueError("This demonstration is restricted to the local Pub/Sub emulator")

        def receive(message) -> None:
            print(message.data.decode("utf-8", errors="replace"), flush=True)
            message.ack()

        future = adapter.subscriber.subscribe(adapter.subscription(args.topic), callback=receive)
        try:
            future.result(timeout=args.seconds)
        except TimeoutError:
            future.cancel()
            future.result(timeout=10)
    finally:
        adapter.close()


if __name__ == "__main__":
    main()
