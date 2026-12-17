"""Write the 3D model and renders of the board.

    renders/placa-topo.png, placa-baixo.png, placa-3d.png   raytraced views
    3d/carrier.step                                         STEP model (board + component bodies)

Run with plain python3 after finalize.py (it reads carrier.kicad_pcb).
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PCB = os.path.join(ROOT, "carrier.kicad_pcb")
CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"


def cli(*args):
    r = subprocess.run([CLI] + list(args), capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(r.stderr)


os.makedirs(os.path.join(ROOT, "renders"), exist_ok=True)
os.makedirs(os.path.join(ROOT, "3d"), exist_ok=True)
common = ["--quality", "high", "--background", "opaque", "--width", "2400", "--height", "1300"]
cli("pcb", "render", "--side", "top", "--zoom", "1.0", *common,
    "-o", os.path.join(ROOT, "renders", "placa-topo.png"), PCB)
cli("pcb", "render", "--side", "bottom", "--zoom", "1.0", *common,
    "-o", os.path.join(ROOT, "renders", "placa-baixo.png"), PCB)
cli("pcb", "render", "--side", "top", "--perspective", "--rotate", "-50,0,25", "--zoom", "0.9", *common,
    "-o", os.path.join(ROOT, "renders", "placa-3d.png"), PCB)
print("renders: topo, baixo, 3d")
cli("pcb", "export", "step", "--subst-models", "--no-dnp", "-o", os.path.join(ROOT, "3d", "carrier.step"), PCB)
print("step:", os.path.join(ROOT, "3d", "carrier.step"))
