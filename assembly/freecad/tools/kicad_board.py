"""Read-only access to the mechanical data of a .kicad_pcb (plain Python, no KiCad needed).

Used by check_boards.py, export_steps.sh and update_boards.py:

- `datum`: the bottom-left corner of the board outline's bounding box, in KiCad page
  coordinates (y grows downwards, so "bottom" is the largest y). Every board's grid
  origin must sit there; the STEP is exported relative to it.
- `fingerprint`: a hash of everything that changes the exported STEP (outline, stackup,
  footprint positions and sides, 3D models, drilled pads), but not of routing, zones,
  silkscreen or reference designators. If it changes, the FreeCAD board is out of date.

Anything this module cannot interpret exactly (e.g. a Bezier curve on Edge.Cuts)
raises an error instead of being guessed.
"""
import hashlib
import json
import math
import re

# name -> KiCad board, relative to the repository root. The single list of boards
# whose FreeCAD model is generated from KiCad (PL3 lives in another repository).
BOARDS = {
    "eps": "pq_eps/PQ_EPS/PQ_EPS.kicad_pcb",
    "adcs": "pq_adcs/PQ_ADCS_HBridge/PQ_ADCS.kicad_pcb",
    "ymag": "pq_ymag_board/PQ_MAGY/PQ_MagYBoard/PQ_MagYBoard.kicad_pcb",
    "obc_comms": "pq_obc_comms/pq_obc_comms/pq_obc_comms.kicad_pcb",
    "pl1": "pq_pl1/PQ_PL1/PQ_PL1.kicad_pcb",
    "topboard": "pq_topboard/PQ1_TopBoard/PQ1_TopBoard.kicad_pcb",
    "botnotsobot": "pq_botnotsobot/PQ_Botnotsobot/PQ_Botnotsobot.kicad_pcb",
    "botboard": "pq_botboard/PQ_BotBoard/PQ_BotBoard.kicad_pcb",
    "latboard": "pq_latboard/PQ_Lat_Board/PQ_Lat_Board.kicad_pcb",
}

# PL3 boards, designed in nanosatlab/pocat-rfi-5g ($RFI5G_DIR): name -> (KiCad board
# inside that repository, offset [mm]). They are exported in KiCad page coordinates
# to assembly/payloads/pl3/<name>.step and moved by `offset` to where the SolidWorks
# model had them. Not checked by check_boards.py.
EXTERNAL = {
    "RFI-5G_Interface": ("HW/payload/RFI-5G_Interface/low_freq_board.kicad_pcb", (-83, 92, 0)),
    "RFI-5G_SupportFR4": ("HW/payload/RFI-5G_SupportFR4/RFI-5G_SupportFR4/RFI-5G_SupportFR4.kicad_pcb", (-123.3, 108.4, 0)),
    "RFI-5G_RF_Top": ("HW/payload/RFI-5G_RF_Top/RFI-5G_RF_Top_v3.2/RFI-5G_RF_Top.kicad_pcb", (-120, 120, 0)),
    "RFI-5G_RF_Bottom": ("HW/payload/RFI-5G_RF_Bottom/RFI-5G_RF_Bottom/RFI-5G_RF_Bottom.kicad_pcb", (-118, 113, 0)),
}

DATUM_TOLERANCE = 0.01  # mm

_TOKEN = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')


class BoardError(Exception):
    pass


def parse(text):
    """S-expression -> nested lists of strings (quoted strings keep their quotes)."""
    stack = [[]]
    for tok in _TOKEN.findall(text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(tok)
    if len(stack) != 1 or len(stack[0]) != 1:
        raise BoardError("unbalanced parentheses")
    return stack[0][0]


def unquote(tok):
    return tok[1:-1].replace('\\"', '"').replace("\\\\", "\\") if tok.startswith('"') else tok


def children(node, key):
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == key]


def child(node, key):
    found = children(node, key)
    return found[0] if found else None


def _xy(node):
    return float(node[1]), float(node[2])


def _layers(node):
    out = []
    for key in ("layer", "layers"):
        for c in children(node, key):
            out += [unquote(t) for t in c[1:] if isinstance(t, str)]
    return out


def _arc_points(start, mid, end):
    """Points that bound a circular arc: its ends plus any axis extreme it sweeps over."""
    (x1, y1), (x2, y2), (x3, y3) = start, mid, end
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:  # degenerate (collinear) arc: a straight segment
        return [start, mid, end]
    ux = ((x1 ** 2 + y1 ** 2) * (y2 - y3) + (x2 ** 2 + y2 ** 2) * (y3 - y1) + (x3 ** 2 + y3 ** 2) * (y1 - y2)) / d
    uy = ((x1 ** 2 + y1 ** 2) * (x3 - x2) + (x2 ** 2 + y2 ** 2) * (x1 - x3) + (x3 ** 2 + y3 ** 2) * (x2 - x1)) / d
    r = math.hypot(x1 - ux, y1 - uy)
    a1, a2, a3 = (math.atan2(y - uy, x - ux) for x, y in (start, mid, end))
    ccw = lambda a, b: (b - a) % (2 * math.pi)  # noqa: E731  angle from a to b, counter-clockwise
    sweep = ccw(a1, a3)
    if ccw(a1, a2) > sweep:  # mid is not on the ccw path start->end: go the other way
        a1, sweep = a3, 2 * math.pi - sweep
    pts = [start, end]
    for k in range(4):
        a = k * math.pi / 2
        if ccw(a1, a) <= sweep:
            pts.append((ux + r * math.cos(a), uy + r * math.sin(a)))
    return pts


def _placer(at):
    """Footprint-local -> board coordinates for a footprint at (x y [angle]).

    KiCad angles are counter-clockwise on screen, with y growing downwards.
    Footprints on the back are stored already mirrored, so only rotate + translate.
    """
    if at is None:
        return lambda p: p
    x0, y0 = _xy(at)
    a = math.radians(float(at[3])) if len(at) > 3 else 0.0
    c, s = math.cos(a), math.sin(a)
    return lambda p: (x0 + p[0] * c + p[1] * s, y0 - p[0] * s + p[1] * c)


def _outline_points(item, place=lambda p: p):
    kind = item[0][3:]  # gr_line / fp_line -> line
    pt = lambda key: place(_xy(child(item, key)))  # noqa: E731
    if kind == "line":
        return [pt("start"), pt("end")]
    if kind == "rect":
        (x1, y1), (x2, y2) = _xy(child(item, "start")), _xy(child(item, "end"))
        return [place(p) for p in ((x1, y1), (x2, y1), (x2, y2), (x1, y2))]
    if kind == "circle":
        (cx, cy), (ex, ey) = pt("center"), pt("end")
        r = math.hypot(ex - cx, ey - cy)
        return [(cx - r, cy - r), (cx + r, cy + r)]
    if kind == "arc":
        return _arc_points(pt("start"), pt("mid"), pt("end"))
    if kind == "poly":
        pts = []
        for seg in child(item, "pts")[1:]:
            if seg[0] == "xy":
                pts.append(place(_xy(seg)))
            elif seg[0] == "arc":
                pts += _arc_points(*(place(_xy(child(seg, k))) for k in ("start", "mid", "end")))
            else:
                raise BoardError(f"unsupported polygon segment {seg[0]} on Edge.Cuts")
        return pts
    raise BoardError(f"unsupported {item[0]} on Edge.Cuts")


def _canon(node):
    """Compact text of a node, for hashing."""
    if isinstance(node, str):
        return node
    return "(" + " ".join(_canon(c) for c in node) + ")"


class Board:
    def __init__(self, path, text=None):
        """`text`: the file's content, if not to be read from `path`."""
        self.path = path
        if text is None:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        self.root = parse(text)
        if self.root[0] != "kicad_pcb":
            raise BoardError(f"{path}: not a kicad_pcb file")
        setup = child(self.root, "setup")
        go = child(setup, "grid_origin") if setup else None
        self.grid_origin = _xy(go) if go else None
        # (item, footprint 'at' or None): board graphics and footprint graphics on Edge.Cuts
        self.edge_items = [(c, None) for c in self.root[1:] if isinstance(c, list) and c
                           and c[0].startswith("gr_") and "Edge.Cuts" in _layers(c)]
        for fp in children(self.root, "footprint"):
            self.edge_items += [(g, child(fp, "at")) for g in fp[1:] if isinstance(g, list) and g
                                and g[0].startswith("fp_") and "Edge.Cuts" in _layers(g)]
        if not self.edge_items:
            raise BoardError(f"{path}: no board outline on Edge.Cuts")

    def outline_points(self):
        return [p for item, at in self.edge_items for p in _outline_points(item, _placer(at))]

    @property
    def outline_bbox(self):
        pts = self.outline_points()
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    @property
    def datum(self):
        xmin, _, _, ymax = self.outline_bbox
        return xmin, ymax

    def datum_error(self):
        """None if the grid origin sits on the datum, else a message."""
        dx, dy = self.datum
        if self.grid_origin is None:
            return f"no grid origin; set it to the outline's bottom-left corner ({dx:g}, {dy:g})"
        gx, gy = self.grid_origin
        if max(abs(gx - dx), abs(gy - dy)) > DATUM_TOLERANCE:
            return (f"grid origin ({gx:g}, {gy:g}) is not on the outline's bottom-left corner "
                    f"({dx:g}, {dy:g})")
        return None

    def fingerprint(self):
        general = child(self.root, "general")
        setup = child(self.root, "setup")
        data = {
            "thickness": _canon(child(general, "thickness")) if general else None,
            "stackup": _canon(child(setup, "stackup")) if setup and child(setup, "stackup") else None,
            "grid_origin": self.grid_origin,
            # footprint outline items are covered by their footprint below
            "outline": sorted(_canon([c for c in item if not (isinstance(c, list) and c and c[0] in ("uuid", "tstamp"))])
                              for item, at in self.edge_items if at is None),
            "footprints": sorted(self._footprint_key(fp) for fp in children(self.root, "footprint")),
        }
        blob = json.dumps(data, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(blob.encode()).hexdigest()[:16]

    @staticmethod
    def _footprint_key(fp):
        def strip(node, drop=("uuid", "tstamp")):
            return _canon([c for c in node if not (isinstance(c, list) and c and c[0] in drop)])
        models = [_canon(m) for m in children(fp, "model")]
        drilled = [strip(pad, ("uuid", "tstamp", "net", "pinfunction", "pintype"))
                   for pad in children(fp, "pad") if child(pad, "drill")]
        edges = [strip(g) for g in fp[1:] if isinstance(g, list) and g
                 and g[0].startswith("fp_") and "Edge.Cuts" in _layers(g)]
        return json.dumps([unquote(fp[1]), _canon(child(fp, "layer")), _canon(child(fp, "at")),
                           models, drilled, edges])
