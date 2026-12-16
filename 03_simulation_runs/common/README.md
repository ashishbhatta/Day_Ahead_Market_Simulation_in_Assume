# Shared code for the storage bidding agents

| File | Use |
|---|---|
| `iex_runner.py` | runs an agent's cases; output folder, CSV / SQLite / Grafana database (`--db`), training of learning agents |
| `iex_validate.py` | checks and results tables with the paper's formulas; writes `agent_comparison.csv` |
| `storage_soc.py` | correct SOC at bidding time (`prepare_day`); every storage agent needs it |

`Heuristic_simulation` (the paper's runs) only uses the database option (`--db`) of `iex_runner.py`.

## Add a new agent

1. Copy `DMAS_simulation` to a new folder, e.g. `RL_simulation`, and replace `soc_safe_dmas.py` by your strategy.
2. In `run_simulations.py` and `validate_results.py` set the agent name and the strategy:
   `main("rl", HERE, {"storage_rl": MyStrategy})`.
3. In every case folder:
   - `config.yaml`: rename the study case `dmas:` to the agent name (`rl:`) and set its `bidding_strategy_params`
   - `storage_units.csv`: `bidding_EOM` = the strategy name (`storage_rl`)
4. Run `run_simulations.py`, then `validate_results.py`. Results go to `04_simulation_outputs\rl\`, and the agent
   appears in `04_simulation_outputs\agent_comparison.csv` and in Grafana (`iex2026_jan_psh_rl`).

Agent results must stay in their own subfolder: the analysis scripts in `05_analysis` treat the runs at the
top level of `04_simulation_outputs` as the paper's runs.

## Notes for a reinforcement-learning (RL) agent

The runner already trains first and then runs the trained policy when the config switches learning on
(prepared, **not tested yet**: no RL agent exists in this project so far).

- **Install PyTorch:** `conda activate iex_analysis`, then `pip install torch`. It is not in `environment.yml` because
  it is large and only RL needs it. Without it, ASSUME does not offer its learning strategies.
- **Starting point:** ASSUME's `storage_energy_learning` (class `StorageEnergyLearningStrategy`).
- **Config:** a `learning_config:` block in the study case (`learning_mode: true`, `training_episodes`,
  `trained_policies_save_path`, ...). ASSUME's `examples/inputs/example_02*` folders show complete configurations.
- **SOC:** call `prepare_day(unit, product_tuples)` at the start of `calculate_bids`. Otherwise the agent learns from a
  wrong SOC, and `accepted_equals_executed` fails.
- **Train and test on different days.** Testing on the training days overstates the revenue.
- Trained policies (`learned_strategies/`) and `tensorboard/` logs are ignored by git.
- Training progress is shown in the Grafana dashboard *ASSUME: Training progress*.
