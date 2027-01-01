#!/usr/bin/env python3
"""Verificação da corrida C por um método independente do STAR-CCM+.

Resolve o transporte de triglicerídeo no canal plano, em regime permanente:
    u(y) dY/dx = D d2Y/dy2,   u(y) = 6 ub (y/H)(1 - y/H)
    parede catalítica (y = 0):  D dY/dy = ks Y        parede inerte (y = H):  dY/dy = 0
Marcha implícita em x, volumes em y concentrados junto à parede. Sem difusão axial (Pe = 3e4).
Os parâmetros são os da Tabela de propriedades. Nada vem dos relatórios do STAR-CCM+.
"""
import math
H, L, UB, D = 1.1e-3, 50e-3, 1.0e-3, 7.0e-11
KS = 0.62 * 5.302e-5 * 1.70e-2
CFD = {"parede": 0.4810933 / 0.8719, "dominio": 0.8480426 / 0.8719, "conversao": 1.4016}

def resolve(N, nx, r, xp=49e-3, limiar=1e-4 / 0.8194):
    h0 = H * (r - 1) / (r ** N - 1); f = [0.0]
    for i in range(N): f.append(f[-1] + h0 * r ** i)
    f[-1] = H; c = [(f[i] + f[i + 1]) / 2 for i in range(N)]; h = [f[i + 1] - f[i] for i in range(N)]
    g = lambda s: 6 * UB * (s ** 2 / (2 * H) - s ** 3 / (3 * H ** 2))       # integral de u
    q = [g(f[i + 1]) - g(f[i]) for i in range(N)]; Q = sum(q)
    cond = [D / (c[i + 1] - c[i]) for i in range(N - 1)]; kp = 1 / (c[0] / D + 1 / KS)
    Y = [1.0] * N; par = dom = 0.0; esp = None; km = {}; alvos = [1e-3, 10e-3, 25e-3, L]
    for j in range(nx):                       # malha axial quadrática: fina na entrada
        dx = L * (((j + 1) / nx) ** 2 - (j / nx) ** 2)
        b = [q[i] / dx + (cond[i - 1] if i else kp) + (cond[i] if i < N - 1 else 0) for i in range(N)]
        d = [q[i] / dx * Y[i] for i in range(N)]
        for i in range(1, N):
            m = cond[i - 1] / b[i - 1]; b[i] -= m * cond[i - 1]; d[i] += m * d[i - 1]
        Y[-1] = d[-1] / b[-1]
        for i in range(N - 2, -1, -1): Y[i] = (d[i] + cond[i] * Y[i + 1]) / b[i]
        if esp is None and L * ((j + 1) / nx) ** 2 >= xp:      # espessura em x = 49 mm, mesmo limiar da sonda
            i = next(k for k in range(N) if 1 - Y[k] < limiar); esp = c[i - 1] + (c[i] - c[i - 1]) * math.log((1 - Y[i - 1]) / limiar) / math.log((1 - Y[i - 1]) / (1 - Y[i]))
        xj = L * ((j + 1) / nx) ** 2
        if alvos and xj >= alvos[0] * (1 - 1e-9):               # coeficiente local sobre o de Lévêque, com C_b da alimentação
            lev = D / ((9 * D * xj * H / (6 * UB)) ** (1 / 3) * math.gamma(4 / 3)); km[alvos.pop(0)] = kp * Y[0] / (1 - kp * Y[0] / KS) / lev
        par += kp * Y[0] / KS * dx / L; dom += sum(a * e for a, e in zip(Y, h)) / H * dx / L
    return {"parede": par, "dominio": dom, "conversao": 100 * (1 - sum(a * e for a, e in zip(Y, q)) / Q), "fluxo": 100 * KS * par * L / Q, "espessura": 1e6 * esp, "km": km}

if __name__ == "__main__":
    print(f"{'malha':>14s}{'Yp/Yent':>10s}{'Ydom/Yent':>11s}{'X saída %':>11s}{'X fluxo %':>11s}{'esp. um':>9s}")
    for N, nx, r in ((60, 400, 1.06), (120, 800, 1.03), (240, 1600, 1.015)):
        s = resolve(N, nx, r); print(f"{N:6d} x {nx:5d}{s['parede']:10.5f}{s['dominio']:11.5f}{s['conversao']:11.4f}{s['fluxo']:11.4f}{s['espessura']:9.1f}")
    print(f"{'STAR-CCM+ (C)':>14s}{CFD['parede']:10.5f}{CFD['dominio']:11.5f}{'':11s}{CFD['conversao']:11.4f}{'324-374':>9s}")
    print("desvio: parede {:+.2f}%  domínio {:+.3f}%  conversão {:+.2f}%".format(100 * (CFD["parede"] / s["parede"] - 1), 100 * (CFD["dominio"] / s["dominio"] - 1), 100 * (CFD["conversao"] / s["fluxo"] - 1)))
    print("coeficiente local / Lévêque: " + "   ".join(f"{1e3 * x:.0f} mm {v:.3f}" for x, v in s["km"].items()))
