"""
parametros_krishna1999.py
=========================
Parâmetros do modelo de três fases (líquido, bolhas pequenas, bolhas grandes) de Krishna, Urseanu,
van Baten & Ellenberger (1999), Chem. Eng. Sci. 54, 4903, para a coluna ar–água de 0,38 m.

  bolhas pequenas: d = 4 mm; V = 1,53 (σ g/ρ_L)^0,25 (Harmathy); U_small = U_trans (0,034 ou 0,045 m/s)
  bolhas grandes : d_b = 0,069 (U − U_trans)^0,376; V_b = 0,71 √(g d_b) SF AF; AF = 2,73 + 4,505 (U − U_trans)
                   SF = 1 (d_b/D < 0,125), 1,13 exp(−d_b/D) (até 0,6), 0,496 √(D/d_b) (acima)
  arrasto        : C_D = (4/3) (ρ_L − ρ_G)/ρ_L · g d / V²  (constante por classe)
  injeção        : pequenas na base inteira; grandes no disco central (r ≤ 0,5 R)
  referência     : V_L(0) de Riquarts, ε_b de Krishna & Ellenberger: 0,268 D^-0,18 (U − U_trans)^0,58
"""
import json
from math import exp, pi, sqrt

g, rhoL, rhoG, sigma, nuL = 9.81, 998.0, 1.2, 0.072, 1.0e-6
D, R_INJ_G = 0.38, 0.5          # diâmetro (m); raio relativo do disco de injeção das bolhas grandes


def caso(U, Utrans=0.034):
    Vs = 1.53 * (sigma * g / rhoL) ** 0.25
    ds = 0.004
    Ub = U - Utrans
    db = 0.069 * Ub ** 0.376
    r = db / D
    SF = 1.0 if r < 0.125 else (1.13 * exp(-r) if r < 0.6 else 0.496 * sqrt(D / db))
    AF = 2.73 + 4.505 * Ub
    Vb = 0.71 * sqrt(g * db) * SF * AF
    CD = lambda d, V: 4 / 3 * (rhoL - rhoG) / rhoL * g * d / V**2
    A = pi * D**2 / 4
    A_c = A * R_INJ_G**2
    eps_s_est = Utrans / Vs
    eps_b_KE = 0.268 / D**0.18 * Ub**0.58
    return dict(U=U, Utrans=Utrans,
                pequenas=dict(d_mm=ds * 1e3, V_m_s=Vs, CD=CD(ds, Vs),
                              alpha_ent=0.35, u_ent_m_s=Utrans / 0.35, area="base inteira"),
                grandes=dict(d_mm=db * 1e3, SF=SF, AF=AF, V_m_s=Vb, CD=CD(db, Vb),
                             alpha_ent=0.35, u_ent_m_s=Ub * A / A_c / 0.35, area=f"disco r <= {R_INJ_G * D / 2:.3f} m"),
                referencia=dict(VL0_Riquarts_m_s=0.21 * sqrt(g * D) * (U**3 / (g * nuL)) ** 0.125,
                                eps_b_Krishna_Ellenberger=eps_b_KE,
                                eps_pequenas_estimado=eps_s_est,
                                eps_total_estimado=eps_b_KE + eps_s_est * (1 - eps_b_KE)))


if __name__ == "__main__":
    casos = [caso(U, ut) for U in [0.10, 0.16, 0.23, 0.30] for ut in [0.034, 0.045]]
    for c in casos:
        p, gr, rf = c["pequenas"], c["grandes"], c["referencia"]
        print(f"U={c['U']:.2f} Ut={c['Utrans']:.3f} | pequenas d={p['d_mm']:.0f} mm CD={p['CD']:.3f} u_ent={p['u_ent_m_s']:.3f}"
              f" | grandes d={gr['d_mm']:.1f} mm AF={gr['AF']:.2f} Vb={gr['V_m_s']:.2f} CD={gr['CD']:.3f} u_ent={gr['u_ent_m_s']:.3f}"
              f" | VL0={rf['VL0_Riquarts_m_s']:.2f} eps~{rf['eps_total_estimado']:.3f}")
    json.dump(casos, open("parametros_krishna1999.json", "w"), indent=1, ensure_ascii=False)
