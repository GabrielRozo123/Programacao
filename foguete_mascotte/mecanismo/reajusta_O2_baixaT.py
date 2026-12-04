"""Reajusta a faixa baixa (T < 1000 K) do polinômio NASA do O2 para valer até 60 K.

O polinômio original vale de 300 a 1000 K; extrapolado até 85 K (LOX do Mascotte) ele subestima o cp de
gás ideal em 5,6 %. Ajustamos a1..a5 ao cp0 do CoolProp (equação de referência do O2) entre 60 e 1000 K,
com continuidade de cp em 1000 K, e recalculamos a6 e a7 para manter h(298,15 K) e s(298,15 K) do original.
"""
import numpy as np
import cantera as ct
import CoolProp.CoolProp as CP

R = 8.314462618
g = ct.Solution("burke2012_H2O2.yaml")
o2 = g.species("O2").thermo
c = o2.coeffs            # [Tmid, alto(7), baixo(7)]
alto, baixo = c[1:8], c[8:15]

T = np.linspace(60, 1000, 400)
cp0 = np.array([CP.PropsSI("Cp0molar", "T", t, "P", 1e5, "Oxygen") for t in T]) / R
A = np.vstack([T**k for k in range(5)]).T
cp_alto_1000 = sum(alto[k] * 1000.0**k for k in range(5))
# mínimos quadrados com restrição de continuidade de cp em 1000 K (multiplicador de Lagrange)
M = np.block([[A.T @ A, np.array([[1000.0**k] for k in range(5)])],
              [np.array([[1000.0**k for k in range(5)]]), np.zeros((1, 1))]])
b = np.concatenate([A.T @ cp0, [cp_alto_1000]])
a = np.linalg.solve(M, b)[:5]


def h_RT(coef, t):
    return coef[0] + coef[1]*t/2 + coef[2]*t**2/3 + coef[3]*t**3/4 + coef[4]*t**4/5 + coef[5]/t


def s_R(coef, t):
    return coef[0]*np.log(t) + coef[1]*t + coef[2]*t**2/2 + coef[3]*t**3/3 + coef[4]*t**4/4 + coef[6]


Tr = 298.15
a6 = (h_RT(baixo, Tr) - h_RT(list(a) + [0, 0], Tr)) * Tr
a7 = s_R(baixo, Tr) - s_R(list(a) + [0, 0], Tr)
novo = list(a) + [a6, a7]
print("cp/R em 1000 K: baixo novo %.5f | alto %.5f" % (sum(novo[k]*1000.0**k for k in range(5)), cp_alto_1000))
print("h/RT em 1000 K: baixo novo %.5f | alto %.5f" % (h_RT(novo, 1000), h_RT(alto, 1000)))
print("s/R  em 1000 K: baixo novo %.5f | alto %.5f" % (s_R(novo, 1000), s_R(alto, 1000)))
for t in [60, 85, 150, 300, 600, 1000]:
    ref = CP.PropsSI("Cp0molar", "T", t, "P", 1e5, "Oxygen") / R
    print(f"  T = {t:5d} K: cp/R novo {sum(novo[k]*t**k for k in range(5)):.4f} | referência {ref:.4f}")


def fmt(v):
    return f"{v:15.8E}"


linhas = ["O2                121386O   2               G  0060.00   5000.00  1000.00      1",
          "".join(fmt(x) for x in alto[:5]) + "    2",
          "".join(fmt(x) for x in list(alto[5:7]) + novo[:3]) + "    3",
          "".join(fmt(x) for x in novo[3:7]) + "                   4"]
th = open("burke2012_H2O2_therm.dat").read().splitlines()
i = next(k for k, l in enumerate(th) if l.startswith("O2 "))
th[i:i + 4] = linhas
th[1] = "0060.00  1000.00  5000.00"
open("burke2012_H2O2_therm.dat", "w").write("\n".join(th) + "\n")
print("\n".join(linhas))
