"""Idempotent local provisioning: python -m cloud.azure.bootstrap."""

from gateway.app.adapters.azure import Adapter


def main() -> None:
    adapter = Adapter()
    try:
        adapter.bootstrap()
        print("Azurite Blob container, Queue, and Table ready")
    finally:
        adapter.close()


if __name__ == "__main__":
    main()
