"""Cortes 2D de conferência a partir do STEP gravado (as vistas 3D estão em render_3d.py)."""
import os, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
import cadquery as cq
from OCP.STEPControl import STEPControl_Reader
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln, gp_Pnt, gp_Dir

D = os.path.dirname(os.path.abspath(__file__))
rd = STEPControl_Reader(); rd.ReadFile(os.path.join(D, "Bomba_nomeada.step")); rd.TransferRoots()
solidos = cq.Shape.cast(rd.OneShape()).Solids()
nomes = ["Succao", "Rotor", "Voluta"]
cores = {"Succao": "tab:blue", "Rotor": "tab:red", "Voluta": "tab:green"}

def corte(sol, pnt, nrm, n=80):
    sec = BRepAlgoAPI_Section(sol.wrapped, gp_Pln(gp_Pnt(*pnt), gp_Dir(*nrm)))
    sec.Build()
    edges = cq.Shape.cast(sec.Shape()).Edges()
    return [np.array([e.positionAt(t).toTuple() for t in np.linspace(0, 1, n)]) for e in edges]

fig, ax = plt.subplots(1, 3, figsize=(21, 7.5), gridspec_kw=dict(width_ratios=[1.15, 1.25, 0.9]))
# (a) corte meridional y = 0 (x > 0 passa pela lingueta, x < 0 pela seção de 180 graus)
for nm, s in zip(nomes, solidos):
    for pts in corte(s, (0, 0, 0), (0, 1, 0)):
        ax[0].plot(pts[:, 0], pts[:, 2], color=cores[nm], lw=1.1)
ax[0].set_title("Corte meridional (plano y = 0)")
ax[0].set_xlim(-200, 200); ax[0].set_ylim(-40, 360)
ax[0].annotate("lingueta", (96.5, 10.5), (130, 90), arrowprops=dict(arrowstyle="->"))
ax[0].annotate("câmara frontal", (75, 28.5), (95, 140), arrowprops=dict(arrowstyle="->"))
ax[0].annotate("câmara traseira", (55, -7.5), (40, -32), arrowprops=dict(arrowstyle="->"))
ax[0].annotate("anel de desgaste\n(fechado)", (55, 56), (-10, 120), arrowprops=dict(arrowstyle="->"))
# (b) corte em planta z = 10,5 (meio da saída do rotor)
for nm, s in zip(nomes, solidos):
    for pts in corte(s, (0, 0, 10.5), (0, 0, 1)):
        ax[1].plot(pts[:, 0], pts[:, 1], color=cores[nm], lw=0.9)
ax[1].annotate("lingueta", (96.5, 0), (125, -60), arrowprops=dict(arrowstyle="->"))
ax[1].add_patch(FancyArrowPatch((30, -20), (-20, 30), connectionstyle="arc3,rad=0.45",
                                arrowstyle="-|>", mutation_scale=18, color="k"))
ax[1].text(-150, 215, "rotação anti-horária vista de +z\n(lado da sucção), 1450 rpm", fontsize=9)
ax[1].set_title("Corte em planta (z = 10,5 mm, meio da saída do rotor)")
for nm in nomes: ax[1].plot([], [], color=cores[nm], label=nm)
ax[1].legend(loc="upper left")
# (c) seções da voluta em semiplanos phi (coordenadas r, z)
vol = solidos[2]
cm = plt.get_cmap("viridis")
angs = [30, 90, 135, 180, 225, 270, 315, 359]
for k, ph in enumerate(angs):
    a = math.radians(ph); u = (math.cos(a), math.sin(a))
    for pts in corte(vol, (0, 0, 0), (-u[1], u[0], 0), 120):
        rr = pts[:, 0] * u[0] + pts[:, 1] * u[1]
        if rr.min() < 85 or rr.max() > 260: continue          # só o lado phi, sem câmaras
        if np.any((pts[:, 0] > 92) & (pts[:, 1] > 1)): continue  # sem o bocal (x > 92, y > 0)
        ax[2].plot(rr, pts[:, 2], color=cm(k / (len(angs) - 1)), lw=1.3)
    ax[2].plot([], [], color=cm(k / (len(angs) - 1)), label=f"φ = {ph}°")
ax[2].legend(fontsize=8, loc="upper right")
ax[2].axvline(94.5, color="gray", ls=":", lw=1); ax[2].text(95.5, -18, "r3 = 94,5", fontsize=8, color="gray")
ax[2].set_title("Seções da voluta (r, z) por ângulo a partir da lingueta")
ax[2].set_xlim(85, 180); ax[2].set_ylim(-25, 85)
for a_, xl, yl in ((ax[0], "x [mm]", "z [mm]"), (ax[1], "x [mm]", "y [mm]"), (ax[2], "r [mm]", "z [mm]")):
    a_.set_xlabel(xl); a_.set_ylabel(yl); a_.set_aspect("equal"); a_.grid(alpha=.3)
fig.tight_layout(); fig.savefig(os.path.join(D, "bomba_cortes.png"), dpi=120)
print("ok")
