"""Exact line drawings of voxel parts.

Orthographic views: visible lines are depth discontinuities; hidden lines are the
3D feature edges of the solid that project onto the sheet but are not visible.
Pictorial view: shaded isometric, faces painted back to front.

Everything is drawn as SVG (vector, deterministic) and rasterised with cairosvg.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import cairosvg
import numpy as np

from . import voxel

INK = "#111111"
HIDDEN = "#555555"

# ---------------------------------------------------------------- orthographic geometry

def feature_edges_3d(cells: Iterable[voxel.Cell]) -> list[tuple[tuple[int, int, int], int]]:
    """Unit edges of the solid's boundary where the surface bends.

    Returns (start lattice point, axis). The four cells around an edge decide it:
    one or three filled = convex/concave edge; two diagonal = edge; two face-adjacent = flat.
    """
    cells = set(cells)
    if not cells:
        return []
    edges = []
    xs = [c[0] for c in cells]
    ys = [c[1] for c in cells]
    zs = [c[2] for c in cells]
    lo = (min(xs), min(ys), min(zs))
    hi = (max(xs) + 1, max(ys) + 1, max(zs) + 1)
    for axis in range(3):
        b, c = [a for a in range(3) if a != axis]
        rng_ = [range(lo[i], hi[i] + (0 if i == axis else 1)) for i in range(3)]
        for p in np.ndindex(*(len(r) for r in rng_)):
            pt = [rng_[i][p[i]] for i in range(3)]
            occ = []
            for db in (-1, 0):
                for dc in (-1, 0):
                    q = list(pt)
                    q[b] += db
                    q[c] += dc
                    occ.append(tuple(q) in cells)
            n = sum(occ)
            if n in (1, 3):
                edges.append((tuple(pt), axis))
            elif n == 2:
                # occ order: (b-1,c-1),(b-1,c),(b,c-1),(b,c); diagonal pairs are 0&3 or 1&2
                if (occ[0] and occ[3]) or (occ[1] and occ[2]):
                    edges.append((tuple(pt), axis))
    return edges


def view_lines(cells: Iterable[voxel.Cell], view: str) -> tuple[frozenset, frozenset]:
    """(visible, hidden) unit segments of an orthographic view, in sheet units.

    Segment keys follow voxel.visible_edges: ("v", u, v0) or ("h", u0, v).
    """
    cells = voxel.normalize(cells)
    visible = voxel.visible_edges(cells, view)
    u, v, d, _s = voxel.VIEWS[view]
    projected = set()
    for pt, axis in feature_edges_3d(cells):
        if axis == d:
            continue  # seen end-on: a point
        if axis == u:
            projected.add(("h", pt[u], pt[v]))
        else:
            projected.add(("v", pt[u], pt[v]))
    hidden = frozenset(projected - visible)
    return visible, hidden


def view_bounds(cells, view):
    u, v, _d, _s = voxel.VIEWS[view]
    us = [c[u] for c in cells]
    vs = [c[v] for c in cells]
    return min(us), min(vs), max(us) + 1, max(vs) + 1

# ---------------------------------------------------------------- SVG helpers

@dataclass
class Canvas:
    width: float
    height: float
    parts: list

    def __init__(self, width, height):
        self.width, self.height, self.parts = width, height, []

    def add(self, s: str):
        self.parts.append(s)

    def text(self, x, y, s, size=14, anchor="middle", weight="normal", fill=INK):
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="Liberation Sans, DejaVu Sans, Arial, sans-serif" '
                 f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{fill}">{s}</text>')

    def svg(self) -> str:
        body = "\n".join(self.parts)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width:.0f}" height="{self.height:.0f}" '
                f'viewBox="0 0 {self.width:.0f} {self.height:.0f}">'
                f'<rect width="100%" height="100%" fill="white"/>{body}</svg>')

    def png(self, path: str, scale: float = 1.0):
        cairosvg.svg2png(bytestring=self.svg().encode(), write_to=path, scale=scale)


def draw_view(cv: Canvas, cells, view: str, ox: float, oy: float, unit: float,
              hidden_lines: bool = True, line_w: float = 2.2):
    """Draw a view with its sheet origin (u=0,v=0 of the part's bounds) at (ox, oy) bottom-left."""
    visible, hidden = view_lines(cells, view)

    def seg(key):
        kind, a, b = key
        if kind == "v":
            return (ox + a * unit, oy - b * unit, ox + a * unit, oy - (b + 1) * unit)
        return (ox + a * unit, oy - b * unit, ox + (a + 1) * unit, oy - b * unit)

    if hidden_lines:
        for k in sorted(hidden):
            x1, y1, x2, y2 = seg(k)
            cv.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{HIDDEN}" '
                   f'stroke-width="{line_w * 0.7:.2f}" stroke-dasharray="{unit * 0.18:.1f},{unit * 0.12:.1f}"/>')
    for k in sorted(visible):
        x1, y1, x2, y2 = seg(k)
        cv.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{INK}" '
               f'stroke-width="{line_w:.2f}" stroke-linecap="square"/>')


def projection_symbol(cv: Canvas, x: float, y: float, first_angle: bool, s: float = 14):
    """ISO 128 projection symbol: truncated cone side view + end view (two circles)."""
    cone = (f'<polygon points="{x:.1f},{y - s * 0.35:.1f} {x + s * 1.4:.1f},{y - s * 0.7:.1f} '
            f'{x + s * 1.4:.1f},{y + s * 0.7:.1f} {x:.1f},{y + s * 0.35:.1f}" fill="none" stroke="{INK}" stroke-width="1.4"/>')
    cx = x + s * 2.6 if not first_angle else x - s * 1.2
    circles = (f'<circle cx="{cx:.1f}" cy="{y:.1f}" r="{s * 0.7:.1f}" fill="none" stroke="{INK}" stroke-width="1.4"/>'
               f'<circle cx="{cx:.1f}" cy="{y:.1f}" r="{s * 0.35:.1f}" fill="none" stroke="{INK}" stroke-width="1.4"/>')
    cv.add(cone + circles)


def three_view_sheet(cells, unit: float = 30, convention: str = "third", hidden_lines: bool = True,
                     labels: bool = True, title: str | None = None, cut: tuple | None = None) -> Canvas:
    """A standard three-view drawing (front, top, right) with aligned views and one scale."""
    cells = voxel.normalize(cells)
    X, Y, Z = voxel.dims(cells)
    gap = 1.6 * unit
    margin = 1.2 * unit
    top_h = 0.0 if title is None else 34
    W = margin * 2 + X * unit + gap + Y * unit
    H = margin * 2 + Z * unit + gap + Y * unit + top_h + 40
    cv = Canvas(W, H)
    if title:
        cv.text(margin, 26, title, size=16, anchor="start", weight="bold")
    third = convention == "third"
    if third:
        front_x = margin
        right_x = margin + X * unit + gap
        top_y_base = margin + top_h + Y * unit          # top view bottom edge
        front_base = top_y_base + gap + Z * unit         # front view bottom edge
        draw_view(cv, cells, "top", front_x, top_y_base, unit, hidden_lines)
        draw_view(cv, cells, "front", front_x, front_base, unit, hidden_lines)
        draw_view(cv, cells, "right", right_x, front_base, unit, hidden_lines)
        pos = {"top": (front_x + X * unit / 2, top_y_base - Y * unit - 8),
               "front": (front_x + X * unit / 2, front_base + 20),
               "right": (right_x + Y * unit / 2, front_base + 20)}
    else:
        # first angle: top view below front, right-side view drawn on the LEFT of front
        right_x = margin
        front_x = margin + Y * unit + gap
        front_base = margin + top_h + Z * unit
        top_y_base = front_base + gap + Y * unit
        draw_view(cv, cells, "front", front_x, front_base, unit, hidden_lines)
        draw_view(cv, cells, "right", right_x, front_base, unit, hidden_lines)
        # The views are identical in both systems; only their placement changes
        # (plan below the front view, right-side view on the left).
        draw_view(cv, cells, "top", front_x, top_y_base, unit, hidden_lines)
        pos = {"top": (front_x + X * unit / 2, top_y_base + 20),
               "front": (front_x + X * unit / 2, margin + top_h - 8),
               "right": (right_x + Y * unit / 2, margin + top_h - 8)}
        cv.width = margin * 2 + Y * unit + gap + X * unit
    if cut is not None and third:
        _cutting_plane(cv, cut, front_x, front_base, top_y_base, X, Y, unit)
    if labels:
        names = {"front": "FRONT", "top": "TOP", "right": "RIGHT SIDE"}
        for k, (x, y) in pos.items():
            cv.text(x, y, names[k], size=12, fill="#333333")
    projection_symbol(cv, cv.width - 3.2 * 14 - (0 if third else -1.2 * 14), cv.height - 22, first_angle=not third)
    cv.text(18, cv.height - 16, "FIRST-ANGLE PROJECTION" if not third else "THIRD-ANGLE PROJECTION",
            size=11, anchor="start", fill="#333333")
    return cv


# ---------------------------------------------------------------- isometric pictorial

ISO_DIR = (1.0, -1.0, 1.0)  # from the part towards the viewer: sees -y (front), +x (right), +z (top)
SHADE = {(0, 0, 1): "#f4f4f4", (0, -1, 0): "#cfcfcf", (1, 0, 0): "#a9a9a9",
         (0, 0, -1): "#8a8a8a", (0, 1, 0): "#bdbdbd", (-1, 0, 0): "#e0e0e0"}


def _iso_basis(view_dir=ISO_DIR):
    d = np.array(view_dir, dtype=float)
    d /= np.linalg.norm(d)
    f = -d
    up = np.array([0.0, 0.0, 1.0])
    right = np.cross(f, up)
    right /= np.linalg.norm(right)
    upv = np.cross(right, f)
    return d, right, upv


def _face_quad(c, n):
    c = np.array(c, dtype=float)
    n = np.array(n)
    axis = int(np.nonzero(n)[0][0])
    base = c.copy()
    if n[axis] > 0:
        base[axis] += 1
    o = [a for a in range(3) if a != axis]
    pts = []
    for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
        p = base.copy()
        p[o[0]] += du
        p[o[1]] += dv
        pts.append(p)
    return pts


def iso_picture(cv: Canvas, cells, cx: float, cy: float, unit: float, view_dir=ISO_DIR,
                line_w: float = 1.6, label: str | None = None, shaded: bool = True):
    """Draw a shaded isometric of the part centred at (cx, cy)."""
    cells = set(voxel.normalize(cells))
    d, right, upv = _iso_basis(view_dir)
    faces = []
    for c in cells:
        for n in voxel.NEIGHBOURS:
            if np.dot(n, d) <= 0 or tuple(np.add(c, n)) in cells:
                continue
            quad = _face_quad(c, n)
            depth = float(np.dot(np.mean(quad, axis=0), d))
            faces.append((depth, n, quad))
    faces.sort(key=lambda t: t[0])
    allpts = np.array([p for _, _, q in faces for p in q])
    sx = allpts @ right
    sy = allpts @ upv
    mx, my = (sx.min() + sx.max()) / 2, (sy.min() + sy.max()) / 2
    for _depth, n, quad in faces:
        pts = " ".join(f"{cx + (p @ right - mx) * unit:.1f},{cy - (p @ upv - my) * unit:.1f}" for p in quad)
        fill = SHADE[tuple(n)] if shaded else "#ffffff"
        cv.add(f'<polygon points="{pts}" fill="{fill}" stroke="{INK}" stroke-width="{line_w}" '
               f'stroke-linejoin="round"/>')
    if label:
        cv.text(cx, cy + (sy.max() - sy.min()) * unit / 2 + 28, label, size=18, weight="bold")
    return (sx.max() - sx.min()) * unit, (sy.max() - sy.min()) * unit


def iso_extent(cells, unit, view_dir=ISO_DIR):
    cells = voxel.normalize(cells)
    _d, right, upv = _iso_basis(view_dir)
    pts = []
    for c in cells:
        for corner in np.ndindex(2, 2, 2):
            pts.append(np.add(c, corner))
    pts = np.array(pts, dtype=float)
    return (np.ptp(pts @ right)) * unit, (np.ptp(pts @ upv)) * unit


def _arrow(cv, x, y, dx, dy, s=10):
    """Filled arrowhead at (x, y) pointing along (dx, dy)."""
    import math
    a = math.atan2(dy, dx)
    p1 = (x - s * math.cos(a - 0.45), y - s * math.sin(a - 0.45))
    p2 = (x - s * math.cos(a + 0.45), y - s * math.sin(a + 0.45))
    cv.add(f'<polygon points="{x:.1f},{y:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="{INK}"/>')


def _cutting_plane(cv, cut, front_x, front_base, top_y_base, X, Y, unit):
    """ISO cutting-plane line (thin chain, thick ends) with view arrows and letters A.

    ("z", k): horizontal cut at height k+0.5 drawn on the FRONT view, viewed from above.
    ("x", k): vertical cut at x = k+0.5 drawn on the TOP view, viewed from the right (toward -x).
    """
    axis, k = cut
    dash = f'stroke="{INK}" stroke-width="1.3" stroke-dasharray="{unit * 0.5:.0f},{unit * 0.12:.0f},{unit * 0.08:.0f},{unit * 0.12:.0f}"'
    ext = 0.7 * unit
    if axis == "z":
        y = front_base - (k + 0.5) * unit
        x1, x2 = front_x - ext, front_x + X * unit + ext
        cv.add(f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" {dash}/>')
        for x in (x1, x2):
            cv.add(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x:.1f}" y2="{y + 18:.1f}" stroke="{INK}" stroke-width="2"/>')
            _arrow(cv, x, y + 22, 0, 1)
            cv.text(x, y - 6, "A", size=14, weight="bold")
    else:
        x = front_x + (k + 0.5) * unit
        y1, y2 = top_y_base + ext, top_y_base - Y * unit - ext
        cv.add(f'<line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" {dash}/>')
        for y in (y1, y2):
            cv.add(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x - 18:.1f}" y2="{y:.1f}" stroke="{INK}" stroke-width="2"/>')
            _arrow(cv, x - 22, y, -1, 0)
            cv.text(x + 12, y + 5, "A", size=14, weight="bold", anchor="start")


def section_shape(cv, cells2d, ox, oy, unit, label=None):
    """A hatched 2D section (set of (u, v) cells), bottom-left at (ox, oy)."""
    cells2d = set(cells2d)
    pid = f"h{abs(hash(frozenset(cells2d))) % 10**8}"
    cv.add(f'<defs><pattern id="{pid}" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
           f'<line x1="0" y1="0" x2="0" y2="8" stroke="{INK}" stroke-width="1.4"/></pattern></defs>')
    for (u, v) in cells2d:
        cv.add(f'<rect x="{ox + u * unit:.1f}" y="{oy - (v + 1) * unit:.1f}" width="{unit:.1f}" height="{unit:.1f}" '
               f'fill="url(#{pid})" stroke="none"/>')
    for (u, v) in cells2d:  # outline only where the region ends
        for du, dv, x1, y1, x2, y2 in ((-1, 0, 0, 0, 0, 1), (1, 0, 1, 0, 1, 1), (0, -1, 0, 0, 1, 0), (0, 1, 0, 1, 1, 1)):
            if (u + du, v + dv) not in cells2d:
                cv.add(f'<line x1="{ox + (u + x1) * unit:.1f}" y1="{oy - (v + y1) * unit:.1f}" '
                       f'x2="{ox + (u + x2) * unit:.1f}" y2="{oy - (v + y2) * unit:.1f}" stroke="{INK}" stroke-width="2.2" stroke-linecap="square"/>')
    if label:
        w = (max(u for u, _ in cells2d) + 1) * unit
        cv.text(ox + w / 2, oy + 28, label, size=18, weight="bold")
