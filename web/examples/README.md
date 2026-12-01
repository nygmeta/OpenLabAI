# Example protocol files written by the planner page

These files were written by `web/index.html` and then run through the Opentrons
simulator (`opentrons_simulate`, opentrons 8.8.2) on November 28, 2026. The simulator
finished without errors for both. Neither file has been run on a robot.

| File | Parameters | Simulator output |
|---|---|---|
| `serial_dilution_default.py` | 2-fold, 8 points, 3 replicates, 100 uL, blank wells | `serial_dilution_default_simulator_output.txt` |
| `serial_dilution_three_fold_six_points.py` | 3-fold, 6 points, 2 replicates, 90 uL, no blank wells | `serial_dilution_three_fold_six_points_simulator_output.txt` |
