# NFL Big Data Modeling

## Initial Approach
Predicting pressure rate for defensive linemen is not play-time dependent, so it seems like a decent initial metric to look at. Using a Random Forest model as it is the best for looking at feature importances, then moving to xgboost and SVR afterwards.

## Pressure rate

`pressure_rate = pressures / pass-rush snaps`, per player, pooled over every game in `player_play.csv`. It's the same definition the defense leaderboard uses.

- **Pass-rush snap:** a pass play (`pass_result` set) on which the player has a `player_get_off` (get-off is only measured for players who rushed).
- **Pressure:** a play with a `time_to_pressure` (set exactly when the player pressured the QB).
- Plays nullified by penalty are excluded.
- **Players:** DE, DT and NT (`nfl_position` in `players.csv`) with combine results and at least 100 pass-rush snaps (`--min-snaps`). That's 59 players, with a mean pressure rate of 8.5% (SD 3.6%).

## Combine features

The model uses the 12 raw measurements from `combine_results.csv`. Missing is the share of the 59 players without that measurement.

| Feature | Column | Unit | Missing |
|---|---|---|---|
| Height | `combine_height` | in | 0% |
| Weight | `combine_weight` | lb | 0% |
| Hand size | `hand_size` | in | 0% |
| Arm length | `arm_length` | in | 0% |
| Wingspan | `wing_span` | in | 0% |
| 10-yard split | `ten_yd_split` | s | 17% |
| 40-yard dash | `forty` | s | 17% |
| Vertical jump | `vertical` | in | 7% |
| Broad jump | `broad_jump` | in | 10% |
| 3-cone drill | `three_cone` | s | 58% |
| Short shuttle | `short_shuttle` | s | 58% |
| Bench press | `bench_reps` | reps | 49% |

Skipped drills are filled with the median, computed within each CV fold. Each drill also gets a "skipped" flag, so the model can use the fact that a player sat out.

## Results

Nested 5-fold CV on the 59 players (`just train-dl-pressure-all`). Predicting the mean every time gives an RMSE of 0.0359.

| Model | RMSE | MAE | R² |
|---|---|---|---|
| Random forest | 0.0275 ± 0.0034 | 0.0234 | 0.30 ± 0.20 |
| XGBoost | 0.0278 ± 0.0035 | 0.0233 | 0.28 ± 0.21 |
| SVR | 0.0287 ± 0.0042 | 0.0244 | 0.23 ± 0.24 |

The differences between models are much smaller than the fold-to-fold spread, so none is clearly better. Weight and 40-yard dash rank highest for both tree models.

Not used:
- **NGS scores:** `ngs_athleticism_score` is built from the drills above, `ngs_college_production_score` isn't a combine metric, and `ngs_final_score` blends the two.
- **Combine drill tracking data** (`combine_tracking.csv`).
