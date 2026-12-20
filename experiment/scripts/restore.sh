#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

PROJECT_NAME="tt-diploma"
SNAPSHOT_DIR="snapshots/baseline"

for SERVICE in $(docker compose -p "$PROJECT_NAME" config --services | grep -- '-mongo$'); do
  docker compose -p "$PROJECT_NAME" exec -T "$SERVICE" \
    mongorestore --drop --archive --gzip --stopOnError \
    --nsExclude='admin.*' \
    --nsExclude='local.*' \
    --nsExclude='config.*' \
    < "$SNAPSHOT_DIR/$SERVICE.archive.gz"
done

docker compose -p "$PROJECT_NAME" exec -T ts-travel-service \
  curl -fsS -X DELETE http://mailpit:8025/api/v1/messages

bash scripts/state.sh > snapshots/current-state.txt

diff "$SNAPSHOT_DIR/state.txt" snapshots/current-state.txt