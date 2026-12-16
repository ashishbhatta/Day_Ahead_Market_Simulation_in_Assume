# Sourced by the run_*.sh scripts (macOS / Linux): activates the conda environment.
#   IEX_ENV=<name or path>  use another conda environment (default: iex_analysis)
#   IEX_NO_CONDA=1          skip conda; use the "python" already on PATH (e.g. your own venv)
if [ "${IEX_NO_CONDA:-0}" = "1" ]; then
    echo "IEX_NO_CONDA=1: using $(command -v python)"
    return 0 2>/dev/null || exit 0
fi
export PYTHONNOUSERSITE=1   # ignore packages in ~/.local (another ASSUME version there would be used otherwise)
. "$(dirname "${BASH_SOURCE[0]}")/find_conda.sh"
if [ -z "$CONDA_ROOT" ]; then
    echo "ERROR: conda was not found. Run ./setup_env.sh first."
    return 1 2>/dev/null || exit 1
fi
. "$CONDA_ROOT/etc/profile.d/conda.sh"
if ! conda activate "${IEX_ENV:-iex_analysis}"; then
    echo "ERROR: the environment \"${IEX_ENV:-iex_analysis}\" could not be activated. Run ./setup_env.sh first."
    return 1 2>/dev/null || exit 1
fi
