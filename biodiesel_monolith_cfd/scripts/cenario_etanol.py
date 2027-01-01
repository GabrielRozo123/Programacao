#!/usr/bin/env python3
"""O que esperar do canal real com etanol, antes dos dados do laboratório.

A constante do CaO em pó sai de rendimentos finais publicados, supondo primeira ordem em triglicerídeo:
k = -ln(1-X)/t * V/m_CaO. É ordem de grandeza, porque um ponto final não mostra a indução nem o equilíbrio.
Precisa de numpy e scipy.
"""
import math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from referencia_canal_quadrado import resolve

M_TG, M_ETOH, RHO_OLEO, RHO_ETOH, K_MELO = 872.0, 46.069, .887, .744, 5.302e-5
DP = 4.4e-12                                     # m2/s, maior valor de Fonseca (2026)
AREA = 4 / .55e-3                                # m2 de parede por m3 de canal

def k_po(X, horas, CaO_pct_oleo, razao):
    V = 100 / RHO_OLEO + razao * 100 / M_TG * M_ETOH / RHO_ETOH          # mL por 100 g de óleo
    return -math.log(1 - X) / (horas * 3600) * V * 1e-6 / (CaO_pct_oleo * 1e-3)

def eta(phi): return math.tanh(phi) / phi

if __name__ == "__main__":
    fontes = {"Watcharathamrongkul et al. (2010), 9:1, 13,8%, 10 h, 96,3%": k_po(.963, 10, 13.8, 9), "Guebara (2021), 20:1, 5%, 12 h, 80%": k_po(.80, 12, 5, 20),
              "Đokić-Stojanović et al. (2019), 12:1, 1,374 mol/L, 4 h, 89,7%": -math.log(1 - .897) / 14400 / (1.374 * 56.077)}
    print("Constante do CaO com etanol a 70 °C, m3/(kg s)")
    for n, k in fontes.items(): print(f"  {k:.2e}  {K_MELO / k:4.0f} vezes mais lento que Melo (2023)   {n}")
    print("Faixa usada: 1,2e-6 a 3,6e-6, com folga para cima\n\nCanal quadrado de 0,55 mm, 29,15 mm, 1 mm/s, D = 7e-11 m2/s")
    print(f"{'caso':48s}{'k_s (m/s)':>10s}{'Da':>7s}{'X (%)':>7s}{'canto/meio':>11s}{'t50 (h)':>9s}")
    casos = [("metanol, carga da qualificação", .62, K_MELO, .017)]
    for k in (1.2e-6, 3.6e-6):
        for w, n in ((.017, "carga da qualificação"), (.0052, "carga de 5,2 g/m2"), (.0015, "carga de 1,5 g/m2")): casos.append((f"etanol, k = {k:.1e}, {n}", eta(w / 1700 * math.sqrt(k * 1700 / DP)), k, w))
    for n, e, k, w in casos:
        r = resolve(40, 2e-6, 200, ks=e * k * w); print(f"{n:48s}{e * k * w:10.2e}{r['Da']:7.3f}{r['X']:7.2f}{r['canto'] / r['meio']:11.2f}{math.log(2) / (e * k * w * AREA) / 3600:9.1f}")
    print("\nt50 é o tempo de contato para converter metade do óleo, sem resistência no líquido.")
