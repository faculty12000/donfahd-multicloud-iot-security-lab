import ssl
from pathlib import Path

import paho.mqtt.client as mqtt

from .config import Config


def create_client(config: Config) -> mqtt.Client:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id=f"gateway-{config.mode}", protocol=mqtt.MQTTv5)
    client.reconnect_delay_set(1, 30)
    if config.mode == "secure":
        folder = Path(config.certificates)
        context = ssl.create_default_context(cafile=str(folder / "ca.crt"))
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(str(folder / "gateway.crt"), str(folder / "gateway.key"))
        client.tls_set_context(context)
    return client
