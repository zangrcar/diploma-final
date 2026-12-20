#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

PROJECT_NAME="tt-diploma"

for SERVICE in $(docker compose -p "$PROJECT_NAME" config --services | grep -- '-mongo$' | sort); do
  echo "$SERVICE"

  docker compose -p "$PROJECT_NAME" exec -T "$SERVICE" \
    mongo --quiet --eval '
      db.getMongo().getDBNames().sort().forEach(function(name) {
        if (["admin", "local", "config"].includes(name)) return;

        var database = db.getSiblingDB(name);

        database.getCollectionNames().sort().forEach(function(c) {
          printjson(database.getCollection(c).find().sort({_id: 1}).toArray());
        });
      });
    ' | shasum -a 256
done


docker compose -p "$PROJECT_NAME" exec -T ts-travel-service \
  curl -fsS http://mailpit:8025/api/v1/messages \
  | python3 -c 'import json, sys; print(json.load(sys.stdin)["total"])'