#!/usr/bin/env bash
# ===========================================================================
#  One-step setup for the IEX market analysis project (macOS / Linux).
#   1. uses an existing Miniforge/Miniconda/Anaconda, or installs Miniforge
#      (conda-forge, no Terms-of-Service prompt) into ~/miniforge3
#   2. creates (or updates) the conda environment "iex_analysis" from environment.yml,
#      including the bundled ASSUME wheel in vendor/
#   3. checks that all libraries import
#  An internet connection is needed only while this script runs.
#  Usage:  bash setup_env.sh      (or ./setup_env.sh)
# ===========================================================================
set -u
cd "$(dirname "$0")"
ENV_NAME="${IEX_ENV:-iex_analysis}"
export PYTHONNOUSERSITE=1   # ignore packages in ~/.local, e.g. another ASSUME version

fail() { echo; echo "ERROR: $1"; echo "Setup did not finish."; exit 1; }

echo
echo "[1/4] Looking for an existing conda installation..."
. tools/find_conda.sh
if [ -n "$CONDA_ROOT" ]; then
    echo "      Found conda in \"$CONDA_ROOT\""
else
    OS="$(uname -s)"; ARCH="$(uname -m)"
    case "$OS" in
        Darwin) OSN=MacOSX ;;
        Linux)  OSN=Linux ;;
        *) fail "unsupported system $OS (use setup_env.bat on Windows)" ;;
    esac
    [ "$OSN" = "MacOSX" ] && [ "$ARCH" = "aarch64" ] && ARCH=arm64
    URL="https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-${OSN}-${ARCH}.sh"
    INSTALLER="$(mktemp -d)/miniforge.sh"
    echo "      None found. Downloading Miniforge ($OSN $ARCH)..."
    if command -v curl >/dev/null 2>&1; then
        curl -L --fail --retry 3 -o "$INSTALLER" "$URL" || fail "download failed. Check the internet connection and run setup_env.sh again."
    else
        wget -O "$INSTALLER" "$URL" || fail "download failed. Check the internet connection and run setup_env.sh again."
    fi
    echo "[2/4] Installing Miniforge silently into \"$HOME/miniforge3\" (a few minutes)..."
    bash "$INSTALLER" -b -p "$HOME/miniforge3" || fail "Miniforge installation failed."
    rm -f "$INSTALLER"
    CONDA_ROOT="$HOME/miniforge3"
fi
. "$CONDA_ROOT/etc/profile.d/conda.sh"

echo
echo "[3/4] Creating the \"$ENV_NAME\" environment from environment.yml (several minutes)..."
if conda env list | grep -q "^$ENV_NAME "; then
    echo "      The environment already exists: updating it."
    conda env update -n "$ENV_NAME" -f environment.yml --prune || fail "updating the environment failed. See the messages above."
else
    conda env create -y -n "$ENV_NAME" -f environment.yml || fail "creating the environment failed. See the messages above."
fi

echo
echo "[4/4] Checking the installation..."
conda run -n "$ENV_NAME" python -c "import sys, numpy, pandas, scipy, matplotlib, openpyxl, sklearn, plotly, requests, yaml, assume, assume.strategies.dmas_storage_simple; assert assume.__file__.startswith(sys.prefix), 'ASSUME is not installed in this environment: ' + assume.__file__; print('All libraries import correctly. ASSUME', getattr(assume, '__version__', ''))" \
    || fail "some libraries could not be imported."

echo
echo "==========================================================================="
echo " Setup complete."
echo "  - ./run_all_examples.sh        : data preparation and all analysis scripts (offline)"
echo "  - ./run_market_simulations.sh  : re-run the ASSUME market simulations (about 20 min)"
echo "  - ./run_dmas_simulations.sh    : PSH and BESS with the DMAS bidding agent (about 5-10 min)"
echo "  - ./start_grafana.sh           : optional, charts of the simulations in the browser (Docker)"
echo " See README.md for details."
echo "==========================================================================="
