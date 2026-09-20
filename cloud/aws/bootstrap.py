"""Idempotent local provisioning: python -m cloud.aws.bootstrap."""

from gateway.app.adapters.aws import Adapter


def main() -> None:
    adapter = Adapter()
    try:
        adapter.bootstrap()
        print("LocalEmu S3 bucket and DynamoDB table ready")
    finally:
        adapter.close()


if __name__ == "__main__":
    main()
