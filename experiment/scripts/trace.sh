#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p traces

docker compose -p tt-diploma \
  -f compose.yml \
  -f compose.postman.yml \
  -f compose.trace.yml \
  up -d --no-build --no-deps --force-recreate \
  $(docker compose -f compose.yml config --services | grep -- '-service$')

until bash scripts/health.sh; do
  sleep 5
done
bash scripts/restore.sh
bash scripts/test.sh -p trace tests/