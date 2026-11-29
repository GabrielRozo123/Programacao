"""
projeto_FT.py
=============
Reator Fischer–Tropsch em coluna de bolhas com catalisador em suspensão (slurry bubble column),
catalisador de cobalto. Modelo 1D de duas classes de bolhas (Maretto & Krishna, 1999; Krishna & Sie, 2000)
com a cinética de Yates & Satterfield (1991).

Modelo
  bolhas grandes  : escoamento pistonado com velocidade U − U_df, contração do gás com a conversão
  bolhas pequenas : bem misturadas, velocidade U_df constante
  suspensão       : bem misturada (D_ax,L ~ 10 m²/s em D_T = 7 m), isotérmica, sem resistência
                    líquido–partícula nem difusão intrapartícula
  cinética        : −R_CO = a p_H2 p_CO / (1 + b p_CO)², mol CO/(kg_cat·s), p em bar (p = m c_L R T)
                    a(240 °C) = 0,01263; b(240 °C) = 1,161 bar⁻¹ (Yates & Satterfield: 75,76 mmol/(min g MPa²)
                    e 11,61 MPa⁻¹, convertidos)
  hidrodinâmica   : ε_df e V_small (Eqs. 1, 9 de Krishna & Sie); V_b = 0,71 √(g d_b) SF AF DF (Eqs. 2–11);
                    ε = ε_b + ε_df (1 − ε_b)
  transferência   : (kLa)_grande/ε_b = 0,5 √(D_L/2e-9);  (kLa)_pequena/ε_pequena = 1,0 √(D_L/2e-9)
  calor           : ΔH = −172 kJ/mol CO; tubos verticais de 50 mm; T_reator − T_vapor = 10 K;
                    h por Deckwer et al. (1980): St = 0,1 (Re Fr Pr²)^(−1/4)
"""
import json
from math import exp, pi, sqrt

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import fsolve

g, Rg = 9.81, 8.314
RB = 8.314e-5          # bar·m³/(mol·K)

BASE = dict(
    T=513.15, P=30.0,             # K, bar
    DT=7.0, H=30.0,               # m
    U=0.30, eps_s=0.35,           # velocidade superficial na entrada (m/s); fração de catalisador na suspensão
    H2_CO=2.0, inertes=0.05,
    alfa=-0.648,                  # fator de contração do gás para conversão total (Maretto & Krishna)
    rhoG=7.0,                     # kg/m³ (gás de síntese a 30 bar e 240 °C)
    fator_a=1.0, fator_kLa=1.0,   # para análise de sensibilidade
    modelo_eb="krishna2000",      # "maretto1999": ε_b = 0,3 D^-0,18 (U−U_df)^0,58 (D ≤ 1 m), sem correção de pressão
    dt_tubo=0.050, dT_frio=10.0,
)
LIQ = dict(rho=640.0, mu=2.9e-4, k=0.113, cp=1500.0)                 # C16H34 a 240 °C
CAT = dict(rho_p=647.0, rho_sk=2030.0, k=1.7, cp=992.0)               # Co/MgO em sílica (poros cheios de líquido)
ESP = {"CO": dict(D=17.2e-9, m=2.48, nu=1.0), "H2": dict(D=45.5e-9, m=2.96, nu=2.0)}
DH = -172e3


def cinetica(T, fator_a=1.0):
    x = 1 / 493.15 - 1 / T
    return fator_a * 8.8533e-3 * exp(4494.41 * x), 2.226 * exp(-8236 * x)


def hidrodinamica(c):
    eps_df0, Vs0 = 0.27, 0.095
    eps_df = eps_df0 * (c["rhoG"] / 1.29) ** 0.48 * (1 - 0.7 / eps_df0 * c["eps_s"])
    Vsmall = Vs0 * (1 + 0.8 / Vs0 * c["eps_s"])
    Udf = eps_df * Vsmall
    Ub = max(c["U"] - Udf, 1e-6)
    db = 0.069 * Ub ** 0.376
    if c["modelo_eb"] == "maretto1999":
        eps_b = 0.3 / min(c["DT"], 1.0) ** 0.18 * Ub ** 0.58
        Vb = Ub / eps_b
    else:
        r = db / c["DT"]
        SF = 1.0 if r < 0.125 else (1.13 * exp(-r) if r < 0.6 else 0.496 * sqrt(c["DT"] / db))
        AF = 2.25 + 4.09 * Ub
        DF = sqrt(1.29 / c["rhoG"])
        Vb = 0.71 * sqrt(g * db) * SF * AF * DF
        eps_b = Ub / Vb
    eps = eps_b + eps_df * (1 - eps_b)
    return dict(eps_df=eps_df, Vsmall=Vsmall, Udf=Udf, db=db, Vb=Vb, eps_b=eps_b,
                eps_pequenas=eps_df * (1 - eps_b), eps=eps, eps_L=1 - eps)


def propriedades_suspensao(eps_s):
    phi = eps_s * CAT["rho_p"] / CAT["rho_sk"]              # fração de esqueleto sólido na suspensão
    rho = LIQ["rho"] * (1 - phi) + CAT["rho_sk"] * phi
    mu = LIQ["mu"] * (1 + 4.5 * eps_s)
    ws = CAT["rho_sk"] * phi / rho
    cp = (1 - ws) * LIQ["cp"] + ws * CAT["cp"]
    kl, ks = LIQ["k"], CAT["k"]
    k = kl * (2 * kl + ks - 2 * phi * (kl - ks)) / (2 * kl + ks + phi * (kl - ks))   # Maxwell
    return dict(rho=rho, mu=mu, cp=cp, k=k)


def simula(**kw):
    c = dict(BASE, **kw)
    hd = hidrodinamica(c)
    A = pi * c["DT"] ** 2 / 4
    a, b = cinetica(c["T"], c["fator_a"])
    ctot = c["P"] / (RB * c["T"])                            # mol/m³ no gás
    y = {"CO": (1 - c["inertes"]) / (1 + c["H2_CO"]), "H2": (1 - c["inertes"]) * c["H2_CO"] / (1 + c["H2_CO"])}
    cin = {s: y[s] * ctot for s in ESP}
    Ul_in, Udf = c["U"] - hd["Udf"], hd["Udf"]
    kla_g = {s: c["fator_kLa"] * 0.5 * sqrt(ESP[s]["D"] / 2e-9) * hd["eps_b"] for s in ESP}
    kla_p = {s: c["fator_kLa"] * 1.0 * sqrt(ESP[s]["D"] / 2e-9) * hd["eps_pequenas"] for s in ESP}
    mcat = hd["eps_L"] * c["eps_s"] * CAT["rho_p"]           # kg de catalisador por m³ de reator
    Fin_l = {s: A * Ul_in * cin[s] for s in ESP}
    Fin_l_tot = sum(Fin_l.values())

    def taxa(cL):                                            # mol CO/(kg·s)
        pCO = ESP["CO"]["m"] * cL[0] * RB * c["T"]
        pH2 = ESP["H2"]["m"] * cL[1] * RB * c["T"]
        return a * pH2 * pCO / (1 + b * pCO) ** 2

    def bolhas_grandes(cL):
        def rhs(z, F):
            X = 1 - (F[0] + F[1]) / Fin_l_tot
            Ul = Ul_in * (1 + c["alfa"] * X)
            out = []
            for k, s in enumerate(ESP):
                cg = F[k] / (A * Ul)
                out.append(-kla_g[s] * (cg / ESP[s]["m"] - cL[k]) * A)
            return out
        sol = solve_ivp(rhs, (0, c["H"]), [Fin_l["CO"], Fin_l["H2"]], rtol=1e-8, atol=1e-6)
        return sol.y[:, -1]

    def bolhas_pequenas(cL):
        return [(Udf * cin[s] + kla_p[s] * c["H"] * cL[k]) / (Udf + kla_p[s] * c["H"] / ESP[s]["m"])
                for k, s in enumerate(ESP)]

    def residuo(cL):
        cL = np.abs(cL)
        Fout = bolhas_grandes(cL)
        cs = bolhas_pequenas(cL)
        r = taxa(cL)
        res = []
        for k, s in enumerate(ESP):
            transf = (Fin_l[s] - Fout[k]) + kla_p[s] * (cs[k] / ESP[s]["m"] - cL[k]) * A * c["H"]
            reac = ESP[s]["nu"] * mcat * r * A * c["H"]
            res.append((transf - reac) / Fin_l[s])
        return res

    chute = [0.5 * cin[s] / ESP[s]["m"] for s in ESP]
    cL = np.abs(fsolve(residuo, chute, xtol=1e-10))
    Fout = bolhas_grandes(cL)
    cs = bolhas_pequenas(cL)
    F_CO_in = A * c["U"] * cin["CO"]
    F_CO_out = Fout[0] + A * Udf * cs[0]
    X = 1 - F_CO_out / F_CO_in
    r = taxa(cL)
    n_CO = mcat * r * A * c["H"]                            # mol CO/s convertidos
    prod = n_CO * 14e-3 * 86400 / 1000                      # t de CH2 por dia
    sp = propriedades_suspensao(c["eps_s"])
    Pr = sp["mu"] * sp["cp"] / sp["k"]
    h = 0.1 * sp["rho"] * sp["cp"] * c["U"] * (c["U"] ** 3 * sp["rho"] / (sp["mu"] * g) * Pr ** 2) ** -0.25
    Q = n_CO * -DH
    n_tubos = Q / (h * c["dT_frio"] * pi * c["dt_tubo"] * c["H"])
    passo = sqrt(A / n_tubos)
    return dict(X_CO=X, produtividade_t_dia=prod, n_tubos=n_tubos, passo_m=passo, h_W_m2K=h,
                calor_MW=Q / 1e6, cat_t=mcat * A * c["H"] / 1e3,
                cL_CO=cL[0], cL_H2=cL[1], pCO_liq_bar=ESP["CO"]["m"] * cL[0] * RB * c["T"],
                taxa_mol_kg_s=r, **{k: v for k, v in hd.items()},
                kLa_CO_grande=kla_g["CO"], kLa_CO_pequena=kla_p["CO"],
                Dax_L=0.31 * 0.2 * sqrt(g * c["DT"]) * (c["U"] ** 3 / (g * 1e-6)) ** (1 / 8) * c["DT"])


if __name__ == "__main__":
    for modelo in ["maretto1999", "krishna2000"]:
        print(f"\n=== holdup das bolhas grandes: {modelo} ===")
        print(f"{'eps_s':>6} {'U (m/s)':>8} {'ε':>6} {'ε_b':>6} {'X_CO':>6} {'t/dia':>7} {'tubos':>7} {'passo':>6} {'h':>6}")
        for es in [0.20, 0.25, 0.30, 0.35]:
            for U in [0.12, 0.20, 0.30, 0.40]:
                r = simula(eps_s=es, U=U, modelo_eb=modelo)
                print(f"{es:6.2f} {U:8.2f} {r['eps']:6.3f} {r['eps_b']:6.3f} {r['X_CO']:6.1%} "
                      f"{r['produtividade_t_dia']:7.0f} {r['n_tubos']:7.0f} {r['passo_m']:6.3f} {r['h_W_m2K']:6.0f}")
        base = simula(U=0.4, eps_s=0.25, modelo_eb=modelo)
        sens = {n: simula(U=0.4, eps_s=0.25, modelo_eb=modelo, **kw)["produtividade_t_dia"] / base["produtividade_t_dia"] - 1
                for n, kw in [("kLa×10", dict(fator_kLa=10)), ("kLa÷3", dict(fator_kLa=1 / 3)), ("a×2", dict(fator_a=2))]}
        print("sensibilidade (U = 0,4; eps_s = 0,25):", {k: f"{v:+.0%}" for k, v in sens.items()})
        proj = simula(U=0.30, eps_s=0.35, modelo_eb=modelo)
        print(f"projeto U = 0,3, eps_s = 0,35: X = {proj['X_CO']:.1%}, {proj['produtividade_t_dia']:.0f} t/dia, "
              f"{proj['n_tubos']:.0f} tubos, passo {proj['passo_m']:.3f} m, "
              f"reatores para 5000 t/dia de destilados (70 %): {5000 / 0.7 / proj['produtividade_t_dia']:.2f}")
    saida = {m: [dict(eps_s=es, U=U, **simula(eps_s=es, U=U, modelo_eb=m))
                 for es in [0.20, 0.25, 0.30, 0.35] for U in [0.12, 0.20, 0.30, 0.40]]
             for m in ["maretto1999", "krishna2000"]}
    json.dump(saida, open("resultados_FT.json", "w"), indent=1, ensure_ascii=False)
    print("\nArtigo (eps_s = 0,30, U 0,12 → 0,40): X 96 % → 63 %; 1200 → 2640 t/dia; 2700 → 5900 tubos")
    print("Artigo: kLa ×10 ou ÷3 desprezível; a × 2 → +60 %; projeto U = 0,3, eps_s = 0,35: 3 reatores, ~6000 tubos, passo 0,15 m")
