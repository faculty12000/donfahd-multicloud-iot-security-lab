import lab


def test_resume_selected_dependencies_before_gateways(monkeypatch):
    commands = []
    monkeypatch.setattr(lab, "env_values", lambda: {"CLOUD_BACKEND": "aws", "INFLUX_ENABLED": "true"})
    monkeypatch.setattr(lab, "compose", lambda *args: commands.append(args))
    monkeypatch.setattr(lab, "run", lambda *args: commands.append(args))
    lab.start_stack("core")
    assert commands[0][:2] == ("--profile", "aws")
    assert commands[1][-1] == "influxdb"
    assert commands[2][-1] == "scripts/configure_influx.py"
    assert commands[3][:6] == ("--profile", "core", "--profile", "aws", "--profile", "monitoring")


def test_default_core_does_not_start_optional_services(monkeypatch):
    commands = []
    monkeypatch.setattr(lab, "env_values", lambda: {})
    monkeypatch.setattr(lab, "compose", lambda *args: commands.append(args))
    lab.start_stack("core")
    assert len(commands) == 1
    assert commands[0].count("--profile") == 1
