# Ordering an assembled Jerk board (rev 2)

1. At jlcpcb.com, upload `kicad/jlcpcb/jerk-gerbers-JLCPCB.zip`. Settings: 4 layers, board size as detected, quantity 5, ENIG if you want the gold art, otherwise defaults.
2. Turn on **PCB Assembly**, top side, and choose how many of the 5 to assemble. Through-hole assembly must be allowed: J1 is through-hole.
3. Upload `kicad/jlcpcb/jerk-BOM-JLCPCB.csv` and `kicad/jlcpcb/jerk-CPL-JLCPCB.csv`. Every line should match a part in stock.
4. **In the placement preview, check pin 1 and orientation** on U1-U7, the WSON reference, D1-D5, A1 (the Pico: USB end at the board edge) and J1. Fix any rotation in the preview before paying.
5. When it arrives: hold the Pico's BOOTSEL button while plugging in USB (a new Pico needs no button), and copy the firmware `.uf2` from the GitHub release onto the drive that appears. The board then streams over USB; see `../../bench/README.md`.

No soldering and no tools are needed. A scope is optional: every signal also streams over USB, and J1 takes ordinary scope probes or jumper wires.
