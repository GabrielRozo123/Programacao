"""
curva_Tad_Z.py
Curva de referência T_ad(Z) a 60 bar (equilíbrio, Burke 2012): LOX a 85 K com entalpia real
(afastamento CoolProp de -216 kJ/kg) e GH2 a 287 K. Serve para sobrepor ao gráfico de dispersão
T × Mixture Fraction da CFD (cada célula é um ponto; nenhum ponto deveria ficar acima da curva).
Grava Tad_equilibrio_Z.csv (Z, T_ad em K).
"""
from pathlib import Path
import numpy as np
import cantera as ct

AQUI = Path(__file__).parent
DEP_LOX = -215909.0                      # J/kg, h_real - h_ideal do O2 a 85 K e 60 bar (CoolProp)
g = ct.Solution(str(AQUI / "burke2012_H2O2.yaml"))
g.TPY = 85, 6e6, "O2:1"
hO = g.enthalpy_mass + DEP_LOX
g.TPY = 287, 6e6, "H2:1"
hF = g.enthalpy_mass
linhas = []
for Z in np.r_[np.linspace(0, 0.2, 81)[1:], np.linspace(0.2, 1, 81)[1:-1]]:
    # o estado congelado de Z pequeno fica abaixo de 60 K; partir do equilíbrio a 2000 K evita isso
    g.TPY = 2000, 6e6, {"H2": Z, "O2": 1 - Z}
    g.equilibrate("TP")
    g.HP = Z * hF + (1 - Z) * hO, 6e6
    g.equilibrate("HP")
    linhas.append((Z, g.T))
linhas = [(0.0, 85.0)] + linhas + [(1.0, 287.0)]
np.savetxt(AQUI / "Tad_equilibrio_Z.csv", linhas, delimiter=",", header="Mixture Fraction,T_ad (K)",
           comments="", fmt="%.5f")
i = int(np.argmax([t for _, t in linhas]))
print(f"T_ad máx = {linhas[i][1]:.0f} K em Z = {linhas[i][0]:.3f}")
