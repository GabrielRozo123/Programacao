"""Vídeo vertical (1080×1350, formato 4:5 do feed do LinkedIn) sobre um fundo estático.

O fundo (foto real, cartões, textos) é um PNG feito de um HTML; o caixas.json diz
onde colar a cena do STAR e o gráfico. A cada quadro, o script:
  1. cola o quadro do vídeo do STAR (recortado) na caixa "cfd";
  2. desenha a sonda e a linha tracejada que vem da foto;
  3. desenha o gráfico da grandeza até o instante do quadro, com o ponto atual.

Uso (veja resultados/M1_RBM/linkedin/vertical/):
    node fundo.js                       # gera fundo.png e caixas.json
    python video_vertical.py fundo.png caixas.json cena.mp4 p_lingueta.csv \
        --crop 1230:1036:330:0 --t-ini 0.4140139 --t-fim 0.4551624 -o video.mp4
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


def linha_tracejada(d, p0, p1, cor, larg=3, traco=9, vazio=7):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    L = np.linalg.norm(p1 - p0)
    u = (p1 - p0) / L
    s = 0.0
    while s < L:
        a, b = p0 + u * s, p0 + u * min(s + traco, L)
        d.line([tuple(a), tuple(b)], fill=cor, width=larg)
        s += traco + vazio


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fundo")
    ap.add_argument("caixas")
    ap.add_argument("cena", help="MP4 do Write Animation do STAR")
    ap.add_argument("csv", help="CSV do monitor (coluna de tempo + valor)")
    ap.add_argument("--crop", default=None, help="W:H:X:Y aplicado ao vídeo do STAR")
    ap.add_argument("--t-ini", type=float, required=True)
    ap.add_argument("--t-fim", type=float, required=True)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--fator", type=float, default=1.0, help="multiplica o valor (ex.: Pa -> kPa = 1e-3)")
    ap.add_argument("--unidade", default="kPa")
    ap.add_argument("-o", "--saida", default="video_vertical.mp4")
    a = ap.parse_args()

    fundo = np.asarray(Image.open(a.fundo).convert("RGB"))
    H, W = fundo.shape[:2]
    cx = json.load(open(a.caixas))
    c, g = cx["cfd"], cx["grafico"]

    # dados do monitor no intervalo do vídeo, com o ângulo real do rotor
    d = pd.read_csv(a.csv)
    t, y = d.iloc[:, 0].values, d.iloc[:, 1].values * a.fator
    t, idx = np.unique(t, return_index=True)
    y = y[idx]
    t_base = np.floor(a.t_ini / T_VOLTA + 1e-6) * T_VOLTA
    sel = (t >= t_base - 1e-9) & (t <= t_base + T_VOLTA + 1e-9)
    tv, yv = t[sel], y[sel]
    graus = (tv - t_base) / T_VOLTA * 360.0

    # gráfico: fundo desenhado uma vez, só a curva e o ponto mudam
    plt.rcParams["font.family"] = "Inter"
    dpi = 100
    fig, ax = plt.subplots(figsize=(g["w"] / dpi, g["h"] / dpi), dpi=dpi)
    fig.patch.set_facecolor("white")
    ax.plot(graus, yv, color="#d9dee3", lw=2.2)
    ln, = ax.plot([], [], color=LARANJA, lw=3.2)
    pt, = ax.plot([], [], "o", color=LARANJA, ms=12, mec="white", mew=2.5)
    tx = ax.text(0.99, 0.97, "", transform=ax.transAxes, ha="right", va="top",
                 fontsize=26, fontweight="bold", color=LARANJA)
    ax.set_xlim(0, 360)
    ax.set_xticks(range(0, 361, 60))
    ax.set_ylim(yv.min() - 0.6, yv.max() + 1.4)
    ax.set_xlabel("ângulo do rotor na volta (graus)", fontsize=16, color="#1f3b4d")
    ax.set_ylabel(f"pressão ({a.unidade})", fontsize=16, color="#1f3b4d")
    ax.tick_params(labelsize=14, colors="#5d6b75")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#9aa7b0")
    ax.grid(alpha=0.3)
    fig.tight_layout(pad=0.6)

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
    for k in range(n):
        buf = dec.stdout.read(tam)
        if len(buf) < tam:
            break
        tk = a.t_ini + k * (a.t_fim - a.t_ini) / max(n - 1, 1)
        j = max(int(np.searchsorted(tv, tk, side="right")), 1)
        ln.set_data(graus[:j], yv[:j])
        pt.set_data([graus[j - 1]], [yv[j - 1]])
        tx.set_text(f"{yv[j - 1]:+.1f} {a.unidade}".replace(".", ","))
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
