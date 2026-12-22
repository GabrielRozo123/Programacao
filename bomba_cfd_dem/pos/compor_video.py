"""Junta o vídeo de uma cena do STAR-CCM+ com gráficos de monitor que andam junto.

À esquerda fica o vídeo da cena: um MP4 do "Write Animation" ou uma pasta de
PNGs (hardcopies salvos pelo Update da cena durante a rodada). À direita ficam
os gráficos dos monitores, com a curva sendo desenhada até o instante do quadro
e um ponto no valor atual. Serve para a 11ª volta gravada no .simh e para a
etapa 3 (DEM), com hardcopies durante a rodada.

Sincronização: o quadro k corresponde a t = t_ini + k * (t_fim - t_ini) / (N - 1).

Uso:
    python compor_video.py cena.mp4 pasta_csvs --t-ini 0.41379 --t-fim 0.45517 \
        --grandezas "Mz_rotor (N-m)" "p_lingueta (Pa)" -o bomba_linkedin.mp4
    python compor_video.py pasta_pngs pasta_csvs ...     (PNG em ordem alfabética)

Opções úteis:
    --crop W:H:X:Y       recorta o vídeo de entrada (por exemplo, uma gravação de tela)
    --titulo "..."       texto no topo (--titulo "" --subtitulo "" tira a faixa)
    --fps 24             fps do vídeo final
    --largura 1920 --altura 1080
    --marca X Y          desenha um anel na cena (px do vídeo de entrada, antes do
                         --crop) com a cor do gráfico de --marca-grandeza, para
                         ligar a sonda ao gráfico
"""
import argparse
import glob
import io
import os
import subprocess
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analise_transiente import T_VOLTA, ler_csvs  # noqa: E402

CORES = ["#1f5fa8", "#c0392b", "#2e8b57", "#8e44ad"]

# nome no CSV -> (rótulo no vídeo, fator, unidade). O torque do STAR é negativo
# (o fluido freia o rotor); no vídeo ele aparece positivo, como torque no eixo.
ROTULOS = {
    "Mz_rotor (N-m)": ("Torque no rotor", -1.0, "N·m"),
    "p_lingueta (Pa)": ("Pressão na lingueta", 1e-3, "kPa"),
    "p_lingueta (kPa)": ("Pressão na lingueta", 1.0, "kPa"),
    "H (m)": ("Altura manométrica", 1.0, "m"),
    "P_eixo (W)": ("Potência no eixo", 1.0, "W"),
    "eta": ("Rendimento", 100.0, "%"),
    "mdot_out (kg/s)": ("Vazão na saída", 1.0, "kg/s"),
}


def tamanho_video(arq):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
         "-show_entries", "stream=width,height,nb_read_packets", "-of", "csv=p=0", arq],
        capture_output=True, text=True, check=True).stdout.strip().split(",")
    return int(out[0]), int(out[1]), int(out[2])


def quadros_entrada(fonte, crop, w_alvo, h_alvo, fundo="white"):
    """Gera os quadros da cena já recortados e redimensionados (RGB uint8)."""
    filtros = []
    if crop:
        filtros.append(f"crop={crop}")
    filtros.append(f"scale={w_alvo}:{h_alvo}:force_original_aspect_ratio=decrease,"
                   f"pad={w_alvo}:{h_alvo}:(ow-iw)/2:(oh-ih)/2:color={fundo.replace('#', '0x')}")
    if os.path.isdir(fonte):
        pngs = sorted(glob.glob(os.path.join(fonte, "*.png")))
        n = len(pngs)
        lista = os.path.join(fonte, "_lista_ffmpeg.txt")
        with open(lista, "w") as f:
            for p in pngs:
                f.write(f"file '{os.path.abspath(p)}'\n")
        entrada = ["-f", "concat", "-safe", "0", "-i", lista]
    else:
        n = tamanho_video(fonte)[2]
        entrada = ["-i", fonte]
    cmd = ["ffmpeg", "-v", "error"] + entrada + ["-vf", ",".join(filtros),
                                                 "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    tam = w_alvo * h_alvo * 3
    return n, (np.frombuffer(b, np.uint8).reshape(h_alvo, w_alvo, 3)
               for b in iter(lambda: proc.stdout.read(tam), b"") if len(b) == tam)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cena", help="MP4 da cena ou pasta com PNGs")
    ap.add_argument("csvs", help="pasta com os CSV dos monitores")
    ap.add_argument("--t-ini", type=float, required=True)
    ap.add_argument("--t-fim", type=float, required=True)
    ap.add_argument("--grandezas", nargs="+",
                    default=["Mz_rotor (N-m)", "p_lingueta (Pa)"])
    ap.add_argument("--crop", default=None, help="W:H:X:Y do ffmpeg")
    ap.add_argument("--titulo", default="Bomba centrífuga 1450 rpm em CFD transiente")
    ap.add_argument("--subtitulo", default="STAR-CCM+  |  rotor com malha deslizante  |  "
                                           "68 m³/h e 7.8 m de altura")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--tema", choices=["claro", "escuro"], default="claro",
                    help="escuro: use com a cena do STAR em fundo escuro")
    ap.add_argument("--fundo", default=None,
                    help="cor de fundo em hex; use a mesma da cena do STAR "
                         "(padrão #ffffff no claro, #1c1f24 no escuro)")
    ap.add_argument("--largura", type=int, default=1920)
    ap.add_argument("--altura", type=int, default=1080)
    ap.add_argument("--marca", type=float, nargs=2, default=None, metavar=("X", "Y"))
    ap.add_argument("--marca-grandeza", default=None,
                    help="grandeza cuja cor o anel usa (padrão: a da lingueta)")
    ap.add_argument("--marca-texto", default="sonda")
    ap.add_argument("-o", "--saida", default="bomba_video.mp4")
    a = ap.parse_args()

    W, H = a.largura, a.altura
    escuro = a.tema == "escuro"
    fundo = a.fundo or ("#1c1f24" if escuro else "#ffffff")
    c_txt = "#e8eaed" if escuro else "#1b2631"
    c_sub = "#9aa0a6" if escuro else "#566573"
    c_ref = "#454a52" if escuro else "#d5d8dc"
    cores = ["#5aa9ff", "#ff7b5c", "#58d68d", "#c39bd3"] if escuro else CORES
    plt.rcParams.update({"text.color": c_txt, "axes.labelcolor": c_txt,
                         "xtick.color": c_sub, "ytick.color": c_sub,
                         "axes.edgecolor": c_ref if escuro else "#333333",
                         "figure.facecolor": fundo, "axes.facecolor": fundo,
                         "savefig.facecolor": fundo})
    sem_titulo = not (a.titulo or a.subtitulo)
    topo = 0 if sem_titulo else int(0.11 * H)
    w_cena = int(0.56 * W)
    h_cena = H - topo
    w_graf = W - w_cena

    tab = ler_csvs(sorted(glob.glob(os.path.join(a.csvs, "*.csv"))))
    faltam = [g for g in a.grandezas if g not in tab.columns]
    if faltam:
        raise SystemExit(f"Não achei {faltam}. Disponíveis: {list(tab.columns)}")
    sel = (tab.index >= a.t_ini - 1e-9) & (tab.index <= a.t_fim + 1e-9)
    t = tab.index.values[sel]
    if len(t) < 2:
        raise SystemExit("Os CSV não cobrem o intervalo --t-ini a --t-fim.")
    # ângulo do rotor dentro da volta (0 a 360°), contado do início da volta
    t_base = np.floor(a.t_ini / T_VOLTA + 1e-6) * T_VOLTA
    graus = (t - t_base) / T_VOLTA * 360.0

    # Gráficos: fundo estático desenhado uma vez, só curva e ponto mudam
    dpi = 100
    fig, axs = plt.subplots(len(a.grandezas), 1, figsize=(w_graf / dpi, h_cena / dpi),
                            dpi=dpi, sharex=True)
    axs = np.atleast_1d(axs)
    linhas, pontos, textos, dados = [], [], [], []
    for i, (ax, g) in enumerate(zip(axs, a.grandezas)):
        y = tab[g].values[sel]
        if g in ROTULOS:
            nome, fator, unid = ROTULOS[g]
            y = y * fator
        else:
            nome, unid = g, ""
            if "(" in g:
                nome, unid = g[:g.rfind("(")].strip(), g[g.rfind("(") + 1:-1]
        dados.append(y)
        cor = cores[i % len(cores)]
        ax.plot(graus, y, color=c_ref, lw=1.5)
        ln, = ax.plot([], [], color=cor, lw=2.4)
        pt, = ax.plot([], [], "o", color=cor, ms=9)
        tx = ax.text(0.98, 0.92, "", transform=ax.transAxes, ha="right", va="top",
                     fontsize=20, color=cor, fontweight="bold")
        ax.set_ylabel(f"{nome}\n[{unid}]" if unid else nome, fontsize=17)
        ax.tick_params(labelsize=14)
        ax.grid(alpha=0.3)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        linhas.append(ln)
        pontos.append(pt)
        textos.append((tx, unid))
    axs[-1].set_xlabel("ângulo do rotor na volta [graus]", fontsize=16)
    axs[-1].set_xlim(0, 360)
    axs[-1].set_xticks(range(0, 361, 60))
    fig.tight_layout(pad=1.2)

    # Faixa do título
    faixa = None
    if not sem_titulo:
        fig_t = plt.figure(figsize=(W / dpi, topo / dpi), dpi=dpi)
        fig_t.text(0.02, 0.62, a.titulo, fontsize=30, fontweight="bold", va="center",
                   color=c_txt)
        fig_t.text(0.02, 0.2, a.subtitulo, fontsize=17, va="center", color=c_sub)
        buf = io.BytesIO()
        fig_t.savefig(buf, format="rgba", dpi=dpi)
        faixa = np.frombuffer(buf.getvalue(), np.uint8).reshape(topo, W, 4)[..., :3]
        plt.close(fig_t)

    n, quadros = quadros_entrada(a.cena, a.crop, w_cena, h_cena, fundo)

    marca = None
    if a.marca:
        if os.path.isdir(a.cena):
            iw, ih = Image.open(sorted(glob.glob(os.path.join(a.cena, "*.png")))[0]).size
        else:
            iw, ih, _ = tamanho_video(a.cena)
        cx = cy = 0
        if a.crop:
            iw, ih, cx, cy = (int(v) for v in a.crop.split(":"))
        esc = min(w_cena / iw, h_cena / ih)
        mx = (w_cena - iw * esc) / 2 + (a.marca[0] - cx) * esc
        my = topo + (h_cena - ih * esc) / 2 + (a.marca[1] - cy) * esc
        alvo = a.marca_grandeza or next((g for g in a.grandezas if "lingueta" in g), None)
        k = a.grandezas.index(alvo) if alvo in a.grandezas else None
        cor_m = cores[k % len(cores)] if k is not None else c_txt
        try:
            fonte_m = ImageFont.truetype("DejaVuSans-Bold.ttf", 24)
        except OSError:
            fonte_m = ImageFont.load_default()
        marca = (mx, my, cor_m, fonte_m)
    print(f"{n} quadros de entrada, {len(t)} pontos de monitor no intervalo")
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", a.saida],
        stdin=subprocess.PIPE)

    for k, cena in enumerate(quadros):
        tk = a.t_ini + k * (a.t_fim - a.t_ini) / max(n - 1, 1)
        j = int(np.searchsorted(t, tk, side="right"))
        j = max(j, 1)
        for ln, pt, (tx, unid), y in zip(linhas, pontos, textos, dados):
            ln.set_data(graus[:j], y[:j])
            pt.set_data([graus[j - 1]], [y[j - 1]])
            tx.set_text(f"{y[j - 1]:.2f} {unid}")
        fig.canvas.draw()
        graf = np.asarray(fig.canvas.buffer_rgba())[..., :3]
        quadro = np.empty((H, W, 3), np.uint8)
        quadro[:] = [int(fundo[i:i + 2], 16) for i in (1, 3, 5)]
        if faixa is not None:
            quadro[:topo] = faixa
        quadro[topo:, :w_cena] = cena
        quadro[topo:topo + graf.shape[0], w_cena:w_cena + graf.shape[1]] = graf
        if marca:
            mx, my, cor_m, fonte_m = marca
            img = Image.fromarray(quadro)
            d = ImageDraw.Draw(img)
            r = 12
            d.ellipse([mx - r - 2, my - r - 2, mx + r + 2, my + r + 2], outline=fundo, width=3)
            d.ellipse([mx - r, my - r, mx + r, my + r], outline=cor_m, width=4)
            d.text((mx + r + 8, my - r - 26), a.marca_texto, fill=cor_m, font=fonte_m)
            quadro = np.asarray(img)
        enc.stdin.write(quadro.tobytes())
    enc.stdin.close()
    enc.wait()
    print(f"Vídeo salvo em {os.path.abspath(a.saida)}")


if __name__ == "__main__":
    main()
