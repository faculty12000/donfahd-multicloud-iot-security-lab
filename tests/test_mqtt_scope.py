import socket

import pytest

from security.common import resolve_target


@pytest.mark.parametrize("address,private,allowed", [
    ("127.0.0.1", False, True), ("::1", False, True),
    ("192.168.2.3", False, False), ("192.168.2.3", True, True),
    ("172.18.0.2", True, True), ("10.2.1.1", True, True),
    ("169.254.169.254", True, False), ("8.8.8.8", True, False),
    ("100.64.1.1", True, False), ("fc00::1", True, False),
])
def test_scope_is_fail_closed(monkeypatch, address, private, allowed):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *args, **kwargs: [(None, None, None, None, (address, 0))])
    if allowed:
        assert resolve_target("lab.example", private) == address
    else:
        with pytest.raises(ValueError):
            resolve_target("lab.example", private)


def test_mixed_private_public_dns_rejected(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *args, **kwargs: [
        (None, None, None, None, ("127.0.0.1", 0)), (None, None, None, None, ("8.8.8.8", 0))])
    with pytest.raises(ValueError):
        resolve_target("mixed.example", True)
