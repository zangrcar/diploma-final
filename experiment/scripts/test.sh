#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

docker run --rm \
  --network tt-diploma_my-network \
  -v "$PWD:/experiment:ro" \
  -v "$PWD/traces:/experiment/traces" \
  -v "$PWD/dependencies.json:/experiment/dependencies.json" \
  -v "$PWD/results:/experiment/results" \
  -w /experiment/testing \
  tt-diploma-testing \
  python -m pytest -p no:cacheprovider "$@"