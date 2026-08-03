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
    Align, Axis, Box, BuildPart, Cylinder, Locations, Mode, Part, Sphere,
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
    (3.9,             BOARD_H - 3.9),   # top-left  (y = 50.9)
    (BOARD_W - 3.9,   BOARD_H - 3.9),   # top-right (y = 50.9)
]

# Bottom USB Type-C connector
USB_W = 10.0   # width (Type-C ~9mm + clearance)
USB_H = 4.5    # height above PCB surface (Type-C ~3.5mm + clearance)

# ── Case parameters ───────────────────────────────────────────────────────────

WALL      = 2.5    # wall thickness
FLOOR     = 2.0    # bottom floor thickness
GAP       = 0.3    # clearance between board edge and inner wall
BOSS_OD     = 6.0    # mounting boss outer diameter
BOSS_H      = 5.0    # boss height – PCB bottom face rests on top of boss
BOSS_ID     = 3.2    # boss through-hole for M3 self-tapping screw
TOP_CLEAR   = 2.0    # air gap above tallest component
RAIL_W      = 1.2    # rail groove depth from inner wall face (X direction)
RAIL_H      = 3.0    # rail groove height in Z
RAIL_LIP    = 1.5    # wall material above groove — closes the channel top
SLIDE_GAP   = 0.3    # clearance for smooth lid sliding
PULL_TAB    = 8.0    # extra lid length at open end (+Y) for gripping
DETENT_R    = 1.2    # radius of spherical detent nub on rail LIP bottom
FINGER_R    = 4.0    # radius of circular through-hole on pull tab

# Derived dimensions
COMP_H_MAX = USB_H                              # = 4.5
CI_W = BOARD_W + 2 * GAP                         # case inner width  = 48.7
CI_H = BOARD_H + 2 * GAP                         # case inner height = 55.4
CI_D = BOSS_H + BOARD_T + COMP_H_MAX + TOP_CLEAR  # case inner depth  = 17.6
CO_W = CI_W + 2 * WALL                           # case outer width  = 53.7
CO_H = CI_H + 2 * WALL                           # case outer height = 60.4
CO_D = CI_D + FLOOR + RAIL_H + RAIL_LIP          # inner + floor + groove channel + lip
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
    Lower case half with slide-lid rails.
    XY-centred; Z = 0 at outer bottom face.
    PCB bottom face sits at Z = FLOOR + BOSS_H = 7.0 mm.
    +Y wall is open (slide entry); −Y wall is closed (USB opening there).
    Rail grooves run along Y on the inner face of the left (+X) and right (−X) walls.

    Features:
    • Rounded outer corners
    • Hollow interior pocket (FLOOR solid)
    • M3 mounting bosses and through-holes
    • −Y wall opening for USB Type-C connector
    • Rail groove cut into left/right inner wall at top (for sliding lid)
    • +Y wall absent (open end for slide entry)
    """
    with BuildPart() as bp:
        # 1 – outer shell (−Y wall closed, +Y wall will be opened)
        Box(CO_W, CO_H, CO_D, align=_MIN)
        fillet(bp.edges().filter_by(Axis.Z), BOARD_FILLET + WALL)

        # 2 – hollow interior from FLOOR all the way to case top.
        # LIP (Z = CO_D-RAIL_LIP ~ CO_D) exists only in the outer wall ring
        # (X = ±CI_W/2 ~ ±CO_W/2), which this CI_W-wide cut never touches.
        with Locations((0, 0, FLOOR)):
            Box(CI_W, CI_H, CO_D - FLOOR + 0.01, align=_MIN, mode=Mode.SUBTRACT)

        # 3 – slot in +Y wall at groove level — centred on the wall mid-plane
        groove_z = CO_D - RAIL_LIP - RAIL_H
        wall_mid_y = CI_H / 2 + WALL / 2
        with Locations((0, wall_mid_y, groove_z + RAIL_H / 2)):
            Box(CI_W + 2 * RAIL_W, WALL + 0.02, RAIL_H, mode=Mode.SUBTRACT)

        # 4 – mounting bosses
        for hx, hy in HOLES:
            cx, cy = _bc(hx, hy)
            with Locations((cx, cy, FLOOR)):
                Cylinder(BOSS_OD / 2, BOSS_H, align=_MIN)

        # 5 – M3 blind holes in boss tops (screw enters from above through PCB hole)
        for hx, hy in HOLES:
            cx, cy = _bc(hx, hy)
            with Locations((cx, cy, FLOOR)):
                Cylinder(BOSS_ID / 2, BOSS_H + 0.01, align=_MIN, mode=Mode.SUBTRACT)

        # 6 – −Y wall: USB Type-C opening
        cut_y = -CO_H / 2 + (WALL + GAP) / 2
        cz    = BOARD_Z + BOARD_T + USB_H / 2
        with Locations((0, cut_y, cz)):
            Box(USB_W + 1.0,
                WALL + GAP + 0.02,
                USB_H + 1.0,
                mode=Mode.SUBTRACT)

        # 7a – −Y wall slot for lid pull-tab (centred, at groove level).
        _lid_w = CI_W + 2 * RAIL_W - 2 * SLIDE_GAP
        _lid_t = RAIL_H - 2 * SLIDE_GAP
        slot_z = groove_z + RAIL_H / 2
        with Locations((0, -CO_H / 2, slot_z)):
            Box(_lid_w + SLIDE_GAP * 2, WALL + 0.02, _lid_t + SLIDE_GAP * 2,
                mode=Mode.SUBTRACT)

        # 7 – rail grooves on left (+X) and right (−X) walls.
        groove_bot_z = FLOOR + CI_D
        for sign in (+1, -1):
            groove_cx = sign * (CI_W / 2 + RAIL_W / 2)
            with Locations((groove_cx, 0, groove_bot_z + RAIL_H / 2)):
                Box(RAIL_W, CI_H, RAIL_H, mode=Mode.SUBTRACT)

        # 8 – spherical detent nubs on LIP bottom inside each rail groove.
        nub_z  = CO_D - RAIL_LIP
        nub_y  = -CI_H / 2 + DETENT_R + 2.0
        for sign in (+1, -1):
            nub_x = sign * (CI_W / 2 + RAIL_W / 2)
            with Locations((nub_x, nub_y, nub_z)):
                Sphere(DETENT_R)

    return bp.part


def make_case_lid() -> Part:
    """
    Slide lid: flat plate that slots into the enclosed channel grooves.
    The grooves are closed top and bottom, so the lid cannot shift in Z.
    Width fits groove-to-groove with SLIDE_GAP clearance each side.
    Thickness fits groove height with SLIDE_GAP clearance top and bottom.
    +Y end extends PULL_TAB beyond the case for gripping.
    """
    lid_t = RAIL_H - 2 * SLIDE_GAP               # fits groove height with gap top+bottom
    lid_w = CI_W + 2 * RAIL_W - 2 * SLIDE_GAP    # fits groove width with gap each X side
    lid_h = CO_H + PULL_TAB                       # covers full case length + pull tab

    # Lid is offset +Y by PULL_TAB/2 so:
    #   −Y end aligns with case −Y outer wall  (leading / closed end)
    #   +Y end extends PULL_TAB beyond case +Y wall (pull tab)
    lid_offset_y = PULL_TAB / 2

    with BuildPart() as bp:
        with Locations((0, lid_offset_y, 0)):
            Box(lid_w, lid_h, lid_t, align=_MIN)

        # Spherical detent dimples on top face matching case nub positions.
        dimple_x = CI_W / 2 + RAIL_W / 2
        dimple_y = -CI_H / 2 + DETENT_R + 2.0
        for sign in (+1, -1):
            with Locations((sign * dimple_x, dimple_y, lid_t)):
                Sphere(DETENT_R + SLIDE_GAP, mode=Mode.SUBTRACT)

        # Circular through-hole in the +Y pull-tab area for finger grip (closing push).
        pull_tab_centre_y = lid_offset_y + CI_H / 2 + WALL / 2 + PULL_TAB / 2
        with Locations((0, pull_tab_centre_y, 0)):
            Cylinder(FINGER_R, lid_t + 0.02, align=_MIN, mode=Mode.SUBTRACT)

        # −Y pull-tab: extends beyond the closed end for opening pull.
        # The lid body starts at lid_offset_y − lid_h/2 = −CO_H/2 (case −Y outer face),
        # so we append a tab flush with the bottom of the lid.
        neg_tab_y = -(CO_H / 2 + PULL_TAB / 2)
        with Locations((0, neg_tab_y, 0)):
            Box(lid_w, PULL_TAB, lid_t, align=_MIN)

        # Semicircular notch on the −Y end: cylinder on Z axis, centred on the
        # end face so exactly half cuts in → U-shaped scoop viewed from above.
        neg_tab_end_y = -(CO_H / 2 + PULL_TAB)
        with Locations((0, neg_tab_end_y, 0)):
            Cylinder(FINGER_R, lid_t + 0.02, align=_MIN, mode=Mode.SUBTRACT)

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
