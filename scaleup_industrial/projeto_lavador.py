"""
projeto_lavador.py
==================
Dimensionamento algébrico (0D/1D) de uma coluna de bolhas industrial para absorção de CO2 em NaOH,
como ponto de partida do scale-up em CFD.

Hipóteses: gás em escoamento pistonado, líquido bem misturado (alta dispersão axial), regime de reação
rápida de pseudo-1ª ordem (verificado: 3 < Ha << Ei), CO2 diluído no gás, coluna isotérmica.
Correlações: Akita & Yoshida (1973, 1974) para ε_G, d_vs e kLa; Pohorecki & Moniuk (1988) para k2;
Weisenberger & Schumpe (1996) para o salting-out; Hikita et al. para o fator de aumento (via DeCoursey).
"""
import json
from math import log, log10, pi, sqrt

g, R, T, P = 9.81, 8.314, 298.15, 101325.0

# ---------------- especificação do projeto (exemplo) ----------------
esp = dict(
    Q_N_m3h=1000.0,     # vazão de gás (Nm³/h)
    y_in=0.02,          # fração molar de CO2 na entrada
    eta=0.95,           # remoção exigida
    C_OH_feed=1.0,      # NaOH na alimentação (kmol/m³)
    C_OH_op=0.5,        # NaOH mantido no líquido (bem misturado = saída) (kmol/m³)
    U_G=0.10,           # velocidade superficial do gás (m/s): regime heterogêneo, típico industrial
)

# propriedades do líquido (NaOH ~0,5–1 M, 25 °C)
rhoL, muL, sigma = 1030.0, 1.05e-3, 0.074
nuL = muL / rhoL
D_CO2, D_OH = 1.92e-9 * 0.89e-3 / muL, 5.29e-9 * 0.89e-3 / muL   # Stokes–Einstein a partir da água
m_agua = 0.83                                                       # C*/C_G do CO2 em água a 25 °C


def m_salting(C):            # Weisenberger–Schumpe: Na+ 0,1143; OH- 0,0839; CO2 (25 °C) -0,0172
    return m_agua / 10 ** ((0.1143 - 0.0172 + 0.0839 - 0.0172) * C)


def k2(I):                   # Pohorecki & Moniuk (1988), m³/(kmol·s)
    return 10 ** (11.895 - 2382.0 / T + 0.221 * I - 0.016 * I ** 2)


def decoursey(Ha, Ei):
    return -Ha**2 / (2 * (Ei - 1)) + sqrt(Ha**4 / (4 * (Ei - 1) ** 2) + Ei * Ha**2 / (Ei - 1) + 1)


def dimensiona(esp):
    # ---------------- 1) balanço de massa ----------------
    F_G = esp["Q_N_m3h"] / 22.414 / 3600                 # kmol/s
    N = F_G * esp["y_in"] * esp["eta"]                   # CO2 absorvido (kmol/s)
    naoh = 2 * N                                         # CO2 + 2 NaOH -> Na2CO3 + H2O
    Q_L = naoh / (esp["C_OH_feed"] - esp["C_OH_op"])     # alimentação de soda (m³/s)

    # ---------------- 2) diâmetro ----------------
    Q_G = F_G * R * T / P * 1e3                          # m³/s reais
    A = Q_G / esp["U_G"]
    D = sqrt(4 * A / pi)

    # ---------------- 3) hidrodinâmica (Akita–Yoshida; D limitado a 0,6 m, faixa da correlação) ----------------
    Dc = min(D, 0.6)
    Bo, Ga, Fr = g * Dc**2 * rhoL / sigma, g * Dc**3 / nuL**2, esp["U_G"] / sqrt(g * Dc)
    X = 0.25 * Bo ** (1 / 8) * Ga ** (1 / 12) * Fr       # 0,25 para soluções de eletrólitos
    lo, hi = 0.0, 0.9                                    # ε/(1-ε)^4 = X, por bisseção
    for _ in range(100):
        eps = 0.5 * (lo + hi)
        lo, hi = (eps, hi) if eps / (1 - eps) ** 4 < X else (lo, eps)
    d32 = Dc * 26 * Bo**-0.5 * Ga**-0.12 * Fr**-0.12
    a = 6 * eps / d32
    Sc = nuL / D_CO2
    kLa = 0.6 * D_CO2 / Dc**2 * Sc**0.5 * Bo**0.62 * Ga**0.31 * eps**1.1
    kL = kLa / a

    # ---------------- 4) regime de reação ----------------
    I = esp["C_OH_op"]                                   # força iônica aproximada (NaOH + carbonato ~ mesma ordem)
    kk = k2(I)
    m = m_salting(esp["C_OH_op"])
    C_G_in = esp["y_in"] * P / (R * T) / 1e3             # kmol/m³ no gás
    Cstar = m * C_G_in
    Ha = sqrt(kk * esp["C_OH_op"] * D_CO2) / kL
    Ei = 1 + D_OH * esp["C_OH_op"] / (2 * D_CO2 * Cstar)
    E = decoursey(Ha, Ei)

    # ---------------- 5) altura: balanço do gás em pistão, líquido sem CO2 livre (reação rápida) ----------------
    #   U_G dC_G/dz = -(E kL a m) C_G   ->   H = U_G/(E kL a m) · ln(1/(1-η))  =  HTU · NTU
    K = E * kL * a * m
    HTU = esp["U_G"] / K
    NTU = log(1 / (1 - esp["eta"]))
    H = HTU * NTU
    V_L = A * H * (1 - eps)
    tau_L = V_L / Q_L

    res = dict(especificacao=esp,
               balanco=dict(CO2_absorvido_kmol_h=N * 3600, NaOH_kg_h=naoh * 3600 * 40.0, Q_L_m3_h=Q_L * 3600),
               geometria=dict(Q_G_real_m3_s=Q_G, D_m=D, H_dispersao_m=H, H_sobre_D=H / D, V_liquido_m3=V_L,
                              tau_L_h=tau_L / 3600),
               hidrodinamica=dict(holdup=eps, d32_mm=d32 * 1e3, a_m2_m3=a, kL_m_s=kL, kLa_1_s=kLa),
               reacao=dict(k2_m3_kmol_s=kk, m=m, Cstar_kmol_m3=Cstar, Ha=Ha, Ei=Ei, E=E,
                           regime="rápido pseudo-1ª ordem" if 3 < Ha < Ei / 5 else "verificar"),
               projeto=dict(HTU_m=HTU, NTU=NTU))
    return res


if __name__ == "__main__":
    print(json.dumps(dimensiona(esp), indent=1, ensure_ascii=False))
    print("\nSensibilidade: altura de dispersão H (m) e H/D")
    print(f"{'C_OH (M)':>9} {'U_G (m/s)':>10} {'D (m)':>7} {'H (m)':>7} {'H/D':>6} {'Ha':>6} {'NaOH (kg/h)':>12}")
    for c in [0.5, 0.1, 0.03, 0.01]:
        for u in [0.05, 0.10, 0.20]:
            e = dict(esp, C_OH_op=c, C_OH_feed=c + 0.5, U_G=u)
            r = dimensiona(e)
            print(f"{c:9.2f} {u:10.2f} {r['geometria']['D_m']:7.2f} {r['geometria']['H_dispersao_m']:7.2f} "
                  f"{r['geometria']['H_sobre_D']:6.2f} {r['reacao']['Ha']:6.1f} {r['balanco']['NaOH_kg_h']:12.1f}")
