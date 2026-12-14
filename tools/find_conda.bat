@echo off
rem ---------------------------------------------------------------------------
rem  Sets CONDA_ROOT to a Miniforge / Miniconda / Anaconda installation.
rem  1st choice: an installation that already contains the "iex_analysis" environment
rem  2nd choice: the first installation found (common install folders, then conda on PATH)
rem  Used by setup_env.bat and activate_env.bat. CONDA_ROOT stays empty if none is found.
rem ---------------------------------------------------------------------------
set "CONDA_ROOT="
set "_CANDIDATES="%USERPROFILE%\miniforge3" "%USERPROFILE%\Miniconda3" "%USERPROFILE%\anaconda3" "%LOCALAPPDATA%\miniforge3" "%LOCALAPPDATA%\Miniconda3" "%LOCALAPPDATA%\anaconda3" "%ProgramData%\miniforge3" "%ProgramData%\Miniconda3" "%ProgramData%\anaconda3""
for /f "delims=" %%P in ('where conda.bat 2^>nul') do call :add "%%~dpP.."

for %%D in (%_CANDIDATES%) do (
    if not defined CONDA_ROOT if exist "%%~D\condabin\conda.bat" if exist "%%~D\envs\iex_analysis\python.exe" set "CONDA_ROOT=%%~fD"
)
for %%D in (%_CANDIDATES%) do (
    if not defined CONDA_ROOT if exist "%%~D\condabin\conda.bat" set "CONDA_ROOT=%%~fD"
)
set "_CANDIDATES="
goto :eof

:add
set "_CANDIDATES=%_CANDIDATES% "%~1""
goto :eof
