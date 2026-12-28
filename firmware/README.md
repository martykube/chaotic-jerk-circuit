# Pico 2 firmware

Streams X, YM and Z over USB and drives the board's switches (mux, CAL, RST, AOFF). Protocol: `PROTOCOL.md`. Laptop side: `../bench/capture.py`.

**Build** (Pico SDK 2.2.0 at /data/marty/pico-sdk, or set PICO_SDK_PATH):

    mkdir -p build && cd build && cmake -DCMAKE_BUILD_TYPE=Release .. && make -j8

**Flash:** hold BOOTSEL while plugging in USB, then copy `build/jerk_fw.uf2` to the RP2350 drive. After the first flash, `BOOT` over serial reboots into the bootloader, so the button isn't needed again.

**Check:** the LED blinks once a second when idle and fast while streaming. Run `python bench/capture.py id`.

At power-up the mux sits on channel 4 (A = 0.625, robustly chaotic) with CAL, RST and AOFF low, so the circuit runs without the laptop.

**Test without a board:** `python bench/test_firmware.py` compiles this same `main.c` for the PC (`hosttest/`), connects it to a simulated jerk board, and checks the commands, the eight settings, switch timestamps, calibration and stopping. `--fake` in `capture.py` and `live.py` runs the same thing.

**Works on hardware:** boards 0004 and 0006 (2026-12-27/28), as shown in the main README.

**Calibration:** the firmware runs the calibration ramps itself (`CAL` command, `PROTOCOL.md`). How to calibrate, record and fit: [`../bench/README.md`](../bench/README.md).
