"""Cross-platform task runner: python lab.py setup|core|security-test|..."""
import argparse
import base64
import os
import secrets
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*args: str, **kwargs) -> None:
    subprocess.run(list(args), cwd=ROOT, check=True, **kwargs)


def env_values() -> dict[str, str]:
    path = ROOT / ".env"
    return dict(line.split("=", 1) for line in path.read_text().splitlines()
                if line.strip() and not line.startswith("#") and "=" in line) if path.exists() else {}


def update_env(values: dict[str, str]) -> None:
    path = ROOT / ".env"
    lines = path.read_text().splitlines() if path.exists() else (ROOT / ".env.example").read_text().splitlines()
    found = set()
    for index, line in enumerate(lines):
        key = line.split("=", 1)[0]
        if key in values:
            lines[index] = f"{key}={values[key]}"
            found.add(key)
    lines.extend(f"{key}={value}" for key, value in values.items() if key not in found)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    path.chmod(0o600)


def compose(*args: str) -> None:
    run("docker", "compose", *args)


def start_stack(profile: str, *extra_profiles: str) -> None:
    """Restore selected optional dependencies before starting gateway consumers."""
    env = env_values()
    profiles = [profile, *extra_profiles]
    backend = env.get("CLOUD_BACKEND", "local")
    if backend != "local":
        if backend not in {"aws", "azure", "gcp"}:
            raise ValueError("Unknown CLOUD_BACKEND")
        compose("--profile", backend, "up", "-d", "--wait", "--wait-timeout", "180")
        profiles.append(backend)
    if env.get("INFLUX_ENABLED", "false").lower() == "true":
        compose("--profile", "monitoring", "up", "-d", "--wait", "influxdb")
        run(str(VENV), "scripts/configure_influx.py")
        profiles.append("monitoring")
    flags = [flag for name in dict.fromkeys(profiles) for flag in ("--profile", name)]
    compose(*flags, "up", "-d", "--build", "--wait", "--wait-timeout", "180")


def setup() -> None:
    if not VENV.exists():
        run(sys.executable, "-m", "venv", str(ROOT / ".venv"))
    run(str(VENV), "-m", "pip", "install", "pip>=26.2,<27")
    run(str(VENV), "-m", "pip", "install", "-r", "requirements-dev.txt")
    if not (ROOT / ".env").exists():
        update_env({})
    updates = {key: (base64.b64encode(secrets.token_bytes(48)).decode() if key == "AZURE_STORAGE_KEY"
                     else secrets.token_hex(24)) for key, value in env_values().items() if value == "GENERATE"}
    update_env(updates)
    run(str(VENV), "scripts/generate_certs.py")
    compose("--profile", "*", "config", "--quiet")
    print("Setup complete. Generated secrets are in ignored .env and mqtt/certificates/.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["setup", "core", "vulnerable", "secure", "aws", "azure", "gcp",
                        "local", "monitoring", "nodered", "simulator", "test", "integration-test",
                        "security-test", "attack-demo", "cloud-test", "status", "stop", "reset", "clean"])
    parser.add_argument("--yes", action="store_true", help="Confirm removal of this lab's Docker volumes")
    parser.add_argument("--mode", choices=["vulnerable", "secure"], default="vulnerable")
    args, extra = parser.parse_known_args()
    if args.task == "setup":
        setup()
        return
    if not (ROOT / ".env").exists():
        parser.error("Run python lab.py setup first")
    if args.task in {"core", "vulnerable", "secure"}:
        start_stack(args.task)
    elif args.task in {"aws", "azure", "gcp"}:
        compose("--profile", args.task, "up", "-d", "--wait", "--wait-timeout", "180")
        update_env({"CLOUD_BACKEND": args.task})
        start_stack("core")
    elif args.task == "local":
        update_env({"CLOUD_BACKEND": "local"})
        start_stack("core")
    elif args.task == "monitoring":
        compose("--profile", "monitoring", "up", "-d", "--wait", "influxdb")
        run(str(VENV), "scripts/configure_influx.py")
        update_env({"INFLUX_ENABLED": "true"})
        start_stack("core")
    elif args.task == "nodered":
        start_stack("secure", "nodered")
    elif args.task == "simulator":
        run(str(VENV), "simulator/simulator.py", "--mode", args.mode, *extra)
    elif args.task == "test":
        run(str(VENV), "-m", "ruff", "check", ".")
        run(str(VENV), "-m", "pytest", "-m", "not integration and not cloud", "-q", *extra)
    elif args.task == "integration-test":
        run(str(VENV), "-m", "pytest", "-m", "integration", "-q", *extra)
    elif args.task in {"security-test", "attack-demo"}:
        module = "security.run_tests" if args.task == "security-test" else "security.attack_demo"
        run(str(VENV), "-m", module, *extra)
    elif args.task == "cloud-test":
        compose("exec", "-T", "gateway-secure", "python", "-m", "cloud.smoke", *extra)
    elif args.task == "status":
        compose("--profile", "*", "ps")
    elif args.task == "stop":
        compose("--profile", "*", "down")
    elif args.task in {"reset", "clean"}:
        if not args.yes:
            parser.error("This removes this lab's volumes; rerun with --yes. Certificates and .env are kept.")
        compose("--profile", "*", "down", "--volumes", "--remove-orphans")


if __name__ == "__main__":
    main()
