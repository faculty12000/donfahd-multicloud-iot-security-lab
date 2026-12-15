"""Policy checks for the generated identities on this checkout's loopback broker."""
import ssl

import pytest

from security.common import Probe

pytestmark = pytest.mark.integration


def test_secure_identity_and_status_acl():
    topic = "devices/device01/status"
    with Probe(port=8883, secure=True, identity="device01") as device:
        assert device.publish(topic, {"status": "online"}) < 128
        with Probe(port=8883, secure=True, identity="security-tester") as restricted:
            assert restricted.publish(topic, {"status": "online"}) == 135
        assert device.publish(topic, {"status": "offline"}) < 128


def test_client_certificate_required():
    with Probe(port=8883, secure=True, identity="device01"):
        client = Probe(port=8883, secure=True)
        try:
            with pytest.raises((ssl.SSLError, ConnectionError)):
                client.connect()
        finally:
            client.close()
