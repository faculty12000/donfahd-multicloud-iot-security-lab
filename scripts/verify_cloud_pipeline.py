"""Start and verify each optional local cloud path, then restore the local backend."""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab import ROOT, VENV  # noqa: E402


def main() -> None:
    results = []
    try:
        for backend in ("aws", "azure", "gcp"):
            subprocess.run([str(VENV), "lab.py", backend], cwd=ROOT, check=True)
            subprocess.run([str(VENV), "lab.py", "simulator", "--mode", "secure", "--count", "3",
                            "--interval", "0.5"], cwd=ROOT, check=True)
            result = subprocess.run(["docker", "compose", "exec", "-T", "gateway-secure", "python", "-m",
                                     "cloud.verify_gateway"], cwd=ROOT, text=True, capture_output=True, check=True)
            results.append(json.loads(result.stdout))
    finally:
        subprocess.run([str(VENV), "lab.py", "local"], cwd=ROOT, check=True)
    evidence = ROOT / "security/test-results/cloud-pipeline.json"
    evidence.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
