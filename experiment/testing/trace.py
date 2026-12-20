"""Record API dependencies of each regression test."""

import json
import socket
import time
from pathlib import Path

import pytest

from contract import specification, find_operation

PARENT_DIR = Path(__file__).resolve().parents[1]
TRACE_DIR = PARENT_DIR / "traces"
TEST_IP = socket.gethostbyname(socket.gethostname())

graph = {}


def operation_key(service, method, path):
    # Find the corresponding OpenAPI operation.
    spec = specification(service)
    operation = find_operation(spec, method.lower(), path)

    # Replace the concrete URL with its OpenAPI path template.
    for template, methods in spec["paths"].items():
        if methods.get(method.lower()) is operation:
            return f"{service}:{method}:{template}"


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_protocol(item, nextitem):
    # Remember the size of every log file before the test.
    offsets = {
        log: log.stat().st_size
        for log in TRACE_DIR.glob("*.log")
    }

    # Execute the entire test, including setup and cleanup.
    yield

    # Allow completed requests to be written to the logs.
    time.sleep(0.1)

    direct = set()
    indirect = set()

    for log in TRACE_DIR.glob("*.log"):
        with log.open("rb") as file:
            # Read only the entries added during this test.
            file.seek(offsets.get(log, 0))

            for line in file:
                ip, method, path, status = line.decode().split()

                # Ignore requests outside the business API.
                if not path.startswith("/api/v1/"):
                    continue

                operation = operation_key(log.stem, method, path)

                if ip == TEST_IP:
                    direct.add(operation)
                else:
                    indirect.add(operation)

    graph[item.nodeid] = {
        "direct": sorted(direct),
        "indirect": sorted(indirect),
    }


def pytest_sessionfinish(session, exitstatus):
    # Save the dependency graph after a successful test run.
    if exitstatus == 0:
        output = PARENT_DIR / "dependencies.json"
        output.write_text(json.dumps(graph, indent=2))