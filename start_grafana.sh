#!/usr/bin/env bash
# ===========================================================================
#  OPTIONAL: starts Grafana (charts in the browser) and its database with Docker (macOS / Linux).
#  The simulations and analyses also work without it.
#  Afterwards run ./run_dmas_simulations.sh: the results appear in Grafana.
# ===========================================================================
cd "$(dirname "$0")"
export IEX_GRAFANA_PORT="${IEX_GRAFANA_PORT:-3000}" IEX_DB_PORT="${IEX_DB_PORT:-5432}"

if ! command -v docker >/dev/null 2>&1; then
    echo "Docker is not installed. Install it, then run this script again:"
    echo "  macOS: https://www.docker.com/products/docker-desktop/"
    echo "  Linux: https://docs.docker.com/engine/install/"
    exit 1
fi
if ! docker info >/dev/null 2>&1; then
    echo "Docker is not running (or this user may not use it). Start Docker, then run this script again."
    exit 1
fi

names="$(docker ps --format '{{.Names}}')"
if [ "$IEX_DB_PORT" = "5432" ] && echo "$names" | grep -qx assume_db && echo "$names" | grep -qx assume_grafana; then
    echo "The Grafana of an ASSUME installation is already running: using that one."
elif ! docker compose -f grafana/docker-compose.yml up -d --wait; then
    echo
    echo "ERROR: Grafana did not start. If a port is already in use, choose other ports and use them for both scripts:"
    echo "    export IEX_DB_PORT=5433 IEX_GRAFANA_PORT=3001"
    exit 1
fi

echo
echo "Grafana is running: http://localhost:$IEX_GRAFANA_PORT   (login, only to edit: assume / assume)"
echo "Now run ./run_dmas_simulations.sh; its results appear in Grafana."
echo "./stop_grafana.sh stops it again (stored results are kept)."
