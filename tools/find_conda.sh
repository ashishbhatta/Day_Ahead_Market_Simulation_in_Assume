# Sourced by setup_env.sh and tools/activate_env.sh (macOS / Linux).
# Sets CONDA_ROOT to a conda installation (Miniforge, Miniconda, Anaconda), or leaves it empty.
# A root that already holds the "iex_analysis" environment is preferred.
_iex_env="${IEX_ENV:-iex_analysis}"
_cands=()
if command -v conda >/dev/null 2>&1; then
    _c="$(command -v conda)"
    case "$_c" in
        */condabin/conda|*/bin/conda|*/Scripts/conda) _cands+=("$(cd "$(dirname "$_c")/.." && pwd)") ;;
    esac
fi
[ -n "${CONDA_EXE:-}" ] && _cands+=("$(cd "$(dirname "$CONDA_EXE")/.." && pwd)")
for _d in "$HOME/miniforge3" "$HOME/mambaforge" "$HOME/miniconda3" "$HOME/anaconda3" \
          "$HOME/opt/miniforge3" "$HOME/opt/miniconda3" "$HOME/opt/anaconda3" \
          /opt/miniforge3 /opt/miniconda3 /opt/anaconda3 /opt/conda \
          /opt/homebrew/Caskroom/miniforge/base /usr/local/Caskroom/miniforge/base; do
    _cands+=("$_d")
done
CONDA_ROOT=""
for _d in "${_cands[@]}"; do
    if [ -f "$_d/etc/profile.d/conda.sh" ] && [ -d "$_d/envs/$_iex_env" ]; then CONDA_ROOT="$_d"; break; fi
done
if [ -z "$CONDA_ROOT" ]; then
    for _d in "${_cands[@]}"; do
        if [ -f "$_d/etc/profile.d/conda.sh" ]; then CONDA_ROOT="$_d"; break; fi
    done
fi
unset _c _d _cands _iex_env
