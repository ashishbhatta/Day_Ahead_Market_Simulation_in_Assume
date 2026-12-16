#!/usr/bin/env bash
# Stops the Grafana and database containers of this project. Stored results are kept.
cd "$(dirname "$0")"
docker compose -f grafana/docker-compose.yml down
