@echo off
rem ===========================================================================
rem  One-click setup for the IEX market analysis project (Windows).
rem   1. uses an existing Miniforge/Miniconda/Anaconda, or installs Miniforge
rem      (conda-forge, no Terms-of-Service prompt) into %USERPROFILE%\miniforge3
rem   2. creates (or updates) the conda environment "iex_analysis" from environment.yml,
rem      including the bundled ASSUME wheel in vendor\
rem   3. checks that all libraries import
rem  An internet connection is needed only while this script runs.
rem ===========================================================================
setlocal
cd /d "%~dp0"
set "ENV_NAME=iex_analysis"
rem IEX_ENV can give the environment another name (used for testing)
if defined IEX_ENV set "ENV_NAME=%IEX_ENV%"
rem ignore packages in the user's own Python folder (AppData\Roaming\Python), e.g. another ASSUME version
set "PYTHONNOUSERSITE=1"
set "INSTALLER=%TEMP%\Miniforge3-Windows-x86_64.exe"
set "INSTALLER_URL=https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Windows-x86_64.exe"

echo.
echo [1/4] Looking for an existing conda installation...
call "%~dp0tools\find_conda.bat"
if defined CONDA_ROOT (
    echo       Found conda in "%CONDA_ROOT%"
    goto :have_conda
)

echo       None found. Downloading Miniforge...
curl -L --fail --retry 3 -o "%INSTALLER%" "%INSTALLER_URL%"
if errorlevel 1 (
    echo ERROR: Download failed. Check the internet connection and run setup_env.bat again.
    goto :fail
)
echo [2/4] Installing Miniforge silently into "%USERPROFILE%\miniforge3" ^(a few minutes^)...
start /wait "" "%INSTALLER%" /InstallationType=JustMe /RegisterPython=0 /AddToPath=0 /S /D=%USERPROFILE%\miniforge3
del "%INSTALLER%" 2>nul
set "CONDA_ROOT=%USERPROFILE%\miniforge3"
if not exist "%CONDA_ROOT%\condabin\conda.bat" (
    echo ERROR: Miniforge installation failed.
    goto :fail
)

:have_conda
echo.
echo [3/4] Creating the "%ENV_NAME%" environment from environment.yml ^(several minutes^)...
call "%CONDA_ROOT%\condabin\conda.bat" env list | findstr /r /c:"^%ENV_NAME% " >nul
if errorlevel 1 (
    call "%CONDA_ROOT%\condabin\conda.bat" env create -y -n %ENV_NAME% -f environment.yml
) else (
    echo       The environment already exists: updating it.
    call "%CONDA_ROOT%\condabin\conda.bat" env update -n %ENV_NAME% -f environment.yml --prune
)
if errorlevel 1 (
    echo ERROR: Creating the environment failed. See the messages above.
    goto :fail
)

echo.
echo [4/4] Checking the installation...
call "%CONDA_ROOT%\condabin\conda.bat" run -n %ENV_NAME% python -c "import sys, numpy, pandas, scipy, matplotlib, openpyxl, sklearn, plotly, requests, yaml, assume, assume.strategies.dmas_storage_simple; assert assume.__file__.startswith(sys.prefix), 'ASSUME is not installed in this environment: ' + assume.__file__; print('All libraries import correctly. ASSUME', assume.__version__ if hasattr(assume, '__version__') else '')"
if errorlevel 1 (
    echo ERROR: Some libraries could not be imported.
    goto :fail
)

echo.
echo ===========================================================================
echo  Setup complete.
echo   - run_all_examples.bat        : data preparation and all analysis scripts (offline)
echo   - run_market_simulations.bat  : re-run the ASSUME market simulations (about 20 min)
echo   - run_dmas_simulations.bat    : PSH and BESS with the DMAS bidding agent (about 5-10 min)
echo   - start_grafana.bat           : optional, charts of the simulations in the browser (Docker)
echo  See README.md for details.
echo ===========================================================================
pause
exit /b 0

:fail
echo.
echo Setup did not finish.
pause
exit /b 1
