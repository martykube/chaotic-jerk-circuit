# Pico 2 ↔ laptop protocol (firmware 0.2)

USB CDC serial (the baud setting is ignored). The USB serial-number string is the RP2350 unique ID, so each board identifies itself.

## Commands (laptop → board)

ASCII lines ending in `\n`, case-insensitive.

| Command | Effect |
|---|---|
| `ID` / `STATE` | Reply with a `T` packet: `STATE fw=… id=… sel= cal= rst= aoff= fs= D= raw= div= stream= overflow= qdrop=` |
| `SEL n` | Mux channel n = 0–7 (GP2–4) |
| `CAL 0\|1` | GP5: R1–R3 to ground instead of N1 (integrator calibration) |
| `RST 0\|1` | GP6: short C1–C3 (integrators to 0) |
| `AOFF 0\|1` | GP7: disconnect the A resistor (mux INH) |
| `RATE fs [D]` | Output frames per second per channel; D raw readings averaged per frame (default: largest D that fits under 500 kS/s with an integer ADC divider). Not while streaming. |
| `RUN [n]` | Start streaming; stop by itself after n frames (0 or none: until `STOP`) |
| `STOP` | Stop streaming |
| `BOOT` | Reboot into the UF2 bootloader (for reflashing without the button) |

When the laptop closes the port, the board stops streaming and releases CAL, RST and AOFF; SEL stays as it was.

Every switch command sends an `E` packet, also while streaming, so switch changes are timestamped against the data.

## Packets (board → laptop)

Little-endian. Header, 8 bytes:

| Offset | Size | Field |
|---|---|---|
| 0 | 2 | magic `A5 5A` |
| 2 | 1 | type: `D` data, `E` event, `T` text |
| 3 | 1 | flags: bit 0 = ADC overflow (data lost) since the last packet, bit 1 = packets dropped because USB fell behind |
| 4 | 2 | payload length |
| 6 | 2 | packet sequence number (wraps) |

**`D` payload:** u64 index of the first frame in this run, u16 frame count n, u16 0, then n frames of 3 × u16 (X, YM, Z).
- Each value is the mean of D 12-bit readings, × 16 (0–65520).
- ADC volts = value / 65536 × 3.3 V. Circuit volts = (1.65 − ADC volts) / 0.5, from the level shifters U2b–d.
- Missing frames show up as gaps in the frame index.

**`E` payload:** 16 bytes.
- u64 raw-reading index when the switch changed (0 if not streaming).
- u32 raw readings per frame (3 D), so the event frame = raw / (3 D).
- u8 switch state: bits 0–2 SEL, bit 3 CAL, bit 4 RST, bit 5 AOFF.
- u8 command letter (`S` `C` `R` `A`, or `G` = run start).
- u8 streaming flag, u8 0.

**`T` payload:** ASCII text (`STATE …`, `DONE frames=… overflow=… qdrop=…`, `ERR …`).

## Timing

- **ADC clock:** 48 MHz from the crystal (USB PLL). Raw rate = 48 MHz / (1 + div), where `div` is the ADC DIV register / 256. The `STATE` reply gives the exact `fs`.
- **Channel order:** round-robin X, YM, Z. Within a frame the three channels' centre times differ by one raw reading, 2 µs at 5 kS/s with D = 32. The capture metadata records this offset.
