import json

import pytest

from simulator.simulator import SensorModel


def test_normal_samples_change_and_virtual_commands():
    model = SensorModel("device01", seed=1)
    first, second = model.sample(), model.sample()
    assert first["device_id"] == "device01"
    assert first["temperature_c"] != second["temperature_c"]
    assert 0 <= first["humidity_pct"] <= 100
    assert model.command(b'{"command":"pump","state":"ON"}')
    assert model.sample()["pump_state"] is True
    assert not model.command(b'{"command":"pump","state":"OFF"}')


@pytest.mark.parametrize("raw", [b'{}', b'[]', b'not-json', b'{"command":"shell","state":"ON"}',
                                 b'{"command":"pump","state":"ON","extra":1}'])
def test_invalid_commands_rejected(raw):
    with pytest.raises((ValueError, json.JSONDecodeError)):
        SensorModel("device01").command(raw)


def test_anomalies_are_deterministic():
    stuck = SensorModel("device01", "stuck", seed=4)
    assert len({stuck.sample()["temperature_c"] for _ in range(12)}) == 1
    spike = SensorModel("device01", "spike", seed=4)
    assert max(spike.sample()["temperature_c"] for _ in range(5)) > 55
    drift = SensorModel("device01", "drift", seed=4)
    first = drift.sample()["temperature_c"]
    readings = [drift.sample()["temperature_c"] for _ in range(30)]
    assert readings[-1] > first + 5


def test_device_identity_cannot_escape_topic():
    with pytest.raises(ValueError):
        SensorModel("device01/#")
