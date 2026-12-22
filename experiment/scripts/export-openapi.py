import argparse
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=ROOT / "openapi")
parser.add_argument("services", nargs="*")
args = parser.parse_args()

args.output.mkdir(parents=True, exist_ok=True)

config = json.loads(subprocess.check_output([
    "docker", "compose", "-p", "tt-diploma",
    "-f", "compose.yml",
    "-f", "compose.postman.yml",
    "config", "--format", "json"
], cwd=ROOT))

for name, service in config["services"].items():
    if not name.endswith("-service"):
        continue

    if args.services and name not in args.services:
        continue

    port = service["ports"][0]["target"]

    data = subprocess.check_output([
        "docker", "compose", "-p", "tt-diploma",
        "exec", "-T", name,
        "curl", "-fsS", "--max-time", "10",
        f"http://127.0.0.1:{port}/v3/api-docs"
    ], cwd=ROOT)

    json.loads(data)

    (args.output / f"{name}.json").write_bytes(data)