# circuit/rev2: no-solder Jerk board

**Why:** v1 needs soldering (Pico 2 socket strips and J1). Rev 2 is the same circuit, with every part fitted by JLC, so anyone can order an assembled board and flash it by copying one file.

**What changed from v1** (`../kicad/`, frozen with the paper at `v1.0.0`):
- **Pico 2** mounted by JLC on its castellated pads (`Module:RaspberryPi_Pico_Common_SMD`, LCSC C41407547). No sockets; the USB end stays at the board edge.
- **J1** (scope/test header): fitted by JLC as a through-hole part (C492409).
- Silkscreen and title block say "rev 2". Nothing else moved: the netlist matches v1 connection for connection.

**Checks (2027-01-02):** ERC 0 errors; DRC 0 errors and 0 unconnected (the same cosmetic silkscreen warnings as v1, plus a library-copy note on the Pico footprint); schematic parity 0 issues; 36 BOM lines, 80 placements.

**How:** regenerate as in v1, from `kicad/`: `gen_sch.py`, netlist export, `gen_pcb.py`, Freerouting, `finish_pcb.py`, `export_jlc.py`. The art (`art/art.py`) needs numpy. Order with `ORDER.md`.
