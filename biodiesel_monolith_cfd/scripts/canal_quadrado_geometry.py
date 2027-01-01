"""
Canal quadrado da peça real: um quarto da seção, por simetria (Fase 4).

  x  direção axial              [0, 29,15 mm]
  y  do centro até a parede     [0, 0,275 mm]
  z  do centro até a parede     [0, 0,275 mm]

Faces a nomear no STAR-CCM+ (Split by Angle, 89 graus):
  x = 0          Inlet
  x = 29,15 mm   Outlet
  y = 0          Simetria_y      z = 0          Simetria_z
  y = 0,275 mm   Parede_y        z = 0,275 mm   Parede_z      (as duas catalíticas)
"""
from pathlib import Path
from build123d import Align, Box, BuildPart, export_step

L, LADO = 29.15, 0.55
saida = Path(__file__).resolve().parent.parent / "geometry" / "canal_quadrado_quarto.step"
with BuildPart() as c:
    Box(L, LADO / 2, LADO / 2, align=(Align.MIN, Align.MIN, Align.MIN))
export_step(c.part, str(saida))
print(saida.name, "volume", round(c.part.volume, 5), "mm3, faces", len(c.part.faces()))
