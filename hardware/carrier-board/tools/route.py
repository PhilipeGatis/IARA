"""Route carrier.kicad_pcb with Freerouting and pour GND.

Run with KiCad's bundled Python after gen_pcb.py:

    route.py export   -> writes carrier.kicad_pro (net classes) and carrier.dsn
    (run Freerouting on carrier.dsn -> carrier.ses)
    route.py import   -> applies carrier.ses, fills GND zones, saves the board

Four copper layers: F.Cu, In1.Cu (GND plane), In2.Cu (+3V3 plane), B.Cu.
Net classes follow current, not taste: the 12 V bus carries every pump at
once (fused at 5 A in the box), each channel at most 0.75 A, the 5 V/3V3
rails a few hundred mA. Widths are for 1 oz outer copper with ~10 C rise.
"""
import json
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import circuit  # noqa: E402

W, H = circuit.BOARD_W, circuit.BOARD_H
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "carrier")
PCB, PRO, DSN, SES = BASE + ".kicad_pcb", BASE + ".kicad_pro", BASE + ".dsn", BASE + ".ses"

CLASSES = [
    # name, track mm, clearance mm, via dia, via drill, patterns
    ("Default", 0.25, 0.2, 0.6, 0.3, []),
    # the mains side is routed wide with generous spacing; the 6 mm to everything
    # else comes from carrier.kicad_dru and the keep-out band in add_keepouts()
    ("Mains", 1.0, 2.0, 1.0, 0.5, ["AC_L_IN", "AC_L", "AC_N", "AC_SW", "AC_OUT", "PE"]),
    # IRM-30-12 output to the pump switch: up to 5 A over ~120 mm
    ("Trunk12V", 2.0, 0.25, 1.0, 0.5, ["+12V"]),
    ("Bus12V", 1.0, 0.25, 0.9, 0.5, ["+12V_SW", "+12V_PUMP"]),
    ("Pump", 0.8, 0.25, 0.8, 0.4, ["CH*_POS", "CH*_NEG", "REED_A"]),
    ("Bridge", 0.5, 0.2, 0.8, 0.4, ["CH9_VM", "CH9_OUT1", "CH9_OUT2", "CH9_A"]),
    ("Supply", 0.6, 0.2, 0.7, 0.35, ["+5V", "SW5", "SW3", "+3V3", "GND"]),
]


def write_project():
    classes = []
    for name, tw, cl, vd, vdr, _ in CLASSES:
        classes.append({
            "name": name, "track_width": tw, "clearance": cl,
            "via_diameter": vd, "via_drill": vdr,
            "microvia_diameter": 0.3, "microvia_drill": 0.1,
            "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
            "wire_width": 6, "bus_width": 12, "line_style": 0, "priority": 2147483647 if name == "Default" else 0,
            "schematic_color": "rgba(0, 0, 0, 0.000)", "pcb_color": "rgba(0, 0, 0, 0.000)",
        })
    # schematic label nets are named "/NAME"; accept both spellings
    patterns = [{"netclass": name, "pattern": pre + p} for name, *_, pats in CLASSES
                for p in pats for pre in ("", "/")]
    pro = {
        "board": {"design_settings": {"rules": {
            # JLCPCB standard 2-layer capabilities, with margin
            "min_clearance": 0.15, "min_track_width": 0.127, "min_via_diameter": 0.5,
            "min_through_hole_diameter": 0.2, "min_copper_edge_clearance": 0.3,
            "min_hole_to_hole": 0.3, "min_hole_clearance": 0.25}}},
        "meta": {"filename": "carrier.kicad_pro", "version": 3},
        "net_settings": {"classes": classes, "meta": {"version": 4}, "netclass_patterns": patterns},
    }
    with open(PRO, "w") as f:
        json.dump(pro, f, indent=2)
    with open(BASE + ".kicad_dru", "w") as f:
        f.write("""(version 1)
# Primary (mains) copper keeps 6 mm from every secondary net: reinforced
# insulation between the IRM-30-12 AC pins and anything on the low-voltage side.
(rule "mains-to-secondary"
  (condition "A.NetClass == 'Mains' && B.NetClass != 'Mains'")
  (constraint clearance (min 6mm)))
""")


def add_gnd_zones(board, layers=None):
    """Caller must start from a board without GND zones (finalize.py strips them).
    The board has four copper layers: In1.Cu is the solid GND plane, In2.Cu the +3V3 plane."""
    gnd = board.FindNet("/GND") or board.FindNet("GND")
    v33 = board.FindNet("/+3V3") or board.FindNet("+3V3")
    have = {z.GetLayer() for z in board.Zones() if not z.GetIsRuleArea()}
    for layer in (layers or (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)):
        if layer in have:
            continue
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(v33 if layer == pcbnew.In2_Cu else gnd)
        z.SetLocalClearance(pcbnew.FromMM(0.3))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(pcbnew.FromMM(0.4))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.5))
        o = z.Outline()
        o.NewOutline()
        for x, y in ((0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5)):
            o.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
        board.Add(z)
    add_keepouts(board)


def rule_area(board, rect, tracks, vias, fills, name=""):
    x0, y0, x1, y1 = rect
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName(name)
    z.SetDoNotAllowTracks(tracks)
    z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetDoNotAllowZoneFills(fills)
    ls = pcbnew.LSET()
    for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        ls.AddLayer(layer)
    z.SetLayerSet(ls)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        o.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    board.Add(z)


def add_keepouts(board):
    """No GND pour inside the mains region, and a 6 mm band around it where
    nothing of the secondary side may put a track, via or pour."""
    if any(z.GetZoneName().startswith("mains-") for z in board.Zones()):
        return
    px0, py0, px1, py1 = circuit.PRIMARY
    h = circuit.HALO
    rule_area(board, circuit.PRIMARY, False, False, True, "mains-region")
    rule_area(board, (px0 - h, py0 - h, px0, py1), True, True, True, "mains-halo-left")
    rule_area(board, (px0, py0 - h, px1, py0), True, True, True, "mains-halo-top")


def edge_keepout(board):
    """A 0.9 mm no-track/no-via frame along the outline. Freerouting does not
    see KiCad's copper-to-edge rule, and once put a via 0.2 mm from the edge.
    finalize.py strips it with the other zones; pours keep their own margin."""
    w = 0.9
    for x0, y0, x1, y1 in ((0, 0, W, w), (0, H - w, W, H), (0, 0, w, H), (W - w, 0, W, H)):
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetDoNotAllowZoneFills(False)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        ls.AddLayer(pcbnew.B_Cu)
        z.SetLayerSet(ls)
        o = z.Outline()
        o.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            o.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
        board.Add(z)


def export():
    write_project()
    # GND goes to the solid In1.Cu plane through vias; the outer pours come after.
    import finalize  # zones go as text: Remove() then Add() crashes pcbnew 10
    finalize.strip_zones()
    board = pcbnew.LoadBoard(PCB)
    edge_keepout(board)
    # no mains keep-outs here: Freerouting throws NullPointerExceptions on connections whose pads
    # sit next to rule areas; add_gnd_zones() adds them after routing and the DRC checks the result
    add_gnd_zones(board, (pcbnew.In1_Cu, pcbnew.In2_Cu))   # the planes Freerouting drops GND / 3V3 pads onto
    if "--keep-tracks" not in sys.argv:
        for t in list(board.GetTracks()):
            board.Remove(t)
    pcbnew.SaveBoard(PCB, board)
    board = pcbnew.LoadBoard(PCB)  # reload so the project net classes apply
    ok = pcbnew.ExportSpecctraDSN(board, DSN)
    print("dsn", ok, DSN)


def text(board, s, x, y, size=1.0, layer=None):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    t.SetLayer(layer if layer is not None else pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
    t.SetTextThickness(pcbnew.FromMM(size * 0.15))
    board.Add(t)


def add_labels(board):
    """Silkscreen names next to every connector, from the footprint values."""
    items = [(fp.GetValue(), fp.GetBoundingBox(False), fp) for fp in board.GetFootprints()]
    for t in [d for d in board.GetDrawings() if d.GetClass() == "PCB_TEXT"]:
        board.Remove(t)
    for v, bb, fp in items:
        cx, top, bot = pcbnew.ToMM(bb.GetCenter().x), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetBottom())
        if v.startswith("CH9 "):                     # top-edge terminal: label below it
            text(board, "CH9", 11.5, 3.2, 1.0)
            text(board, "PONTE H", 11.5, 5.0, 0.8)
        elif v.startswith("CH") and " " in v:          # channel terminals: "CH1 FERT1"
            n, name = v.split(" ", 1)
            text(board, n, cx, top - 3.2, 1.0)
            text(board, name, cx, top - 1.6, 0.8)
        elif v == "REED":
            text(board, v, cx, top - 1.6, 1.0)
        elif v in ("AC IN", "AC OUT"):
            # pole letters just above the terminal pads (T = terra, N = neutro, F = fase)
            letters = ("F", "N", "T") if v == "AC IN" else ("T", "N", "F")
            for pad in fp.Pads():
                text(board, letters[int(pad.GetNumber()) - 1], pcbnew.ToMM(pad.GetPosition().x), 89.6, 0.9)
            text(board, "ENTRADA AC" if v == "AC IN" else "SAIDA CANISTER", cx if v == "AC IN" else 156.5, 88.2, 0.8)
        elif v == "USB-C":
            text(board, "USB-C", cx, top - 1.6, 0.9)
        elif v in ("TFT 2.8 ILI9341", "BOTAO", "I2C EXP"):
            text(board, v.split(" ")[0], cx, top - 0.9, 0.8)
        elif v in ("ULTRASSOM A02", "BOIA"):
            text(board, v.split(" ")[0], cx, bot + 1.0, 0.8)
        elif v == "CR2032":
            cy = pcbnew.ToMM(bb.GetCenter().y)
            text(board, "CR2032 (+ para cima)", cx, cy + 5.0, 0.8)
    text(board, "IARA carrier v0.4", 60.0, 62.0, 1.0)
    px0, py0, px1, py1 = circuit.PRIMARY
    text(board, "ALTA TENSAO - 127/220 V AC", (px0 + px1) / 2, py0 - 2.0, 1.0)


def route_mains(board):
    """Hand-route the mains nets (Freerouting never closes them): wide tracks on
    F.Cu, laid out by gen_pcb.py so L and N never cross."""
    ac = ("AC_L_IN", "AC_L", "AC_N", "AC_SW", "AC_OUT", "PE")
    for t in list(board.GetTracks()):
        if t.GetNetname().lstrip("/") in ac:
            board.Remove(t)
    pads = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            pads[(fp.GetValue(), pad.GetNumber())] = (pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y))
    def seg(net, a, b, width=1.2, layer=pcbnew.F_Cu):
        ni = board.FindNet("/" + net) or board.FindNet(net)
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
        t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(b[0]), pcbnew.FromMM(b[1])))
        t.SetWidth(pcbnew.FromMM(width))
        t.SetLayer(layer)
        t.SetNet(ni)
        board.Add(t)
    def path(net, *pts):
        for a, b in zip(pts, pts[1:]):
            seg(net, a, b)
    j1, j2, j3 = pads[("AC IN", "1")], pads[("AC IN", "2")], pads[("AC IN", "3")]
    f1, f2 = pads[("T3.15A 250V", "1")], pads[("T3.15A 250V", "2")]
    v1, v2 = pads[("14D471K", "1")], pads[("14D471K", "2")]
    p1, p2 = pads[("IRM-30-12", "1")], pads[("IRM-30-12", "2")]
    k3, k4 = pads[("G3MB-202P DC5", "3")], pads[("G3MB-202P DC5", "4")]
    g1, g2 = pads[("T2A 250V", "1")], pads[("T2A 250V", "2")]
    o1, o2, o3 = pads[("AC OUT", "1")], pads[("AC OUT", "2")], pads[("AC OUT", "3")]
    path("AC_L_IN", j1, f1)
    path("AC_L", f2, v1, p1)
    nx = v2[0]
    ny = j2[1] - 5.0
    path("AC_N", j2, (j2[0], ny), (nx, ny), v2, (nx, p2[1]), p2)
    path("AC_N", (nx, ny), (o2[0], ny), o2)              # neutral tap to the AC OUT terminal
    bx = f2[0] - 13.5                                     # B.Cu: fused L to the SSR, under the neutral column
    for a, b in ((f2, (bx, f2[1])), ((bx, f2[1]), (bx, k4[1])), ((bx, k4[1]), k4)):
        seg("AC_L", a, b, layer=pcbnew.B_Cu)
    path("AC_SW", k3, g1)
    path("AC_OUT", g2, o3)
    path("PE", j3, o1)


def do_import():
    board = pcbnew.LoadBoard(PCB)
    ok = pcbnew.ImportSpecctraSES(board, SES)
    route_mains(board)
    add_gnd_zones(board)
    add_labels(board)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    print("ses", ok, "tracks", len(board.GetTracks()))


if __name__ == "__main__":
    {"export": export, "import": do_import}[sys.argv[1]]()
