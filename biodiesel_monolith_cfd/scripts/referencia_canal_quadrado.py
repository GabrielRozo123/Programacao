#!/usr/bin/env python3
"""Solução de referência do canal quadrado real (um quarto da seção), independente do STAR-CCM+.

Velocidade: Poisson na seção, plenamente desenvolvida. Espécie: u dY/dx = D (d2Y/dy2 + d2Y/dz2),
com D dY/dn = -ks Y nas duas paredes catalíticas e simetria nas outras duas faces. Regime permanente,
volumes finitos com células concentradas junto às paredes, marcha implícita em x, sem difusão axial.
Requer numpy e scipy.
"""
import argparse, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla

def malha(a, N, h1):
    """Faces de 0 (simetria) a a (parede), primeira célula da parede com espessura h1."""
    lo, hi = 1.0 + 1e-9, 3.0
    for _ in range(200):
        r = (lo + hi) / 2
        lo, hi = (lo, r) if h1 * (r ** N - 1) / (r - 1) > a else (r, hi)
    h = h1 * r ** np.arange(N); h *= a / h.sum(); return np.concatenate([[0], np.cumsum(h[::-1])]), r

def laplaciano(f, parede):
    """Operador difusivo 1D integrado na célula; 'parede' é a condutância adicional da última célula."""
    c = (f[1:] + f[:-1]) / 2; g = 1 / np.diff(c); N = len(c); d = np.zeros(N); d[:-1] += g; d[1:] += g; d[-1] += parede
    return sp.diags([-g, d, -g], [-1, 0, 1]), np.diff(f), c

def resolve(N=40, h1=2e-6, nx=300, a=0.275e-3, L=29.15e-3, ub=1e-3, D=7e-11, ks=0.62 * 5.302e-5 * 1.70e-2, axial="graduada"):
    f, r = malha(a, N, h1); dp = a - (f[-1] + f[-2]) / 2
    A, h, c = laplaciano(f, 1 / dp); H = sp.diags(h); K = sp.kron(A, H) + sp.kron(H, A); S = np.outer(h, h).ravel()
    u = sla.spsolve(K.tocsc(), S); u *= ub * a * a / (u @ S); q = u * S
    B, _, _ = laplaciano(f, 1 / (dp + D / ks)); M = D * (sp.kron(B, H) + sp.kron(H, B)); Y = np.ones(N * N)
    x = L * (np.arange(nx + 1) / nx) ** (2 if axial == "graduada" else 1); Yw = Yv = 0.0; lu = None; ult = None
    for dx in np.diff(x):
        if ult is None or abs(dx - ult) > 1e-12 * L: lu = sla.splu((sp.diags(q / dx) + M).tocsc()); ult = dx
        Y = lu.solve(q / dx * Y); T = Y.reshape(N, N); w = T[-1] * (D / ks) / (dp + D / ks); Yw += w @ h / a * dx / L; Yv += (Y @ S) / a ** 2 * dx / L
    X = 1 - (Y @ q) / q.sum(); flux = ks * Yw * 2 * a * L / q.sum(); k = (D / ks) / (dp + D / ks)
    return dict(Yw=Yw, Yv=Yv, razao=Yw / Yv, Da=Yv / Yw - 1, X=100 * X, Xf=100 * flux, canto=T[-1, -1] * k * k ** 0, meio=T[-1, 0] * k, centro=T[0, 0], cresc=r, umax=u.max() / ub)

if __name__ == "__main__":
    print("Mesma física da corrida C: k_s = 5,59e-7 m/s, D = 7,0e-11 m2/s, velocidade média 1 mm/s")
    print(f"{'malha':>16s}{'Yp/Ye':>9s}{'Ydom/Ye':>9s}{'Yp/Ydom':>9s}{'Da':>7s}{'X %':>8s}{'u_max/um':>10s}")
    for N, h1, nx in ((20, 4e-6, 150), (40, 2e-6, 300), (70, 1e-6, 500)):
        s = resolve(N, h1, nx); print(f"{N:4d}x{N}x{nx:<5d}".rjust(16) + f"{s['Yw']:9.4f}{s['Yv']:9.4f}{s['razao']:9.4f}{s['Da']:7.3f}{s['X']:8.3f}{s['umax']:10.4f}")
    print(f"saída: centro {s['centro']:.3f}, meio da parede {s['meio']:.3f}, canto {s['canto']:.3f} da alimentação")
