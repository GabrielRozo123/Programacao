"""
video_linkedin.py
=================
Vídeo 4:5 (1080 × 1350) para o LinkedIn: coluna de bolhas reativa CO2/NaOH, LES no STAR-CCM+.

Estrutura: abertura (pergunta) → simulação com três painéis (gás, pH, escoamento) e dois gráficos
animados (pH no topo e CO2 capturado) → fechamento (tempo até pH 10: experimento × LES × RANS).

Entradas
  --quadros   pasta com as subpastas V_alpha, V_pH, LIC (JPG/PNG exportados do STAR; o último
              número do nome é o passo de tempo, Δt = 5 ms)
  CSVs em resultados_cfd/etapaF_LES, resultados_cfd/etapaB_RANS_CO2 e dados_literatura
Saída: darmana_LES_linkedin.mp4 e capa_linkedin.png
"""
import argparse
import re
from pathlib import Path

import imageio.v2 as imageio
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.colors import ListedColormap
from matplotlib.patches import FancyBboxPatch, Rectangle
from PIL import Image

AQUI = Path(__file__).parent
LES = AQUI / "resultados_cfd" / "etapaF_LES"
RANS = AQUI / "resultados_cfd" / "etapaB_RANS_CO2"
LIT = AQUI / "dados_literatura"
DT_SIM, T_TROCA_LES, T_TROCA_RANS = 0.005, 14.0, 20.0
M_CO2 = 44.01e3  # g/kmol

# ---------- identidade visual ----------
FUNDO = "#0d1624"
CARTAO = "#142033"
TXT = "#eef2f7"
TXT2 = "#93a3b8"
GRADE = "#24324a"
C_LES = "#4fc3f7"
C_RANS = "#f5a623"
C_EXP = "#e8ecf2"

# recortes (x0, x1, y0, y1) da coluna e da barra de cores em cada cena (hardcopy 1778 × 1000)
CENAS = {
    "V_alpha": dict(col=(792, 982, 16, 981), barra=(1300, 1649, 895, 910)),
    "V_pH": dict(col=(796, 981, 27, 970), barra=(1311, 1649, 895, 910)),
    "LIC": dict(col=(796, 981, 29, 971), barra=(1301, 1649, 795, 810)),
}


def fonte():
    for f in Path("/usr/share/fonts/opentype/inter").glob("Inter-*.otf"):
        font_manager.fontManager.addfont(str(f))
    plt.rcParams.update({"font.family": "Inter", "text.color": TXT, "axes.edgecolor": GRADE,
                         "xtick.color": TXT2, "ytick.color": TXT2, "axes.labelcolor": TXT2})


def num(p):
    return float(re.findall(r"\d+", p.stem)[-1])


def le(c):
    d = np.genfromtxt(c, delimiter=",", skip_header=1, usecols=(0, 1))
    d = d[np.isfinite(d).all(axis=1)]
    return d[np.argsort(d[:, 0])]


def br(x, nd=1):
    return f"{x:.{nd}f}".replace(".", ",")


def cmap_da_barra(img, caixa):
    x0, x1, y0, y1 = caixa
    faixa = np.asarray(img)[y0:y1, x0:x1, :3].astype(float).mean(axis=0) / 255
    return ListedColormap(faixa)


def recorta(img, caixa):
    x0, x1, y0, y1 = caixa
    return np.asarray(img)[y0:y1, x0:x1, :3]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quadros", type=Path, required=True)
    ap.add_argument("--saida", type=Path, default=AQUI / "darmana_LES_linkedin.mp4")
    ap.add_argument("--fps", type=int, default=20)
    a = ap.parse_args()
    fonte()

    # ---------- quadros: referência = V_alpha; as outras cenas pelo passo mais próximo ----------
    arqs = {c: sorted([*(a.quadros / c).glob("*.jpg"), *(a.quadros / c).glob("*.png")], key=num) for c in CENAS}
    passos = {c: np.array([num(p) for p in arqs[c]]) for c in CENAS}
    quadros = []
    for p, f in zip(passos["V_alpha"], arqs["V_alpha"]):
        linha = [f]
        for c in ("V_pH", "LIC"):
            j = int(np.argmin(np.abs(passos[c] - p)))
            linha.append(arqs[c][j] if abs(passos[c][j] - p) <= 60 else None)
        if all(linha):
            quadros.append((p * DT_SIM - T_TROCA_LES, linha))
    print(f"{len(quadros)} quadros: {quadros[0][0]:.1f} a {quadros[-1][0]:.1f} s após a entrada de CO2")

    cmaps = {}
    for c, f in zip(CENAS, quadros[len(quadros) // 2][1]):
        cmaps[c] = cmap_da_barra(Image.open(f).convert("RGB"), CENAS[c]["barra"])

    # ---------- dados ----------
    ph_les, ph_rans = le(LES / "pH_sensor.csv"), le(RANS / "pH_sensor.csv")
    ph_les[:, 0] -= T_TROCA_LES
    ph_rans[:, 0] -= T_TROCA_RANS
    exp = le(LIT / "pH_experimento_E2.csv")

    def acumulado(c, t0):
        d = le(c)
        t = d[:, 0] - t0
        m = t >= 0
        t, r = t[m], d[m, 1]
        g = np.concatenate([[0], np.cumsum(0.5 * (r[1:] + r[:-1]) * np.diff(t))]) * M_CO2
        return np.column_stack([t, g])

    co2_les, co2_rans = acumulado(LES / "taxa_abs.csv", T_TROCA_LES), acumulado(RANS / "taxa_abs.csv", T_TROCA_RANS)
    t_fim = quadros[-1][0]

    def t_ate(d, ph):
        m = d[:, 1] <= ph
        return float(d[m, 0][0]) if m.any() else np.nan

    t10 = {"exp": float(np.interp(-10, -exp[:, 1], exp[:, 0])), "les": t_ate(ph_les, 10), "rans": t_ate(ph_rans, 10)}
    print("tempo até pH 10:", t10)

    # ---------- figura ----------
    fig = plt.figure(figsize=(10.8, 13.5), dpi=100, facecolor=FUNDO)
    cena = fig.add_axes([0, 0, 1, 1], facecolor=FUNDO)
    cena.set_axis_off()
    cena.set_xlim(0, 1)
    cena.set_ylim(0, 1)

    fig.text(0.06, 0.955, "Captura de CO₂ em coluna de bolhas", fontsize=27, weight="bold", va="center")
    fig.text(0.06, 0.921, "Simulação CFD com reação química e turbulência resolvida (LES)",
             fontsize=14, color=TXT2, va="center")

    # barra de progresso do tempo
    fig.text(0.06, 0.885, "Tempo desde a entrada de CO₂", fontsize=12, color=TXT2, va="center")
    txt_t = fig.text(0.94, 0.885, "", fontsize=15, weight="bold", ha="right", va="center", color=TXT)
    cena.add_patch(FancyBboxPatch((0.06, 0.866), 0.88, 0.006, boxstyle="round,pad=0,rounding_size=0.003",
                                  fc=GRADE, ec="none"))
    prog = FancyBboxPatch((0.06, 0.866), 0.0, 0.006, boxstyle="round,pad=0,rounding_size=0.003", fc=C_LES, ec="none")
    cena.add_patch(prog)

    # cartão dos painéis
    cena.add_patch(FancyBboxPatch((0.04, 0.345), 0.92, 0.495, boxstyle="round,pad=0,rounding_size=0.012",
                                  fc=CARTAO, ec="none"))
    alt = 0.375
    larg = alt * (1350 / 1080) * 0.196
    y0 = 0.40
    centros = [0.21, 0.50, 0.79]
    titulos = ["Bolhas de gás", "pH do líquido", "Movimento da água"]
    eixos, imgs = [], []
    for xc, tit in zip(centros, titulos):
        axc = fig.add_axes([xc - larg / 2, y0, larg, alt])
        axc.set_axis_off()
        eixos.append(axc)
        fig.text(xc, y0 + alt + 0.022, tit, ha="center", va="center", fontsize=15, weight="semibold")
    # régua de 1 m e marcação do sensor
    xr = centros[0] - larg / 2 - 0.025
    cena.plot([xr, xr], [y0, y0 + alt], color=TXT2, lw=1)
    cena.plot([xr - 0.006, xr + 0.006], [y0, y0], color=TXT2, lw=1)
    cena.plot([xr - 0.006, xr + 0.006], [y0 + alt, y0 + alt], color=TXT2, lw=1)
    fig.text(xr - 0.012, y0 + alt / 2, "1 m", rotation=90, ha="center", va="center", fontsize=11, color=TXT2)
    ys = y0 + 0.98 * alt
    fig.text(centros[1] + larg / 2 + 0.012, ys, "sensor\nde pH", fontsize=10, color=TXT2, va="center", linespacing=1.1)
    fig.text(centros[0], y0 - 0.012, "entrada de gás", fontsize=10, color=TXT2, ha="center", va="top")

    # barras de cores (redesenhadas, em português)
    especs = [("V_alpha", ["0%", "2%", "4%"], "fração de gás"),
              ("V_pH", ["8", "10", "12"], "pH"),
              ("LIC", ["lenta", "", "rápida"], "velocidade")]
    for xc, (c, rot, _) in zip(centros, especs):
        axb = fig.add_axes([xc - 0.1, 0.362, 0.2, 0.009])
        axb.imshow(np.linspace(0, 1, 256)[None, :], aspect="auto", cmap=cmaps[c], extent=(0, 1, 0, 1))
        axb.set_yticks([])
        axb.set_xticks([0, 2 / 4.5, 4 / 4.5] if c == "V_pH" else [0, 0.5, 1])
        axb.set_xticklabels(rot, fontsize=10)
        axb.tick_params(length=0, pad=4)
        for s in axb.spines.values():
            s.set_visible(False)

    # gráficos
    def eixo_graf(ret, tit):
        g = fig.add_axes(ret, facecolor=FUNDO)
        g.set_title(tit, loc="left", fontsize=14, weight="semibold", color=TXT, pad=10)
        g.grid(color=GRADE, lw=0.8)
        for s in ("top", "right"):
            g.spines[s].set_visible(False)
        g.tick_params(labelsize=10, length=0)
        return g

    g1 = eixo_graf([0.09, 0.085, 0.37, 0.18], "pH no topo da coluna")
    g1.set(xlim=(0, 190), ylim=(8, 12.8))
    g1.set_xlabel("segundos", fontsize=10)
    e_pts, = g1.plot([], [], "o", ms=3.2, color=C_EXP, alpha=0.75)
    l_rans, = g1.plot([], [], color=C_RANS, lw=2.2, ls=(0, (4, 2)))
    l_les, = g1.plot([], [], color=C_LES, lw=2.6)
    p_les, = g1.plot([], [], "o", ms=6, color=C_LES)
    p_rans, = g1.plot([], [], "o", ms=6, color=C_RANS)

    g2 = eixo_graf([0.58, 0.085, 0.36, 0.18], "CO₂ capturado pela solução")
    gmax = max(co2_les[co2_les[:, 0] <= t_fim, 1].max(), co2_rans[co2_rans[:, 0] <= t_fim, 1].max())
    g2.set(xlim=(0, 190), ylim=(0, gmax * 1.22))
    g2.set_xlabel("segundos", fontsize=10)
    g2.set_ylabel("gramas", fontsize=10)
    c_rans, = g2.plot([], [], color=C_RANS, lw=2.2, ls=(0, (4, 2)))
    c_les, = g2.plot([], [], color=C_LES, lw=2.6)
    v_les = g2.text(0, 0, "", fontsize=11, color=C_LES, weight="semibold", va="bottom", ha="right")
    v_rans = g2.text(0, 0, "", fontsize=11, color=C_RANS, weight="semibold", va="top", ha="left")

    # legenda única
    yl = 0.306
    itens = [("o", C_EXP, "Experimento de laboratório"), ("-", C_LES, "LES"), ("--", C_RANS, "RANS, modelo convencional")]
    xs = [0.09, 0.40, 0.53]
    for x, (mk, cor, txt) in zip(xs, itens):
        if mk == "o":
            cena.plot(x + 0.012, yl, "o", ms=6, color=cor)
        else:
            cena.plot([x, x + 0.028], [yl, yl], color=cor, lw=2.6, ls="-" if mk == "-" else (0, (4, 2)))
        fig.text(x + 0.038, yl, txt, fontsize=12, va="center", color=TXT)

    fig.text(0.06, 0.022, "Dados experimentais: Darmana e colaboradores (2007), NaOH 0,03 mol/L",
             fontsize=9.5, color=TXT2, va="center")
    fig.text(0.94, 0.022, "Simcenter STAR-CCM+", fontsize=9.5, color=TXT2, va="center", ha="right")

    veu = Rectangle((0, 0), 1, 1, transform=fig.transFigure, fc=FUNDO, ec="none", alpha=0, zorder=50)
    fig.add_artist(veu)

    escritor = imageio.get_writer(a.saida, fps=a.fps, codec="libx264", quality=None, macro_block_size=2,
                                  pixelformat="yuv420p",
                                  ffmpeg_params=["-crf", "18", "-preset", "slow", "-movflags", "+faststart"])

    def grava(f=fig, n=1):
        f.canvas.draw()
        q = np.asarray(f.canvas.buffer_rgba())[..., :3].copy()
        for _ in range(n):
            escritor.append_data(q)
        return q

    # ---------- abertura ----------
    fa = plt.figure(figsize=(10.8, 13.5), dpi=100, facecolor=FUNDO)
    fa.text(0.08, 0.60, "Quanto CO₂ uma coluna de\nbolhas captura, e em\nquanto tempo?", fontsize=40,
            weight="bold", va="center", linespacing=1.15)
    fa.text(0.08, 0.43, "Simulação CFD com reação química\nvalidada contra experimento de laboratório",
            fontsize=19, color=TXT2, va="center", linespacing=1.3)
    fa.add_artist(Rectangle((0.08, 0.36), 0.12, 0.006, transform=fa.transFigure, fc=C_LES, ec="none"))
    veu_a = Rectangle((0, 0), 1, 1, transform=fa.transFigure, fc=FUNDO, ec="none", alpha=1, zorder=50)
    fa.add_artist(veu_a)
    for k in range(int(3.2 * a.fps)):
        tt = k / a.fps
        veu_a.set_alpha(max(0.0, 1 - tt / 0.6) if tt < 2.6 else min(1.0, (tt - 2.6) / 0.6))
        grava(fa)
    plt.close(fa)

    # ---------- simulação ----------
    capa_salva = False
    nq = len(quadros)
    for i, (t, linha) in enumerate(quadros):
        for k, (c, f) in enumerate(zip(CENAS, linha)):
            img = recorta(Image.open(f).convert("RGB"), CENAS[c]["col"])
            if len(imgs) < 3:
                imgs.append(eixos[k].imshow(img, aspect="auto", interpolation="bilinear"))
                if k == 1:   # sensor de pH: centro da coluna, y = 980 mm
                    eixos[k].plot(img.shape[1] / 2, 0.02 * img.shape[0], "o", ms=10, mfc="none", mec="white", mew=2.2)
                    eixos[k].set_xlim(-0.5, img.shape[1] - 0.5)
                    eixos[k].set_ylim(img.shape[0] - 0.5, -0.5)
            else:
                imgs[k].set_data(img)
        txt_t.set_text(f"{t:.0f} s")
        prog.set_width(0.88 * min(1, t / t_fim))

        m = exp[:, 0] <= t
        e_pts.set_data(exp[m, 0], exp[m, 1])
        for lin, pt, d in [(l_les, p_les, ph_les), (l_rans, p_rans, ph_rans)]:
            mm = (d[:, 0] >= 0) & (d[:, 0] <= t)
            lin.set_data(d[mm, 0], d[mm, 1])
            pt.set_data(d[mm, 0][-1:], d[mm, 1][-1:])
        for lin, txt, d in [(c_les, v_les, co2_les), (c_rans, v_rans, co2_rans)]:
            mm = d[:, 0] <= t
            lin.set_data(d[mm, 0], d[mm, 1])
            gv = d[mm, 1][-1]
            dy = 0.04 * gmax if txt is v_les else -0.06 * gmax
            txt.set_position((d[mm, 0][-1], gv + dy))
            txt.set_text(f"{br(gv)} g")

        veu.set_alpha(max(0.0, 1 - i / (0.5 * a.fps)))
        n = 1
        if i == nq - 1:
            n = int(1.5 * a.fps)          # segura o último quadro
        q = grava(fig, n)
        if not capa_salva and t >= 100:
            Image.fromarray(q).save(a.saida.with_name("capa_linkedin.png"))
            capa_salva = True
        if i % 50 == 0:
            print(f"quadro {i + 1}/{nq}  t = {t:.0f} s")
    plt.close(fig)

    # ---------- fechamento ----------
    ff = plt.figure(figsize=(10.8, 13.5), dpi=100, facecolor=FUNDO)
    ff.text(0.08, 0.83, "Tempo até o pH chegar a 10", fontsize=34, weight="bold", va="center")
    ff.text(0.08, 0.765, "Mesma coluna, mesma química, mesma malha\nmudando só o modelo de turbulência",
            fontsize=17, color=TXT2, va="center", linespacing=1.3)
    barras = [("Experimento", t10["exp"], C_EXP, None),
              ("LES", t10["les"], C_LES, 100 * (t10["les"] / t10["exp"] - 1)),
              ("RANS, modelo convencional", t10["rans"], C_RANS, 100 * (t10["rans"] / t10["exp"] - 1))]
    xmax = max(b[1] for b in barras) * 1.08
    retangulos, valores = [], []
    for k, (nome, v, cor, desv) in enumerate(barras):
        yb = 0.62 - k * 0.13
        ff.text(0.08, yb + 0.045, nome, fontsize=18, weight="semibold", va="center")
        ff.add_artist(Rectangle((0.08, yb - 0.022), 0.84, 0.044, transform=ff.transFigure, fc=CARTAO, ec="none"))
        r = Rectangle((0.08, yb - 0.022), 0, 0.044, transform=ff.transFigure, fc=cor, ec="none")
        ff.add_artist(r)
        txt = f"{v:.0f} s" if desv is None else f"{v:.0f} s   ({desv:+.0f}%)"
        tv = ff.text(0.08, yb, txt, fontsize=17, weight="bold", va="center", color=FUNDO if cor != C_EXP else FUNDO)
        retangulos.append((r, v))
        valores.append(tv)
    ff.text(0.08, 0.19, "A turbulência resolvida captura a oscilação da pluma de bolhas\n"
                        "e o tempo de contato entre gás e líquido",
            fontsize=16, color=TXT, va="center", linespacing=1.35)
    ff.text(0.08, 0.06, "Dados experimentais: Darmana e colaboradores (2007)", fontsize=10, color=TXT2)
    veu_f = Rectangle((0, 0), 1, 1, transform=ff.transFigure, fc=FUNDO, ec="none", alpha=1, zorder=50)
    ff.add_artist(veu_f)
    total = int(6 * a.fps)
    for k in range(total):
        tt = k / a.fps
        veu_f.set_alpha(max(0.0, 1 - tt / 0.5))
        frac = min(1.0, max(0.0, (tt - 0.4) / 1.4))
        frac = 1 - (1 - frac) ** 3
        for (r, v), tv in zip(retangulos, valores):
            w = 0.84 * v / xmax * frac
            r.set_width(w)
            tv.set_x(0.08 + max(w - 0.02, 0.0))
            tv.set_ha("right")
            tv.set_alpha(1.0 if frac > 0.95 else 0.0)
        grava(ff)
    plt.close(ff)
    escritor.close()
    print("vídeo:", a.saida)


if __name__ == "__main__":
    main()
