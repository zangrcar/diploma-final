#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

PROJECT_NAME="tt-diploma"

for SERVICE in $(docker compose -p "$PROJECT_NAME" config --services | grep -- '-service$'); do
    CONTAINER=$(docker compose -p "$PROJECT_NAME" ps -q "$SERVICE")
    IMAGE=$(docker inspect --format '{{.Image}}' "$CONTAINER")

    docker tag "$IMAGE" "train-ticket-experiment/$SERVICE:baseline"

    echo "$SERVICE: baseline saved"
done