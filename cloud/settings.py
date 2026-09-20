"""One safety boundary shared by adapters and command-line cloud examples."""

import hashlib
import json
import os
from dataclasses import dataclass, field
from urllib.parse import urlparse


def real_cloud_enabled() -> bool:
    mode = os.getenv("CLOUD_MODE", "local").lower()
    if mode not in {"local", "real"}:
        raise ValueError("CLOUD_MODE must be local or real")
    if mode == "real" and os.getenv("ALLOW_REAL_CLOUD", "false").lower() != "true":
        raise ValueError("Real cloud requires CLOUD_MODE=real and ALLOW_REAL_CLOUD=true")
    return mode == "real"


def local_endpoint(value: str, service_name: str) -> str:
    """Permit only explicit loopback/container endpoints; reject credential URLs."""
    parsed = urlparse(value)
    if (
        parsed.scheme not in {"http", "https"}
        or parsed.hostname not in {"localhost", "127.0.0.1", "::1", service_name}
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(f"Local {service_name} endpoint must use loopback or {service_name}")
    return value.rstrip("/")


def encoded_record(record: dict) -> tuple[str, str]:
    payload = json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return payload, hashlib.sha256(payload.encode()).hexdigest()


@dataclass(frozen=True)
class AWSSettings:
    endpoint: str | None
    region: str
    bucket: str
    table: str
    real: bool

    @classmethod
    def from_env(cls) -> "AWSSettings":
        real = real_cloud_enabled()
        endpoint = os.getenv("AWS_ENDPOINT_URL", "" if real else "http://localemu:4566")
        if not real:
            endpoint = local_endpoint(endpoint, "localemu")
        elif endpoint and urlparse(endpoint).scheme != "https":
            raise ValueError("Real AWS custom endpoints must use HTTPS")
        return cls(endpoint or None, os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
                   os.getenv("AWS_S3_BUCKET", "donfahd-iot-telemetry"),
                   os.getenv("AWS_DYNAMODB_TABLE", "donfahd-iot-records"), real)


@dataclass(frozen=True)
class AzureSettings:
    blob_url: str
    queue_url: str
    table_url: str
    account: str
    key: str = field(repr=False)
    container: str
    queue: str
    table: str
    real: bool

    @classmethod
    def from_env(cls) -> "AzureSettings":
        real = real_cloud_enabled()
        account = os.getenv("AZURE_STORAGE_ACCOUNT", "donfahdlab")
        urls = []
        for service, port in (("BLOB", 10000), ("QUEUE", 10001), ("TABLE", 10002)):
            url = os.getenv(f"AZURE_{service}_ENDPOINT", "" if real else f"http://azurite:{port}/{account}")
            if real:
                if urlparse(url).scheme != "https":
                    raise ValueError("Real Azure requires explicit HTTPS storage endpoints")
            else:
                url = local_endpoint(url, "azurite")
            urls.append(url)
        key = os.getenv("AZURE_STORAGE_KEY", "")
        if not key:
            raise ValueError("AZURE_STORAGE_KEY is required; run lab setup to generate a local key")
        return cls(*urls, account, key, os.getenv("AZURE_BLOB_CONTAINER", "telemetry"),
                   os.getenv("AZURE_QUEUE_NAME", "security-events"),
                   os.getenv("AZURE_TABLE_NAME", "IotRecords"), real)


@dataclass(frozen=True)
class GCPSettings:
    endpoint: str | None
    project: str
    real: bool

    @classmethod
    def from_env(cls) -> "GCPSettings":
        real = real_cloud_enabled()
        endpoint = os.getenv("PUBSUB_EMULATOR_HOST", "" if real else "pubsub:8085")
        if real and endpoint:
            raise ValueError("Unset PUBSUB_EMULATOR_HOST before explicitly selecting real cloud")
        if not real:
            parsed = urlparse(local_endpoint(f"http://{endpoint}", "pubsub"))
            if not parsed.port or parsed.path:
                raise ValueError("PUBSUB_EMULATOR_HOST must be host:port, without a URL scheme")
        project = os.getenv("GCP_PROJECT_ID", "donfahd-iot-lab")
        return cls(endpoint or None, project, real)
