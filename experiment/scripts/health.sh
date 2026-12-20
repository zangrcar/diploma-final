#!/usr/bin/env bash

cd "$(dirname "$0")/.."

PROJECT_NAME="tt-diploma"

SERVICES=(
  station-service:12345
  train-service:14567
  route-service:11178
  price-service:16579
  config-service:15679
  order-service:12031
  order-other-service:12032
  seat-service:18898
  basic-service:15680
  ticketinfo-service:15681
  travel-service:12346
  preserve-service:14568
  security-service:11188
  contacts-service:12347
  user-service:12342
  notification-service:17853
  inside-payment-service:18673
  payment-service:19001
  cancel-service:18885
  assurance-service:18888
)

FAILED=0

for SERVICE in "${SERVICES[@]}"; do
  NAME="ts-${SERVICE%%:*}"
  PORT="${SERVICE##*:}"

  if docker compose -p "$PROJECT_NAME" exec -T "$NAME" \
    curl -fsS "http://localhost:$PORT/v3/api-docs" \
    > /dev/null 2>&1; then
    echo "$NAME: OK"
  else
    echo "$NAME: FAILED"
    FAILED=1
  fi
done

exit "$FAILED"