"""Vídeo vertical (1080×1350, formato 4:5 do feed do LinkedIn) sobre um fundo estático.

O fundo (foto real, cartões, textos) é um PNG feito de um HTML; o caixas.json diz
onde colar a cena do STAR e o gráfico. A cada quadro, o script:
  1. cola o quadro do vídeo do STAR (recortado) na caixa "cfd";
  2. desenha a sonda e a linha tracejada que vem da foto;
  3. desenha o gráfico da grandeza até o instante do quadro, com o ponto atual.

Uso (veja resultados/M1_RBM/linkedin/vertical/):
    node fundo.js                       # gera fundo.png e caixas.json
    python video_vertical.py fundo.png caixas.json cena.mp4 p_lingueta.csv rotor.csv \
        --fatores 1 -1 --rotulos "Pressão na lingueta" "Torque no rotor" \
        --unidades kPa N·m --crop 1230:1036:330:0 \
        --t-ini 0.4140139 --t-fim 0.4551624 -o video.mp4
"""
import argparse
import json
import subprocess

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

T_VOLTA = 60.0 / 1450.0
LARANJA = "#e8743b"
CORES = [LARANJA, "#2f6fb0", "#2e8b57"]


def linha_tracejada(d, p0, p1, cor, larg=3, traco=9, vazio=7):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    L = np.linalg.norm(p1 - p0)
    u = (p1 - p0) / L
    s = 0.0
    while s < L:
        a, b = p0 + u * s, p0 + u * min(s + traco, L)
        d.line([tuple(a), tuple(b)], fill=cor, width=larg)
        s += traco + vazio


def ler_serie(arq, fator, t_base):
    d = pd.read_csv(arq)
    t, y = d.iloc[:, 0].values, d.iloc[:, 1].values * fator
    t, idx = np.unique(t, return_index=True)
    y = y[idx]
    sel = (t >= t_base - 1e-9) & (t <= t_base + T_VOLTA + 1e-9)
    return t[sel], y[sel], (t[sel] - t_base) / T_VOLTA * 360.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fundo")
    ap.add_argument("caixas")
    ap.add_argument("cena", help="MP4 do Write Animation do STAR")
    ap.add_argument("csvs", nargs="+", help="CSV de cada monitor (coluna de tempo + valor)")
    ap.add_argument("--fatores", type=float, nargs="+", default=None,
                    help="multiplica cada série (ex.: -1 deixa o torque positivo)")
    ap.add_argument("--rotulos", nargs="+", default=None, help="rótulo do eixo y de cada série")
    ap.add_argument("--unidades", nargs="+", default=None)
    ap.add_argument("--crop", default=None, help="W:H:X:Y aplicado ao vídeo do STAR")
    ap.add_argument("--t-ini", type=float, required=True)
    ap.add_argument("--t-fim", type=float, required=True)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("-o", "--saida", default="video_vertical.mp4")
    a = ap.parse_args()
    ns = len(a.csvs)
    fatores = a.fatores or [1.0] * ns
    unidades = a.unidades or [""] * ns
    rotulos = a.rotulos or [f"série {i + 1}" for i in range(ns)]

    fundo = np.asarray(Image.open(a.fundo).convert("RGB"))
    H, W = fundo.shape[:2]
    cx = json.load(open(a.caixas))
    c, g = cx["cfd"], cx["grafico"]
    t_base = np.floor(a.t_ini / T_VOLTA + 1e-6) * T_VOLTA
    series = [ler_serie(f, k, t_base) for f, k in zip(a.csvs, fatores)]

    # gráficos empilhados: fundo desenhado uma vez, só curvas e pontos mudam
    plt.rcParams["font.family"] = "Inter"
    dpi = 100
    fig, axs = plt.subplots(ns, 1, figsize=(g["w"] / dpi, g["h"] / dpi), dpi=dpi, sharex=True)
    axs = np.atleast_1d(axs)
    fig.patch.set_facecolor("white")
    artistas = []
    for i, (ax, (tv, yv, gr)) in enumerate(zip(axs, series)):
        cor = CORES[i % len(CORES)]
        ax.plot(gr, yv, color="#d9dee3", lw=2.0)
        ln, = ax.plot([], [], color=cor, lw=3.0)
        pt, = ax.plot([], [], "o", color=cor, ms=11, mec="white", mew=2.5)
        tx = ax.text(0.99, 0.97, "", transform=ax.transAxes, ha="right", va="top",
                     fontsize=22, fontweight="bold", color=cor)
        faixa = yv.max() - yv.min()
        ax.set_ylim(yv.min() - 0.08 * faixa, yv.max() + 0.35 * faixa)
        ax.set_ylabel(f"{rotulos[i]}\n({unidades[i]})", fontsize=15, color="#1f3b4d")
        ax.tick_params(labelsize=13, colors="#5d6b75")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color("#9aa7b0")
        ax.grid(alpha=0.3)
        artistas.append((ln, pt, tx, unidades[i]))
    axs[-1].set_xlim(0, 360)
    axs[-1].set_xticks(range(0, 361, 60))
    axs[-1].set_xlabel("ângulo do rotor na volta (graus)", fontsize=15, color="#1f3b4d")
    fig.tight_layout(pad=0.6, h_pad=1.2)

    # quadros do STAR, já no tamanho da caixa
    filtros = ([f"crop={a.crop}"] if a.crop else []) + [f"scale={c['w']}:{c['h']}"]
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.cena, "-vf", ",".join(filtros),
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
                            "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", a.cena],
                           capture_output=True, text=True).stdout.strip())
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-", "-c:v", "libx264",
                            "-pix_fmt", "yuv420p", "-crf", "17", "-movflags", "+faststart", a.saida],
                           stdin=subprocess.PIPE)
    tam = c["w"] * c["h"] * 3
    rx, ry = cx["ring"]["x"], cx["ring"]["y"]
    k = -1
    for k in range(n):
        buf = dec.stdout.read(tam)
        if len(buf) < tam:
            break
        tk = a.t_ini + k * (a.t_fim - a.t_ini) / max(n - 1, 1)
        for (tv, yv, gr), (ln, pt, tx, un) in zip(series, artistas):
            j = max(int(np.searchsorted(tv, tk, side="right")), 1)
            ln.set_data(gr[:j], yv[:j])
            pt.set_data([gr[j - 1]], [yv[j - 1]])
            tx.set_text(f"{yv[j - 1]:.2f} {un}".replace(".", ","))
        fig.canvas.draw()
        graf = np.asarray(fig.canvas.buffer_rgba())[..., :3]

        q = fundo.copy()
        q[c["y"]:c["y"] + c["h"], c["x"]:c["x"] + c["w"]] = np.frombuffer(buf, np.uint8).reshape(c["h"], c["w"], 3)
        q[g["y"]:g["y"] + graf.shape[0], g["x"]:g["x"] + graf.shape[1]] = graf
        img = Image.fromarray(q)
        dr = ImageDraw.Draw(img)
        linha_tracejada(dr, (cx["linha"]["x"], cx["linha"]["y"]), (rx - 14, ry - 10), LARANJA)
        dr.ellipse([rx - 13, ry - 13, rx + 13, ry + 13], outline="#1a1e22", width=6)
        dr.ellipse([rx - 12, ry - 12, rx + 12, ry + 12], outline=LARANJA, width=4)
        enc.stdin.write(np.asarray(img).tobytes())
    enc.stdin.close()
    enc.wait()
    print(f"{k + 1} quadros -> {a.saida}")


if __name__ == "__main__":
    main()
