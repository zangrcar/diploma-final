from pathlib import Path
import subprocess
import json
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
CHANGES_DIR = ROOT / "changes"
PATCHES_DIR = CHANGES_DIR / "patches"
GIT_ROOT = ROOT.parent
RESULTS_DIR = ROOT / "results"
OASDIFF_IMAGE = "tufin/oasdiff:v1.46.0@sha256:67581554d27e2ea46d16723da327be473d4d5480541f57dabb91fee8a7ae06cf"
HTTP_METHODS = {
    "get", "post", "put", "patch",
    "delete", "head", "options", "trace"
}

def run(command, capture=False, check=True):
    print(f"\n> {' '.join(command)}", flush=True)

    return subprocess.run(
        command,
        cwd=ROOT,
        check=check,
        capture_output=capture,
        text=True
    )

def loadChanges():
    with (CHANGES_DIR / "changes.json").open() as file:
        return json.load(file)

def applyChange(change):
    patch = PATCHES_DIR / f"{change['id']}.patch"

    run(["git", "-C", str(GIT_ROOT), "apply", "--check", str(patch)])
    run(["git", "-C", str(GIT_ROOT), "apply", str(patch)])

def revertChange(change):
    patch = PATCHES_DIR / f"{change['id']}.patch"

    run(["git", "-C", str(GIT_ROOT), "apply", "--reverse", str(patch)])

def buildChange(change):
    run(["bash", "scripts/build.sh"] + change["modified_services"])

def restoreImages(change):
    for service in change["modified_services"]:
        image = f"train-ticket-experiment/{service}"

        run(["docker", "tag", f"{image}:baseline", f"{image}:latest"])

def restartServices(change):
    run([
        "docker", "compose", "-p", "tt-diploma",
        "up", "-d",
        "--no-deps",
        "--no-build",
        "--force-recreate"
    ] + change["modified_services"])

def waitForHealth():
    deadline = time.monotonic() + 120

    while True:
        try:
            run(["bash", "scripts/health.sh"])
            return
        except subprocess.CalledProcessError:
            if time.monotonic() >= deadline:
                raise

            time.sleep(2)

def exportOpenAPI(change):
    output = RESULTS_DIR / change["id"] / "openapi"

    run([
        "python3", "scripts/export-openapi.py",
        "--output", str(output)
    ] + change["modified_services"])

def diffOpenAPI(change):
    output = RESULTS_DIR / change["id"] / "oasdiff"
    output.mkdir(parents=True, exist_ok=True)

    diffs = {}

    for service in change["modified_services"]:
        result = run([
            "docker", "run", "--rm",
            "-v", f"{ROOT}:/experiment:ro",
            OASDIFF_IMAGE,
            "changelog",
            f"/experiment/openapi/{service}.json",
            f"/experiment/results/{change['id']}/openapi/{service}.json",
            "--format", "json"
        ], capture=True)

        (output / f"{service}.json").write_text(result.stdout)

        diffs[service] = json.loads(result.stdout)

    return diffs

def loadOperations(file, service):
    specification = json.loads(file.read_text())

    name = service.removeprefix("ts-").removesuffix("-service")

    return {
        f"{name}:{method.upper()}:{path}"
        for path, definition in specification["paths"].items()
        for method in definition
        if method in HTTP_METHODS
    }

def getChangedOperations(change, diffs):
    operations = set()

    for service, findings in diffs.items():
        name = service.removeprefix("ts-").removesuffix("-service")

        baseline = loadOperations(
            ROOT / "openapi" / f"{service}.json",
            service
        )

        modified = loadOperations(
            RESULTS_DIR / change["id"] / "openapi" / f"{service}.json",
            service
        )

        for finding in findings:
            path = finding.get("path")
            method = finding.get("operation")

            if path and method:
                operations.add(f"{name}:{method.upper()}:{path}")

            elif path:
                matching = {
                    operation
                    for operation in baseline | modified
                    if operation.split(":", 2)[2] == path
                }

                if not matching:
                    raise ValueError(f"Unmapped path: {path}")

                operations.update(matching)

            elif finding.get("section") == "components":
                print(f"Component finding skipped: {finding['id']}")

            else:
                raise ValueError(f"Unmapped finding: {finding}")

    return operations

def loadDependencies():
    with (ROOT / "dependencies.json").open() as file:
        return json.load(file)

def selectTests(operations):
    dependencies = loadDependencies()

    changedServices = {
        operation.split(":", 1)[0]
        for operation in operations
    }

    testsA = list(dependencies.keys())
    testsB = []
    testsC = []

    for test, connections in dependencies.items():
        testOperations = connections["direct"] + connections["indirect"]

        testServices = {
            operation.split(":", 1)[0]
            for operation in testOperations
        }

        if changedServices.intersection(testServices):
            testsB.append(test)

        if operations.intersection(testOperations):
            testsC.append(test)

    return {
        "A": testsA,
        "B": testsB,
        "C": testsC
    }

def restoreState():
    run(["bash", "scripts/restore.sh"])

def readTestResults(report):
    results = {}

    for case in ET.parse(report).getroot().iter("testcase"):
        file = case.get("classname").replace(".", "/") + ".py"
        test = f"{file}::{case.get('name')}"

        if case.find("error") is not None:
            status = "error"
        elif case.find("failure") is not None:
            status = "failed"
        elif case.find("skipped") is not None:
            status = "skipped"
        else:
            status = "passed"

        results[test] = status

    return results

def runTests(change, strategy, repetition, tests):
    output = (
        RESULTS_DIR / change["id"] / "tests"
        / strategy / str(repetition)
    )
    output.mkdir(parents=True, exist_ok=True)

    if not tests:
        summary = {
            "change": change["id"],
            "strategy": strategy,
            "repetition": repetition,
            "duration": 0.0,
            "exit_code": None,
            "selected": [],
            "results": {}
        }

        (output / "summary.json").write_text(
            json.dumps(summary, indent=2)
        )

        print(f"{strategy}: 0 tests selected")
        return summary

    report = output / "junit.xml"
    report.unlink(missing_ok=True)
    reportPath = report.relative_to(ROOT).as_posix()

    start = time.perf_counter()

    result = run([
        "bash", "scripts/test.sh",
        "-q",
        f"--junitxml=/experiment/{reportPath}"
    ] + tests, capture=True, check=False)

    duration = time.perf_counter() - start

    (output / "stdout.log").write_text(result.stdout)
    (output / "stderr.log").write_text(result.stderr)

    if result.returncode not in (0, 1) or not report.exists():
        raise RuntimeError("Test execution error")

    print(f"{strategy}: {len(tests)} tests in {duration:.3f}s")

    testResults = readTestResults(report)

    if set(testResults) != set(tests):
        raise RuntimeError("Selected and reported tests do not match")

    summary = {
        "change": change["id"],
        "strategy": strategy,
        "repetition": repetition,
        "duration": duration,
        "exit_code": result.returncode,
        "selected": tests,
        "results": testResults
    }

    (output / "summary.json").write_text(
        json.dumps(summary, indent=2)
    )

    return summary

def runStrategies(change, selected):
    orders = [
        ["A", "B", "C"],
        ["B", "C", "A"],
        ["C", "A", "B"]
    ]

    for repetition, order in enumerate(orders, start=1):
        for strategy in order:
            restoreState()

            runTests(
                change,
                strategy,
                repetition,
                selected[strategy]
            )

def main():
    run(["bash", "scripts/health.sh"])

    changes = loadChanges()


    for change in changes:
        print(f"\n=== {change['id']} ===", flush=True)

        applyChange(change)

        try:
            buildChange(change)
            restartServices(change)
            waitForHealth()
            exportOpenAPI(change)
            diffs = diffOpenAPI(change)
            operations = getChangedOperations(change, diffs)
            selected = selectTests(operations)
            runStrategies(change, selected)
        finally:
            try:
                revertChange(change)
            finally:
                restoreImages(change)
                restartServices(change)
                waitForHealth()
                restoreState()

if __name__ == "__main__":
    main()