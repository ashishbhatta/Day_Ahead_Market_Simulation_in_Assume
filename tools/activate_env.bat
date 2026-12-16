@echo off
rem ---------------------------------------------------------------------------
rem  Activates the project environment (iex_analysis) in the calling window.
rem  Usage from another .bat:   call "<project>\tools\activate_env.bat" || exit /b 1
rem ---------------------------------------------------------------------------
call "%~dp0find_conda.bat"
if not defined CONDA_ROOT (
    echo ERROR: Conda was not found. Run setup_env.bat in the project folder first.
    exit /b 1
)
rem IEX_ENV can name another environment or an environment folder (used for testing)
rem ignore packages in the user's own Python folder (another ASSUME version there would be used otherwise)
set "PYTHONNOUSERSITE=1"
if not defined IEX_ENV set "IEX_ENV=iex_analysis"
call "%CONDA_ROOT%\condabin\conda.bat" activate "%IEX_ENV%"
if errorlevel 1 (
    echo ERROR: The environment "%IEX_ENV%" does not exist. Run setup_env.bat first.
    exit /b 1
)
exit /b 0
