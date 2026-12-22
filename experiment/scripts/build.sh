#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

JAVA_IMAGE="eclipse-temurin:8u512-b09-jre@sha256:1ddd5cc9ac1dac409c938e97db3e39553e89355632cd93ef3bd2604c42a2adc2"
MAVEN_IMAGE="maven:3.6.3-jdk-8@sha256:ac624d39dd0b7bed827d4b0d1bbaeb457012e0cba0fb6c53ce34b00bed16ec08"

docker pull "$JAVA_IMAGE"
docker tag "$JAVA_IMAGE" java:8-jre

MAVEN_ARGS=(-B clean package -DskipTests)

if [ "$#" -gt 0 ]; then
  MODULES=$(IFS=,; echo "$*")
  MAVEN_ARGS+=(-pl "$MODULES" -am)
fi

docker run --rm \
  --platform linux/amd64 \
  -v "$PWD/train-ticket:/workspace" \
  -v tt-diploma:/root/.m2 \
  -w /workspace \
  "$MAVEN_IMAGE" \
  mvn "${MAVEN_ARGS[@]}"

docker compose build "$@"