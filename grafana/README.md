# Grafana (optional)

Shows the simulation results as charts in the browser. **Not needed** to run the simulations or the analyses.

## Use
1. Double-click `start_grafana.bat` in the project folder (macOS / Linux: `bash start_grafana.sh`).
   - If Docker Desktop is missing, the Windows file offers to install it. Restart the computer afterwards, open Docker
     Desktop once, and start the file again.
   - The first start downloads the database and Grafana (some minutes).
2. Double-click `run_dmas_simulations.bat`. It finds the running database and stores the results there too.
3. Open http://localhost:3000, choose the run at *simulation* (e.g. `iex2026_jan_psh_dmas`) and click
   *Set time filter to full simulation horizon*. Looking needs no login; to edit, log in with `assume` / `assume`.
4. `stop_grafana.bat` stops it. Stored results are kept.

Running a case again replaces that case in the database; other cases stay.

| Dashboard | Shows |
|---|---|
| ASSUME: Main overview | prices, volumes, generation, storage operation of one run |
| ASSUME: Compare scenarios | difference between two runs of the same plant, e.g. the DMAS agent and the paper's heuristic (below) |
| ASSUME: Training progress | learning agents only (reinforcement learning, later) |

## Compare DMAS with the paper's heuristic
Store the heuristic run too (Grafana running), e.g. January PSH, or all of them with `run_market_simulations.bat`:
```
conda activate iex_analysis
set PYTHONNOUSERSITE=1
python "03_simulation_runs\Heuristic_simulation\run_simulations.py" iex2026_jan_psh --db timescale
```
Then open *ASSUME: Compare scenarios* and choose `iex2026_jan_psh_dmas` and `iex2026_jan_psh_iex_dam`.

## Without Docker
`run_dmas_simulations.bat --db local_db` stores the results in one SQLite file,
`04_simulation_outputs\local_db\assume_db.db`, which opens with e.g. DB Browser for SQLite.

## Problems
| Message | Solution |
|---|---|
| port is already allocated | another program uses the port: in a command prompt, `set IEX_DB_PORT=5433` and `set IEX_GRAFANA_PORT=3001`, then start both .bat files from that window |
| Docker does not respond | open Docker Desktop, wait until it is running, try again (Windows needs WSL 2: `wsl --install`) |
| charts are empty | choose the run at *simulation* and set the time range (step 3) |
| delete all stored results | `docker compose -f grafana\docker-compose.yml down -v` |

If the Grafana of an ASSUME installation (containers `assume_db`, `assume_grafana`) is already running, it is used instead.

The login `assume` / `assume` is ASSUME's public default. Both ports are only open on your own computer; change the
password before you open them to a network. Dashboards: from ASSUME (MIT licence, `vendor\ASSUME_LICENSE.txt`), with INR
instead of EUR.
