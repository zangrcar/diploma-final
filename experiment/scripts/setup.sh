#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

PROJECT_NAME="tt-diploma"

docker compose -p "$PROJECT_NAME" up -d --no-build

docker compose -p "$PROJECT_NAME" ps

bash ./scripts/health.sh