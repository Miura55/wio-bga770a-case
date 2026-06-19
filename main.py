#!/usr/bin/env python3
"""
WIO BG770A 3D Case Generator

Generates STL (and STEP) files for a 3D printable case for the
Seeed WIO BG770A development board.

Dimensions are taken from the official dimensional drawing (unit: mm):
  Board:          48.1 × 54.8 mm
  Mounting holes: 4×Ø3 — left offset 3.6, right offset 3.4,
                           bottom offset 2.9, vertical span 45.9
  Left-side Grove connector Y centres (from bottom): 3.9 / 14.6 / 29.0 / 41.9
  Bottom terminal connector width: 18.3

Usage:
  uv run python main.py
Output:
  output/pcb_ref.stl / .step
  output/case_bottom.stl / .step
  output/case_lid.stl / .step
"""

from build123d import (
    Align, Axis, Box, BuildPart, Cylinder, Locations, Mode, Part,
    export_stl, export_step, fillet,
)
from pathlib import Path

# ── Board dimensions (from drawing) ──────────────────────────────────────────

BOARD_W      = 48.1   # overall width
BOARD_H      = 54.8   # overall height
BOARD_T      = 1.6    # standard PCB thickness
BOARD_FILLET = 2.5    # corner radius (estimated from drawing)

# Mounting holes – 4×Ø3
HOLE_D = 3.0
HOLES  = [                              # (x from left edge, y from bottom edge)
    (3.6,             2.9),             # bottom-left
    (BOARD_W - 3.4,   2.9),             # bottom-right
    (3.6,             2.9 + 45.9),      # top-left  (y = 48.8)
    (BOARD_W - 3.4,   2.9 + 45.9),     # top-right
]

# Left-side Grove connectors (4-pin 2 mm pitch)
GROVE_Y      = [3.9, 14.6, 29.0, 41.9]  # Y centre from board bottom edge
GROVE_BODY_W = 10.0   # connector body width along board Y-axis
GROVE_H      = 5.5    # connector height above PCB top surface

# Bottom 2-pin screw terminal
TERM_W = 18.3   # width – from drawing
TERM_H = 9.0    # height above PCB surface (estimated)

# ── Case parameters ───────────────────────────────────────────────────────────

WALL      = 2.5    # wall thickness
FLOOR     = 2.0    # bottom floor thickness
GAP       = 0.3    # clearance between board edge and inner wall
LID_T     = 2.0    # lid plate thickness
LID_LIP_D = 3.0    # depth of inner locating lip on lid
BOSS_OD   = 6.0    # mounting boss outer diameter
BOSS_H    = 5.0    # boss height – PCB bottom face rests on top of boss
BOSS_ID   = 3.2    # boss through-hole for M3 self-tapping screw
TOP_CLEAR = 2.0    # air gap above tallest component

# Derived dimensions
COMP_H_MAX = max(GROVE_H, TERM_H)               # = 9.0
CI_W = BOARD_W + 2 * GAP                         # case inner width  = 48.7
CI_H = BOARD_H + 2 * GAP                         # case inner height = 55.4
CI_D = BOSS_H + BOARD_T + COMP_H_MAX + TOP_CLEAR  # case inner depth  = 17.6
CO_W = CI_W + 2 * WALL                           # case outer width  = 53.7
CO_H = CI_H + 2 * WALL                           # case outer height = 60.4
CO_D = CI_D + FLOOR                              # case outer depth  = 19.6
BOARD_Z = FLOOR + BOSS_H                         # Z of PCB bottom face = 7.0

# XY-centred, Z bottom at placement point
_MIN = (Align.CENTER, Align.CENTER, Align.MIN)


def _bc(hx: float, hy: float) -> tuple[float, float]:
    """Board-corner coords → board-centre coords (case XY origin)."""
    return hx - BOARD_W / 2, hy - BOARD_H / 2


# ── Part builders ─────────────────────────────────────────────────────────────

def make_pcb() -> Part:
    """
    Simplified PCB reference model.
    XY-centred at origin; bottom face at Z = 0.
    """
    with BuildPart() as bp:
        Box(BOARD_W, BOARD_H, BOARD_T, align=_MIN)
        fillet(bp.edges().filter_by(Axis.Z), BOARD_FILLET)
        for hx, hy in HOLES:
            cx, cy = _bc(hx, hy)
            with Locations((cx, cy, 0)):
                Cylinder(HOLE_D / 2, BOARD_T + 0.01, align=_MIN, mode=Mode.SUBTRACT)
    return bp.part


def make_case_bottom() -> Part:
    """
    Lower case half.
    XY-centred; Z = 0 at outer bottom face.
    PCB bottom face sits at Z = FLOOR + BOSS_H = 7.0 mm.

    Features:
    • Rounded outer corners (fillet radius = BOARD_FILLET + WALL)
    • Hollow interior pocket (FLOOR remains solid)
    • M3 mounting bosses at PCB hole positions
    • Through-holes for M3 self-tapping screws
    • Left-wall openings for 4× Grove connectors
    • Bottom-wall opening for the 2-pin screw terminal
    """
    with BuildPart() as bp:
        # 1 – outer shell
        Box(CO_W, CO_H, CO_D, align=_MIN)
        fillet(bp.edges().filter_by(Axis.Z), BOARD_FILLET + WALL)

        # 2 – hollow interior from FLOOR upward
        with Locations((0, 0, FLOOR)):
            Box(CI_W, CI_H, CI_D + 0.01, align=_MIN, mode=Mode.SUBTRACT)

        # 3 – mounting bosses (union inside pocket)
        for hx, hy in HOLES:
            cx, cy = _bc(hx, hy)
            with Locations((cx, cy, FLOOR)):
                Cylinder(BOSS_OD / 2, BOSS_H, align=_MIN)

        # 4 – M3 screw through-holes (floor + boss)
        for hx, hy in HOLES:
            cx, cy = _bc(hx, hy)
            with Locations((cx, cy, 0)):
                Cylinder(BOSS_ID / 2, CO_D + 0.01, align=_MIN, mode=Mode.SUBTRACT)

        # 5 – left wall: Grove connector openings
        #     Each opening spans full wall+gap depth so cables can reach the PCB edge.
        cut_x = -CO_W / 2 + (WALL + GAP) / 2
        for gy in GROVE_Y:
            cy  = gy - BOARD_H / 2                  # Y centre in case coords
            cz  = BOARD_Z + BOARD_T + GROVE_H / 2   # Z centre of opening
            with Locations((cut_x, cy, cz)):
                Box(WALL + GAP + 0.02,
                    GROVE_BODY_W + 1.0,
                    GROVE_H + 1.0,
                    mode=Mode.SUBTRACT)

        # 6 – bottom wall: screw terminal opening
        cut_y = -CO_H / 2 + (WALL + GAP) / 2
        cz    = BOARD_Z + BOARD_T + TERM_H / 2
        with Locations((0, cut_y, cz)):
            Box(TERM_W + 1.0,
                WALL + GAP + 0.02,
                TERM_H + 1.0,
                mode=Mode.SUBTRACT)

    return bp.part


def make_case_lid() -> Part:
    """
    Flat lid with an inner locating lip.
    Print face-down (plate at Z = 0, lip at Z = LID_T pointing up).
    Flip when assembling – the lip slides inside the case rim.

    M3 screw holes are at the same XY positions as the boss through-holes.
    """
    lip_w  = CI_W - 0.6        # outer lip width  (0.3 mm clearance each side)
    lip_h  = CI_H - 0.6        # outer lip height
    lip_iw = lip_w - 2 * WALL  # inner hollow width
    lip_ih = lip_h - 2 * WALL  # inner hollow height

    with BuildPart() as bp:
        # 1 – flat plate
        Box(CO_W, CO_H, LID_T, align=_MIN)
        fillet(bp.edges().filter_by(Axis.Z), BOARD_FILLET + WALL)

        # 2 – locating lip (hollow rectangular tube above the plate)
        with Locations((0, 0, LID_T)):
            Box(lip_w, lip_h, LID_LIP_D, align=_MIN)
            # hollow the lip
            Box(lip_iw, lip_ih, LID_LIP_D + 0.01, align=_MIN, mode=Mode.SUBTRACT)

        # 3 – M3 clearance holes through plate + lip base
        for hx, hy in HOLES:
            cx, cy = _bc(hx, hy)
            with Locations((cx, cy, 0)):
                Cylinder(BOSS_ID / 2, LID_T + LID_LIP_D + 0.01,
                         align=_MIN, mode=Mode.SUBTRACT)

    return bp.part


# ── Export ────────────────────────────────────────────────────────────────────

def _export(part: Part, name: str, out: Path) -> None:
    out.mkdir(exist_ok=True)
    stl  = out / f"{name}.stl"
    step = out / f"{name}.step"
    export_stl(part, str(stl))
    export_step(part, str(step))
    print(f"  {stl}")
    print(f"  {step}")


def main() -> None:
    out = Path("output")

    print("WIO BG770A Case Generator")
    print(f"  Board : {BOARD_W} × {BOARD_H} mm")
    print(f"  Case  : {CO_W:.1f} × {CO_H:.1f} × {CO_D:.1f} mm")
    print(f"  Inner : {CI_W:.1f} × {CI_H:.1f} × {CI_D:.1f} mm\n")

    print("[1/3] PCB reference model")
    _export(make_pcb(), "pcb_ref", out)

    print("[2/3] Case bottom")
    _export(make_case_bottom(), "case_bottom", out)

    print("[3/3] Case lid")
    _export(make_case_lid(), "case_lid", out)

    print(f"\nDone – files written to ./{out}/")


if __name__ == "__main__":
    main()
