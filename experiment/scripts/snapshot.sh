#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

PROJECT_NAME="tt-diploma"
SNAPSHOT_DIR="snapshots/baseline"

mkdir -p snapshots
mkdir "$SNAPSHOT_DIR"

for SERVICE in $(docker compose -p "$PROJECT_NAME" config --services | grep -- '-mongo$'); do
  docker compose -p "$PROJECT_NAME" exec -T "$SERVICE" \
    mongodump --archive --gzip \
    > "$SNAPSHOT_DIR/$SERVICE.archive.gz"
done