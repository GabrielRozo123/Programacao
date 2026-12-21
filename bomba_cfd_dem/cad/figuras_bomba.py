"""Figuras de conferência da bomba a partir do STEP gravado (cortes) e do STL (vista 3D)."""
import os, re, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import cadquery as cq
from OCP.STEPControl import STEPControl_Reader
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln, gp_Pnt, gp_Dir

D = os.path.dirname(os.path.abspath(__file__))
rd = STEPControl_Reader(); rd.ReadFile(os.path.join(D, "Bomba_nomeada.step")); rd.TransferRoots()
solidos = cq.Shape.cast(rd.OneShape()).Solids()
nomes = ["Succao", "Rotor", "Voluta"]
cores = {"Succao": "tab:blue", "Rotor": "tab:red", "Voluta": "tab:green"}

def corte(sol, pnt, nrm):
    sec = BRepAlgoAPI_Section(sol.wrapped, gp_Pln(gp_Pnt(*pnt), gp_Dir(*nrm)))
    sec.Build()
    edges = cq.Shape.cast(sec.Shape()).Edges()
    return [np.array([e.positionAt(t).toTuple() for t in np.linspace(0, 1, 60)]) for e in edges]

fig, ax = plt.subplots(1, 2, figsize=(15, 7.5))
# (a) corte meridional y = 0
for nm, s in zip(nomes, solidos):
    for pts in corte(s, (0, 0, 0), (0, 1, 0)):
        ax[0].plot(pts[:, 0], pts[:, 2], color=cores[nm], lw=1.2)
ax[0].set_title("Corte meridional (plano y = 0)")
ax[0].set_xlabel("x [mm]"); ax[0].set_ylabel("z [mm]"); ax[0].set_aspect("equal"); ax[0].grid(alpha=.3)
# (b) corte em planta z = 10,5 (meio da saída do rotor)
for nm, s in zip(nomes, solidos):
    for pts in corte(s, (0, 0, 10.5), (0, 0, 1)):
        ax[1].plot(pts[:, 0], pts[:, 1], color=cores[nm], lw=1.0)
ax[1].annotate("lingueta", (97.5, 0), (125, -60), arrowprops=dict(arrowstyle="->"))
from matplotlib.patches import FancyArrowPatch
ax[1].add_patch(FancyArrowPatch((30, -20), (-20, 30), connectionstyle="arc3,rad=0.45",
                                arrowstyle="-|>", mutation_scale=18, color="k"))
ax[1].text(-145, 180, "rotação anti-horária vista de +z\n(lado da sucção), 1450 rpm", fontsize=9)
ax[1].set_title("Corte em planta (z = 10,5 mm, meio da saída do rotor)")
ax[1].set_xlabel("x [mm]"); ax[1].set_ylabel("y [mm]"); ax[1].set_aspect("equal"); ax[1].grid(alpha=.3)
for nm in nomes: ax[1].plot([], [], color=cores[nm], label=nm)
ax[1].legend(loc="upper left")
fig.tight_layout(); fig.savefig(os.path.join(D, "bomba_cortes.png"), dpi=130)

# (c) vista 3D a partir do STL nomeado (um 'solid' por corpo_nome)
tri = {}
nome = None
with open(os.path.join(D, "Bomba_nomeada.stl")) as fo:
    buf = []
    for ln in fo:
        ln = ln.strip()
        if ln.startswith("solid "): nome = ln[6:]; tri[nome] = []
        elif ln.startswith("vertex"):
            buf.append([float(v) for v in ln.split()[1:]])
            if len(buf) == 3: tri[nome].append(buf); buf = []
paleta = plt.get_cmap("tab20")
fig = plt.figure(figsize=(11, 9)); ax3 = fig.add_subplot(projection="3d")
ocultar = {"Succao_tubo_succao", "Succao_entrada", "Voluta_voluta", "Voluta_bocal", "Voluta_tubo_saida",
           "Voluta_saida", "Rotor_disco", "Voluta_if_voluta", "Rotor_if_voluta", "Rotor_if_succao",
           "Succao_if_succao", "Voluta_aro"}
for k, (nm, ts) in enumerate(sorted(tri.items())):
    if nm in ocultar: continue
    pc = Poly3DCollection(np.array(ts), alpha=0.9, facecolor=paleta(k % 20), edgecolor="none")
    ax3.add_collection3d(pc); ax3.plot([], [], color=paleta(k % 20), lw=6, label=nm)
# contorno transparente da voluta e dos tubos
for nm in ("Voluta_voluta", "Voluta_bocal", "Voluta_tubo_saida", "Succao_tubo_succao"):
    pc = Poly3DCollection(np.array(tri[nm]), alpha=0.08, facecolor="gray", edgecolor="none")
    ax3.add_collection3d(pc)
ax3.set_xlim(-200, 200); ax3.set_ylim(-200, 400); ax3.set_zlim(-100, 360)
ax3.set_box_aspect((400, 600, 460)); ax3.view_init(28, -55)
ax3.set_title("Rotor (pás e cubo), porca e lingueta; voluta e tubos em cinza")
ax3.legend(loc="upper left", fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(D, "bomba_3d.png"), dpi=120)
print("ok")
