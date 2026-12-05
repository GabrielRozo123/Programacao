"""
le_tabela_fgm.py
Lê a tabela FGM exportada pelo STAR-CCM+ (.tbl, File Version 5) e compara T(Z) da tabela,
com PV = 1 e variância de Z nula, contra o equilíbrio adiabático do Cantera.
Ordem dos dados: Z (externo) > variância de Z > PV (interno); 1 ponto de perda de calor e
1 de variância de PV.
"""
import sys
from pathlib import Path
import numpy as np

AQUI = Path(__file__).parent


def le(caminho):
    L = Path(caminho).read_text().split("\n")
    dims = []
    k = 2
    nd = int(L[1])
    for _ in range(nd):
        n = int(L[k + 1].split()[0])
        dims.append((L[k].strip(), n))
        k += 2
    k += 1                                             # linha em branco
    grades = {}
    for nome, n in dims:
        if n > 1:
            grades[nome] = np.array(L[k].split(), float)
            k += 1
    nv = int(L[k]); nomes = [l.strip() for l in L[k + 1:k + 1 + nv]]; k += 1 + nv
    nl = int(L[k]); D = np.array([l.split() for l in L[k + 1:k + 1 + nl]], float)
    forma = [n for _, n in dims if n > 1]
    return grades, {nm: D[:, j].reshape(forma) for j, nm in enumerate(nomes)}


if __name__ == "__main__":
    arq = sys.argv[1] if len(sys.argv) > 1 else AQUI / "FGM_Table_0D_adiabatica.tbl"
    g, v = le(arq)
    Z = g["Mixture Fraction Adaptive"]
    Ttab = v["Temperature"][:, 0, -1]
    ref = np.genfromtxt(AQUI.parent / "mecanismo" / "Tad_equilibrio_Z.csv", delimiter=",", skip_header=1)
    Tad = np.interp(Z, ref[:, 0], ref[:, 1])
    print("   Z       T_tab   T_eq    dif   H2O_tab  h_tab")
    for z, a, b, y, h in zip(Z, Ttab, Tad, v["SPECIESH2O"][:, 0, -1], v["Enthalpy"][:, 0, -1]):
        print(f"{z:7.4f} {a:7.0f} {b:7.0f} {a-b:6.0f}  {y:7.4f} {h:10.0f}")
    np.savetxt(AQUI / "T_tabela_PV1_var0.csv", np.c_[Z, Ttab], delimiter=",",
               header="Mixture Fraction,T_tabela (K)", comments="", fmt="%.5f")
