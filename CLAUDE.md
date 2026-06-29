# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

3D printable case generator for the Seeed Studio WIO BG770A development board. Uses Python with build123d to parametrically generate STL and STEP files for:
- Case bottom half with mounting bosses and connector openings
- Lid with locating lip
- PCB reference model for fit verification

## Development Commands

```bash
# Install dependencies (requires uv)
uv sync

# Generate case files (outputs to output/)
uv run python main.py
```

## Architecture

Single-file generator (`main.py`) with three main functions:
- `make_pcb()` — simplified PCB reference model with mounting holes
- `make_case_bottom()` — lower case half with bosses, screw holes, and connector openings (Grove × 4 on left wall, screw terminal on bottom wall)
- `make_case_lid()` — flat lid with inner locating lip and screw holes

All geometry is XY-centered at origin; Z=0 is placement surface. The case bottom places the PCB bottom face at Z = FLOOR + BOSS_H (7.0 mm).

Helper `_bc()` converts board-corner coordinates to board-center coordinates (case XY origin).

## Key Design Parameters (main.py:54-64)

Dimensions that affect fit and printability:
- `WALL` (2.5mm) — wall thickness
- `GAP` (0.3mm) — clearance between board and case wall; adjust for printer tolerances
- `BOSS_H` (5.0mm) — mounting boss height
- `TOP_CLEAR` (2.0mm) — air gap above tallest component
- `BOSS_ID` (3.2mm) — boss through-hole for M3 self-tapping screws

Board dimensions (main.py:29-52) are from official drawing — do not modify unless board revision changes.

## Geometry Conventions

build123d constructs use:
- `align=_MIN` for XY-center, Z-bottom placement
- `_bc()` to convert board-corner (drawing) coords to case-center coords
- `Mode.SUBTRACT` for holes and openings
- Fillet radius = `BOARD_FILLET + WALL` for outer corners

Connector openings cut through `WALL + GAP` depth so cables reach PCB edge.
