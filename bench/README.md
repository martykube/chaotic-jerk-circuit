# bench/: run the board and fit its equation

**Why:** the host side: talk to the board's Pico 2 over USB, watch the attractor, record runs on the eight settings, and fit the jerk equation to the board's own recordings to get its fixed point and eigenvalues.

**What:**

| Path | What |
|---|---|
| `capture.py` | Record calibrations and chaotic runs to `data/bench/board<N>/` (`.npz`, one per record, with a JSON `meta` field); `--fake` needs no board |
| `fit_eq.py` | The equation fitted to the recordings: per-session ADC offsets, per-run fits, and the answer key (fixed points and eigenvalues in the raw ADC volts the recordings use) |
| `live.py`, `live.html` | Live view in a web browser: a software oscilloscope, with buttons for the eight settings |
| `jerkproto.py` | The USB protocol (`../firmware/PROTOCOL.md`) on the host side, ADC codes -> volts, and a simulated board |
| `test_firmware.py` | Runs the real firmware (`../firmware/main.c`) on a PC against a simulated board |

**Calibrate and record:**

1. Power the board for at least 10 minutes first (warm-up).
2. `python3 bench/capture.py session --board N` records 10 calibration ramps (integrator time constants against the 2.5 V reference), then 5 chaotic runs of 62 s on each of the 8 settings: about 45 minutes, unattended. Every record of the session carries the same `session` id in its meta (`jerk-board<N>-<UTC start>`); `--session ID` sets it, also for a single `cal` or `run`.
3. `python3 bench/fit_eq.py key data/bench/boardN` fits all three equations on each setting's first run and prints the board's fixed points and eigenvalues, in the raw ADC volts the recordings use.

Other commands: `capture.py id` (which board is this), `capture.py run --board N --sel 4` (5 runs on one setting), `fit_eq.py offsets` and `fit_eq.py fit` (see the top of `fit_eq.py`). Needs Python 3 with numpy, scipy and pyserial.
