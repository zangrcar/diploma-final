import json
import subprocess
from pathlib import Path
from urllib.request import urlopen

root = Path(__file__).resolve().parents[1]
output = root / "openapi"
output.mkdir(exist_ok=True)

config = json.loads(subprocess.check_output([
    "docker", "compose", "-p", "tt-diploma",
    "-f", "compose.yml",
    "-f", "compose.postman.yml",
    "config", "--format", "json"
], cwd=root))

for name, service in config["services"].items():
    if not name.endswith("-service"):
        continue

    port = service["ports"][0]["published"]

    with urlopen(f"http://127.0.0.1:{port}/v3/api-docs", timeout=10) as response:
        (output / f"{name}.json").write_bytes(response.read())

    print(f"Exported {name}")