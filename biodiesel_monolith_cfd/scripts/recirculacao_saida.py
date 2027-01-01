#!/usr/bin/env python3
"""Recirculação na saída do canal da Fase 3, calculada fora do STAR-CCM+.

Resolve o escoamento 2D em regime permanente (Navier-Stokes, malha deslocada, iteração de Picard) e,
com esse campo, o transporte de triglicerídeo. A saída imita a condição Pressure Outlet: pressão nula
onde o fluido sai e, onde ele volta, pressão total nula e a composição da alimentação.

Três casos são comparados com os relatórios registrados: sem gravidade e com gravidade em -y, esta
última com as duas regras de direção do refluxo. Nenhum parâmetro é ajustado.

Uso: python3 recirculacao_saida.py      (menos de 1 min, requer numpy e scipy)
"""
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla

RES = Path(__file__).resolve().parent.parent / "results"
H, L, MU, RHO, UB, D = 1.1e-3, 50e-3, 1.05e-2, 868.0, 1.0e-3, 7.0e-11
KS, ESP, G = 0.62 * 5.302e-5 * 1.70e-2, 50e-6, 9.81
ENT = 0.8719                                        # fração mássica de TG na alimentação da corrida C
STAR = {"dp": 5.463, "parede": 0.4810933 / ENT, "dominio": 0.8480426 / ENT, "saida": 0.8713623 / ENT, "conv": 1.4016}


def alturas():
    """15 camadas prismáticas (200 um, razão 1,2) em cada parede e 14 células de 50 um no núcleo."""
    f = 200e-6 * (1.2 ** np.arange(16) - 1) / (1.2 ** 15 - 1)
    return np.r_[np.diff(f), np.full(14, 50e-6), np.diff(f)[::-1]]


class Sistema:
    def __init__(s, n): s.l, s.c, s.v, s.b, s.n = [], [], [], np.zeros(n), n

    def soma(s, l, c, v):
        l, c, v = np.broadcast_arrays(l, c, np.asarray(v, float)); s.l.append(l.ravel()); s.c.append(c.ravel()); s.v.append(v.ravel())

    def matriz(s): return sp.csc_matrix((np.concatenate(s.v), (np.concatenate(s.l), np.concatenate(s.c))), shape=(s.n, s.n))


def entre_centros(h): return np.r_[h[0] / 2, (h[1:] + h[:-1]) / 2, h[-1] / 2]


def escoamento(hx, hy, gy=0.0, normal=True, tol=1e-10):
    """Campo permanente. normal=True: o fluido que volta entra perpendicular à face; False: direção extrapolada."""
    Nx, Ny = len(hx), len(hy); dx, dy = entre_centros(hx), entre_centros(hy); nu, nv = Nx * Ny, Nx * (Ny - 1)
    iu = lambda i, j: (i - 1) * Ny + j                     # u nas faces i = 1..Nx
    iv = lambda i, j: nu + i * (Ny - 1) + (j - 1)          # v nas faces j = 1..Ny-1
    ip = lambda i, j: nu + nv + i * Ny + j
    U, V = np.full((Nx + 1, Ny), UB), np.zeros((Nx, Ny + 1))
    for k in range(40):
        s = Sistema(2 * nu + nv)
        # quantidade de movimento em x
        i, j = np.meshgrid(np.arange(1, Nx + 1), np.arange(Ny), indexing="ij"); l = iu(i, j); larg = np.where(i < Nx, dx[i], hx[-1] / 2)
        dif, F = MU / hx[i - 1] * hy[j], RHO * hy[j] * (U[i - 1, j] + U[i, j]) / 2; s.soma(l, l, dif - F / 2)
        m = i > 1; s.soma(l[m], iu(i - 1, j)[m], (-dif - F / 2)[m]); np.add.at(s.b, l[~m], ((dif + F / 2) * UB)[~m])
        m = i < Nx; a, b = i[m], j[m]; dif, F = MU / hx[a] * hy[b], RHO * hy[b] * (U[a, b] + U[a + 1, b]) / 2
        s.soma(l[m], l[m], dif + F / 2); s.soma(l[m], iu(a + 1, b), -dif + F / 2); s.soma(l[m], ip(a, b), hy[b])
        m = ~m; s.soma(l[m], l[m], RHO * hy[j[m]] * U[Nx, j[m]])
        for lado in (-1, 1):
            viz, face = j + lado, j + (lado > 0); dentro = (viz >= 0) & (viz < Ny); c = np.minimum(i, Nx - 1)
            F = RHO * lado * np.where(i < Nx, (V[i - 1, face] * hx[i - 1] + V[c, face] * hx[c]) / 2, V[Nx - 1, face] * hx[-1] / 2)
            dif = MU / dy[face] * larg; s.soma(l, l, np.where(dentro, dif + F / 2, dif)); s.soma(l[dentro], iu(i[dentro], viz[dentro]), (-dif + F / 2)[dentro])
        s.soma(l, ip(i - 1, j), -hy[j]); uo = U[Nx]; po = np.where(uo < 0, -0.5 * RHO * uo ** 2, 0.0); np.add.at(s.b, iu(Nx, np.arange(Ny)), -po * hy)
        # quantidade de movimento em y
        i, j = np.meshgrid(np.arange(Nx), np.arange(1, Ny), indexing="ij"); l = iv(i, j); alt = dy[j]; np.add.at(s.b, l, RHO * gy * hx[i] * alt)
        for lado in (-1, 1):
            viz, face = i + lado, i + (lado > 0); dentro = (viz >= 0) & (viz < Nx); dif = MU / dx[face] * alt
            F = RHO * lado * (U[face, j - 1] * hy[j - 1] + U[face, j] * hy[j]) / 2; s.soma(l[dentro], l[dentro], (dif + F / 2)[dentro]); s.soma(l[dentro], iv(viz[dentro], j[dentro]), (-dif + F / 2)[dentro])
            fora = ~dentro; s.soma(l[fora], l[fora], dif[fora] if lado < 0 else np.where((F[fora] < 0) & normal, dif[fora], F[fora]))
            viz, cel = j + lado, j if lado > 0 else j - 1; dif, F = MU / hy[cel] * hx[i], RHO * lado * hx[i] * (V[i, j] + V[i, viz]) / 2; dentro = (viz >= 1) & (viz < Ny)
            s.soma(l, l, np.where(dentro, dif + F / 2, dif)); s.soma(l[dentro], iv(i[dentro], viz[dentro]), (-dif + F / 2)[dentro])
        s.soma(l, ip(i, j), hx[i]); s.soma(l, ip(i, j - 1), -hx[i])
        # continuidade
        i, j = np.meshgrid(np.arange(Nx), np.arange(Ny), indexing="ij"); l = ip(i, j); s.soma(l, iu(i + 1, j), hy[j]); m = i > 0
        s.soma(l[m], iu(i, j)[m], -hy[j][m]); np.add.at(s.b, l[~m], UB * hy[j][~m]); m = j + 1 < Ny; s.soma(l[m], iv(i, j + 1)[m], hx[i][m]); m = j > 0; s.soma(l[m], iv(i, j)[m], -hx[i][m])
        x = sla.spsolve(s.matriz(), s.b); Un = np.vstack([np.full(Ny, UB), x[:nu].reshape(Nx, Ny)]); Vn = np.zeros((Nx, Ny + 1)); Vn[:, 1:-1] = x[nu:nu + nv].reshape(Nx, Ny - 1)
        erro = abs(Un - U).max() / abs(Un).max(); r = 1.0 if k < 2 else 0.7; U, V = U + r * (Un - U), V + r * (Vn - V)
        if erro < tol: break
    else: raise RuntimeError(f"o escoamento não convergiu (erro {erro:.1e})")
    return {"U": Un, "V": Vn, "p": x[nu + nv:].reshape(Nx, Ny), "po": po, "hx": hx, "hy": hy}


def especie(e):
    """Operador permanente A Y = b para Y relativo à alimentação, com esquema a montante, e a condutância de parede."""
    U, V, hx, hy = e["U"], e["V"], e["hx"], e["hy"]; Nx, Ny = len(hx), len(hy); s = Sistema(Nx * Ny); l = np.arange(Nx * Ny).reshape(Nx, Ny)
    for a, b, F, c in ((l[:-1], l[1:], (U * hy)[1:-1], (D / entre_centros(hx)[:, None] * hy)[1:-1]), (l[:, :-1], l[:, 1:], (V * hx[:, None])[:, 1:-1], (D / entre_centros(hy) * hx[:, None])[:, 1:-1])):
        sai, volta = np.maximum(F, 0), np.minimum(F, 0); s.soma(a, a, sai + c); s.soma(a, b, volta - c); s.soma(b, b, c - volta); s.soma(b, a, -sai - c)
    c = D / (hx[0] / 2) * hy; s.soma(l[0], l[0], c); s.b[l[0]] += U[0] * hy + c; q = U[-1] * hy; s.soma(l[-1], l[-1], np.maximum(q, 0)); s.b[l[-1]] -= np.minimum(q, 0)
    cond = 1 / (hy[-1] / 2 / D + 1 / KS); s.soma(l[:, -1], l[:, -1], cond * hx); return s.matriz(), s.b, cond


def relatorios(e, Y, cond):
    hx, hy, uo = e["hx"], e["hy"], e["U"][-1]; A = hy / H; Yp = Y[:, -1] * cond / KS; q = uo * hy; Ys = np.where(uo > 0, Y[-1], 1.0); p = e["p"]
    return {"dp": (1.5 * p[0] - 0.5 * p[1]) @ A - (e["po"] + RHO * uo ** 2 / 2) @ A, "parede": Yp @ hx / L, "dominio": (Y @ A) @ hx / L, "conv": 100 * (1 - q @ Ys / q.sum()),
            "saida": abs(q) @ Ys / abs(q).sum(), "razao": abs(q).sum() / q.sum(), "umin": 1e3 * uo.min(), "final": 100 * Yp[-20:].sum() / Yp.sum(), "fluxo": 100 * KS * (Yp @ hx) / q.sum()}


def sonda():
    """Velocidade por célula em x = 49 mm e balanço com os pontos brutos das duas sondas da corrida B."""
    le = lambda n, c: np.array([[float(l.split(",")[k]) for k in c] for l in (RES / n).read_text().splitlines() if l[:1].isdigit()])
    y, u = le("perfil_velocidade_x49mm_raw.csv", (0, 1)).T; Y = le("perfil_camada_limite_x49mm.csv", (0, 2))[:, 1]; hy = alturas(); f = np.r_[0, np.cumsum(hy)]; yc = (f[1:] + f[:-1]) / 2
    cel = np.array([np.median(u[m]) if (m := (y >= a - 1e-9) & ((y < b - 1e-9) | (b > H - 1e-9))).any() else np.nan for a, b in zip(f[:-1], f[1:])]); ok = ~np.isnan(cel); cel = np.interp(yc, yc[ok], cel[ok])
    pois = 6 * UB * yc / H * (1 - yc / H); conv = lambda v: RHO * ESP * np.trapezoid(v * (0.8194 - Y), y); parede, acumulo = 5.545e-10, 4.23e-11
    return hy, yc, cel, pois, {n: (conv(v), 100 * (parede - acumulo - conv(v)) / parede) for n, v in (("parábola analítica", 6 * UB * y / H * (1 - y / H)), ("velocidade do STAR-CCM+", u))}


def caso(a):
    nome, gy, normal = a; hx = np.full(1000, 50e-6); e = escoamento(hx, alturas(), gy, normal); A, b, cond = especie(e); Y = sla.spsolve(A, b).reshape(1000, -1); return nome, e, Y, relatorios(e, Y, cond)


if __name__ == "__main__":
    with Pool(3) as p: R = p.map(caso, [("sem gravidade", 0.0, True), ("gravidade, refluxo normal", -G, True), ("gravidade, refluxo extrapolado", -G, False)], chunksize=1)
    for n, e, Y, r in R: assert abs(r["fluxo"] / r["conv"] - 1) < 1e-3, f"{n}: a conversão pela parede e pela saída não fecham"
    hy, yc, cel, pois, bal = sonda(); umeio = (R[0][1]["U"][500] / (6 * UB * yc / H * (1 - yc / H)))[15:29]; assert abs(umeio - 1).max() < 0.01, "o núcleo não reproduz Poiseuille"
    print(f"{'':44s}{'STAR-CCM+':>10s}" + "".join(f"{t:>12s}" for t in ("sem grav.", "grav. norm.", "grav. extr.")))
    for k, t, c in (("dp", "diferença de pressão total (Pa)", ".3f"), ("parede", "TG na parede / alimentação", ".4f"), ("dominio", "TG no domínio / alimentação", ".5f"), ("conv", "conversão (%)", ".3f"), ("saida", "TG na saída, média pela vazão bruta / alim.", ".5f"), ("razao", "vazão bruta / líquida na saída", ".1f"), ("umin", "menor velocidade axial na saída (mm/s)", ".1f"), ("final", "reação no último milímetro (% do total)", ".1f")):
        ref = STAR.get(k, STAR["conv"] / 100 / (1 - STAR["saida"]) if k == "razao" else None); print(f"{t:44s}" + (f"{ref:10{c}}" if ref else f"{'-':>10s}") + "".join(f"{r[3][k]:12{c}}" for r in R))
    d = cel - pois; norma = lambda z: np.sqrt(z ** 2 @ hy); print(f"\nDesvio em relação a Poiseuille, sonda em 49 mm: parede catalítica {100 * d[-1] / pois[-1]:+.0f}%, parede inerte {100 * d[0] / pois[0]:+.0f}%, vazão {cel @ hy / (UB * H):.5f} da nominal")
    for n, e, Y, r in R[1:]:
        m = []
        for i in range(968, 985):                          # faces entre 48,40 e 49,20 mm
            z = e["U"][i] - e["U"][700]; m.append(((z * d) @ hy / norma(z) / norma(d), i * 0.05, norma(z) / norma(d), 100 * z[-1] / pois[-1]))
        b = max(m); print(f"  {n}: melhor acordo em {b[1]:.2f} mm, correlação {b[0]:.2f}, amplitude {b[2]:.2f} da medida, parede catalítica {b[3]:+.0f}%")
    print("\nBalanço da corrida B a 150 s, termo convectivo em 49 mm:"); [print(f"  {n:26s}{v[0]:.3e} kg/s   resíduo {v[1]:+.1f}% do fluxo de parede") for n, v in bal.items()]
    # quanto tempo a corrida C leva para se acomodar depois de desligar a gravidade
    e = R[0][1]; A, b, cond = especie(e); m = np.outer(e["hx"], e["hy"]).ravel(); lu = sla.splu((A + sp.diags(m)).tocsc()); Y = R[2][2].ravel(); K = KS * RHO * L * ESP * ENT
    print("\nMarcha depois de desligar a gravidade (passo de 1 s, unidades da corrida C):\n    t (s)   integral de Flux_TG   média no domínio   média na saída")
    for t in range(51):
        if t in (0, 5, 10, 20, 30, 50): r = relatorios(e, Y.reshape(1000, -1), cond); print(f"{t:8d}{-K * r['parede']:20.4e}{ENT * r['dominio']:18.4f}{ENT * (1 - r['conv'] / 100):17.4f}")
        Y = lu.solve(m * Y + b)
    print(f"Regime: TG na parede {ENT * R[0][3]['parede']:.4f}, conversão {R[0][3]['conv']:.3f}%, Da {R[0][3]['dominio'] / R[0][3]['parede'] - 1:.3f}")
