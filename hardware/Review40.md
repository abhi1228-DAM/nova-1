# NOVA-1 • Offline review for physical milestones

No devices are opened. There is no hardware control path. The software does not certify a safe robot or validate the provenance of supplied data.

Run `python -m unittest discover -v` here for the synthetic fixtures. Run `python review40.py recording.json` for a recorded session. NumPy is required. See test_review40.py for a complete synthetic example.

| Stage | Offline support | Real evidence still required |
|---|---|---|
| V3.1 | Tabletop geometry and joint profile | Assembled fixture and measured geometry |
| V3.2 | Position, sample timing, fault and stop flag checks | Actual power, watchdog and independent stop verification |
| V3.3 | Planar camera fit with leave-one-out residuals | Measured calibration points and physical picks |
| V3.4 | Joint tracking error and peak current and temperature | Synchronized measured trajectories and device-specific limits |
| V3.5 | Loss and reacquisition counts within each carrying interval | Supervised recovery logs including failed trials |
| V4.0 | Humanoid channel profile and reported tilt | Physical mapping, balance tests and witnessed end-to-end runs |

A recording contains source (synthetic, simulation or recorded), profile (tabletop or humanoid), points and samples. Supply six or more non-degenerate camera points with u, v in pixels and x_mm, y_mm measured on the work plane. The affine model assumes negligible perspective distortion.

Each sample must include integer time_ms, estop, faults, positions, predicted, max_temp_c, current_a, grip and carrying. The two joint maps must match passive.py and use consistent units, radians for rotation and metres for translation. Humanoid records also require roll_deg and pitch_deg. The capture process must time-align predictions to observations. Missing channels, non-finite values, stop flags, faults and sample gaps over 100 ms reject the session. Preserve rejected logs for review. The reader cannot prove stop functionality. Carrying denotes the intended carry interval and grip denotes observed contact. A lost grip still missing at interval end counts as unrecovered.
