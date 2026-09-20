"""Explicit environment configuration. Cloud adapters are imported only on selection."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    mode: str = "vulnerable"
    host: str = "127.0.0.1"
    port: int = 1883
    backend: str = "local"
    database: str = "data/lab.db"
    certificates: str = "mqtt/certificates"
    influx_enabled: bool = False
    health_file: str = "/tmp/gateway-health"

    @classmethod
    def from_env(cls) -> "Config":
        mode = os.getenv("MQTT_MODE", "vulnerable")
        backend = os.getenv("CLOUD_BACKEND", "local")
        if mode not in {"secure", "vulnerable"}:
            raise ValueError("MQTT_MODE must be secure or vulnerable")
        if backend not in {"local", "aws", "azure", "gcp"}:
            raise ValueError("CLOUD_BACKEND must be local, aws, azure or gcp")
        if os.getenv("CLOUD_MODE", "local") != "local" and os.getenv("ALLOW_REAL_CLOUD") != "true":
            raise ValueError("Real cloud requires explicit ALLOW_REAL_CLOUD=true")
        return cls(mode=mode, host=os.getenv("MQTT_HOST", "127.0.0.1"),
                   port=int(os.getenv("MQTT_PORT", "8883" if mode == "secure" else "1883")),
                   backend=backend, database=os.getenv("SQLITE_PATH", "data/lab.db"),
                   certificates=os.getenv("CERT_DIR", "mqtt/certificates"),
                   influx_enabled=os.getenv("INFLUX_ENABLED", "false").lower() == "true",
                   health_file=os.getenv("HEALTH_FILE", "/tmp/gateway-health"))
