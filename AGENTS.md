# AGENTS.md

This file provides guidance to Codex (Codex.ai/code) when working with code in this repository.

## Project Overview

3D printable case generator for the Seeed Studio WIO BG770A development board. Uses Python with build123d to parametrically generate STL and STEP files for:
- Case bottom half with mounting bosses and connector openings
- Slide lid with rail grooves and detent
- PCB reference model for fit verification

The design is based on the board's official dimensional drawing. The target board is 48.1 × 54.8 mm with four Ø3 mm mounting holes, four 4-pin/2 mm-pitch Grove connectors on the +X side, and a USB Type-C connector opening on the −Y wall.

The generated case is intended for 3D printing in PLA or PETG and uses four M3 self-tapping screws to secure the PCB. Nominal outer dimensions are 53.7 × 60.4 × 23.6 mm.

## Development Commands

```bash
# Install uv if it is not already available
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies (requires uv)
uv sync

# Generate case files (outputs to output/)
uv run python main.py
```

The project requires Python 3.13 or newer. Its primary dependency is [build123d](https://github.com/gumyr/build123d).

## Generated Files

Running `main.py` creates STL files for printing and matching STEP files for CAD editing under `output/`:

| File | Purpose |
|---|---|
| `output/case_bottom.stl` / `.step` | Case bottom that supports and secures the PCB |
| `output/case_lid.stl` / `.step` | Lid that slides into the ±X wall rails |
| `output/pcb_ref.stl` / `.step` | Simplified PCB reference for fit checks |

## Architecture

Single-file generator (`main.py`) with three main functions:
- `make_pcb()` — simplified PCB reference model with mounting holes
- `make_case_bottom()` — lower case half with mounting bosses, USB-C opening on −Y wall, rail grooves on ±X walls for sliding lid; +Y end is fully open for lid entry
- `make_case_lid()` — slide lid: flat plate fitting into rail grooves; detent dimples engage case nubs; semicircular finger notches on both ends for grip

All geometry is XY-centered at origin; Z=0 is placement surface. The case bottom places the PCB bottom face at Z = FLOOR + BOSS_H (7.0 mm).

Helper `_bc()` converts board-corner coordinates to board-center coordinates (case XY origin).

## Key Design Parameters (main.py:50, 54-67)

Dimensions that affect fit and printability:
- `GROVE_H` (10.5mm) — Grove connector height above PCB; tallest component, sets `CI_D`
- `WALL` (2.5mm) — wall thickness
- `GAP` (0.3mm) — clearance between board and case wall; adjust for printer tolerances
- `BOSS_H` (5.0mm) — mounting boss height
- `TOP_CLEAR` (2.0mm) — air gap above tallest component
- `BOSS_ID` (3.2mm) — boss through-hole for M3 self-tapping screws
- `RAIL_W` (1.2mm) — rail groove depth from inner wall face (X direction)
- `RAIL_H` (2.5mm) — rail groove height in Z
- `RAIL_LIP` (1.5mm) — wall material above groove; closes the channel top
- `SLIDE_GAP` (0.3mm) — clearance for smooth lid sliding
- `DETENT_R` (0.6mm) — radius of spherical detent nub on rail lip
- `FINGER_R` (4.0mm) — radius of semicircular finger notch on lid ends

Board dimensions (main.py:29-52) are from official drawing — do not modify unless board revision changes.

## Geometry Conventions

build123d constructs use:
- `align=_MIN` for XY-center, Z-bottom placement
- `_bc()` to convert board-corner (drawing) coords to case-center coords
- `Mode.SUBTRACT` for holes and openings
- Fillet radius = `BOARD_FILLET + WALL` for outer corners

Connector openings cut through `WALL + GAP` depth so cables reach PCB edge.

The lid is a slide-in design: width fits `CI_W + 2*RAIL_W` with `SLIDE_GAP` each side; length matches `CI_H` exactly (no pull-tab); finger notches on both ends replace a pull-tab overhang.

## Physical Design Notes

- The PCB rests on four 5 mm mounting bosses; the screw holes pass through each boss down to the floor.
- The +Y end is open so the lid can enter the rail channels.
- Spherical nubs on the underside of the rail lips engage matching lid dimples.
- Both lid ends have semicircular 4 mm-radius finger notches.
- Connector cutouts are provided for the four Grove connectors on the +X wall and USB-C on the −Y wall.

## Recommended Print Settings

| Setting | Recommendation |
|---|---|
| Layer height | 0.2 mm |
| Infill | 20% or greater |
| Supports | None required; openings are horizontal |
| `case_bottom` orientation | Outer bottom face on the print bed |
| `case_lid` orientation | Flat outer face on the print bed |

When adapting the design to a printer, adjust `GAP` and `SLIDE_GAP` first. Preserve the official board dimensions unless the hardware revision changes. After modifying geometry, regenerate both STL and STEP outputs and verify PCB, connector, rail, and detent clearances.

## License

MIT
