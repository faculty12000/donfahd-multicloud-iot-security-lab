"""Safety tests run without contacting any cloud or emulator."""

import pytest

from cloud.settings import AWSSettings, AzureSettings, GCPSettings, encoded_record, local_endpoint


@pytest.fixture(autouse=True)
def isolated_cloud_env(monkeypatch):
    import os

    for name in tuple(os.environ):
        if name.startswith(("AWS_", "AZURE_", "GCP_", "PUBSUB_", "CLOUD_", "ALLOW_REAL_CLOUD")):
            monkeypatch.delenv(name, raising=False)


def test_aws_defaults_stay_local():
    settings = AWSSettings.from_env()
    assert settings.endpoint == "http://localemu:4566"
    assert settings.real is False


@pytest.mark.parametrize("url", ["https://s3.amazonaws.com", "", "http://localemu.evil:4566",
                                "http://user:secret@localemu:4566", "file:///tmp/data",
                                "http://127.0.0.1:4566/?redirect=https://example.org"])
def test_local_aws_rejects_external_and_ambiguous_endpoints(monkeypatch, url):
    monkeypatch.setenv("AWS_ENDPOINT_URL", url)
    with pytest.raises(ValueError):
        AWSSettings.from_env()


@pytest.mark.parametrize("factory", [AWSSettings.from_env, AzureSettings.from_env, GCPSettings.from_env])
def test_real_cloud_requires_second_opt_in(monkeypatch, factory):
    monkeypatch.setenv("CLOUD_MODE", "real")
    with pytest.raises(ValueError, match="ALLOW_REAL_CLOUD"):
        factory()


def test_opt_in_alone_does_not_enable_real_cloud(monkeypatch):
    monkeypatch.setenv("ALLOW_REAL_CLOUD", "true")
    assert not AWSSettings.from_env().real


def test_invalid_mode_fails_closed(monkeypatch):
    monkeypatch.setenv("CLOUD_MODE", "reel")
    with pytest.raises(ValueError):
        AWSSettings.from_env()


def test_azure_requires_generated_key():
    with pytest.raises(ValueError, match="AZURE_STORAGE_KEY"):
        AzureSettings.from_env()


def test_azure_local_endpoints_and_secret_redaction(monkeypatch):
    monkeypatch.setenv("AZURE_STORAGE_KEY", "unit-test-only")
    settings = AzureSettings.from_env()
    assert settings.blob_url == "http://azurite:10000/donfahdlab"
    assert settings.queue_url == "http://azurite:10001/donfahdlab"
    assert settings.table_url == "http://azurite:10002/donfahdlab"
    assert "unit-test-only" not in repr(settings)


@pytest.mark.parametrize("service", ["BLOB", "QUEUE", "TABLE"])
def test_azure_rejects_any_external_storage_endpoint(monkeypatch, service):
    monkeypatch.setenv(f"AZURE_{service}_ENDPOINT", "https://account.blob.core.windows.net")
    with pytest.raises(ValueError):
        AzureSettings.from_env()


@pytest.mark.parametrize("endpoint", ["pubsub.googleapis.com:443", "http://pubsub:8085",
                                     "pubsub", "pubsub:8085/path", "pubsub.evil:8085"])
def test_pubsub_local_guard(monkeypatch, endpoint):
    monkeypatch.setenv("PUBSUB_EMULATOR_HOST", endpoint)
    with pytest.raises(ValueError):
        GCPSettings.from_env()


def test_pubsub_default():
    assert GCPSettings.from_env().endpoint == "pubsub:8085"


def test_loopback_supported():
    assert local_endpoint("http://127.0.0.1:4566/", "localemu") == "http://127.0.0.1:4566"


def test_record_id_is_stable_for_semantically_identical_payloads():
    assert encoded_record({"a": 1, "b": 2}) == encoded_record({"b": 2, "a": 1})
    with pytest.raises(ValueError):
        encoded_record({"temperature_c": float("nan")})
