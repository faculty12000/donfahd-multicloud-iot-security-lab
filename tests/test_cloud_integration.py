"""Opt-in live emulator tests. RUN_CLOUD_TESTS=aws,azure,gcp selects profiles."""

import os

import pytest

from cloud.smoke import run_check


@pytest.mark.cloud
@pytest.mark.parametrize("backend", ["aws", "azure", "gcp"])
def test_local_cloud_roundtrip(backend):
    if backend not in os.getenv("RUN_CLOUD_TESTS", "").split(","):
        pytest.skip(f"{backend} profile not selected in RUN_CLOUD_TESTS")
    assert run_check(backend)["result"] == "PASS"
