"""Pós-processamento do transiente RBM da bomba (etapa 2).

Lê os CSV exportados dos gráficos de monitor do STAR-CCM+ (clique direito no
gráfico > Export) e calcula:
  - média, mínimo e máximo de cada grandeza em cada volta do rotor;
  - convergência periódica: variação da média entre voltas seguidas;
  - FFT das últimas voltas (pulsação na lingueta e torque), em Hz e em múltiplos
    da frequência de rotação.

Uso:
    python analise_transiente.py pasta_com_csvs/  [--voltas-fft 3]
    python analise_transiente.py H.csv Mz_rotor.csv p_lingueta.csv

Saídas (na pasta dos CSV): resumo_voltas.csv, transiente.png, fft.png.
"""
import argparse
import glob
import os
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RPM = 1450.0
N_PAS = 6
T_VOLTA = 60.0 / RPM          # 0.041379 s
F_ROT = RPM / 60.0            # 24.17 Hz
F_PAS = N_PAS * F_ROT         # 145 Hz


def col_tempo(cols):
    """Coluna de tempo: 'Physical Time...' (gráfico) ou 'Time' (monitor)."""
    for c in cols:
        if "Physical Time" in c or c.strip() == "Time":
            return c
    return None


def ler_csvs(caminhos):
    """Junta todos os CSV numa tabela única, num passo de tempo uniforme.

    Os monitores exportados pelo STAR podem vir com amostras ralas (o limite
    de amostras do monitor descarta pontos) e com as iterações do MRF todas
    no primeiro instante. Por isso cada série é reinterpolada numa grade
    uniforme com o menor passo encontrado (o Δt da simulação).
    """
    series = {}
    for arq in caminhos:
        df = pd.read_csv(arq)
        col_t = col_tempo(df.columns)
        if col_t is None:
            print(f"[aviso] {arq}: sem coluna de tempo físico, ignorado")
            continue
        for c in df.columns:
            if c == col_t or "Iteration" in c or "Time Step" in c:
                continue
            # "H Monitor: H Monitor (m)" -> "H (m)"
            nome = c.split(":")[0].replace(" Monitor", "").strip()
            unid = re.search(r"\(([^)]*)\)\s*$", c)
            nome = f"{nome} ({unid.group(1)})" if unid else nome
            s = pd.Series(df[c].values, index=df[col_t].values, name=nome)
            series[nome] = s[~s.index.duplicated(keep="last")]
    if not series:
        raise SystemExit("Nenhum CSV com coluna de tempo encontrado.")
    dts = [np.median(np.diff(np.sort(x.index.values))) for x in series.values()
           if len(x) > 2]
    dt = min(dts)
    t_fim = max(x.index.max() for x in series.values())
    t_u = dt * np.arange(1, int(round(t_fim / dt)) + 1)
    cols = {}
    for nome, x in series.items():
        x = x.sort_index()
        tx, vx = x.index.values, x.values
        y = np.interp(t_u, tx, vx)
        y[(t_u < tx[0] - 1e-12) | (t_u > tx[-1] + 1e-12)] = np.nan
        cols[nome] = y
        rala = np.median(np.diff(tx)) / dt
        if rala > 1.05:
            print(f"[info] {nome}: amostragem rala ({rala:.2f} Δt), reinterpolada")
    tab = pd.DataFrame(cols, index=t_u)
    tab.index.name = "t (s)"
    return tab


def resumo_por_volta(tab):
    volta = np.floor(tab.index.values / T_VOLTA + 1e-9).astype(int) + 1
    linhas = []
    for v in np.unique(volta):
        bloco = tab[volta == v]
        # só voltas completas (pelo menos 95% dos passos)
        if len(bloco) < 0.95 * len(tab[volta == volta.min()]) and v == volta.max():
            continue
        for c in tab.columns:
            x = bloco[c].dropna()
            if len(x) == 0:
                continue
            linhas.append({"volta": v, "grandeza": c, "media": x.mean(),
                           "min": x.min(), "max": x.max(),
                           "amplitude_pp": x.max() - x.min()})
    res = pd.DataFrame(linhas)
    res["var_media_%"] = (res.groupby("grandeza")["media"].pct_change() * 100)
    return res


def fft(t, x):
    """Espectro de amplitude de um sinal uniformemente amostrado."""
    dt = np.median(np.diff(t))
    x = x - x.mean()
    n = len(x)
    janela = np.hanning(n)
    X = np.fft.rfft(x * janela)
    amp = 2.0 * np.abs(X) / janela.sum()
    f = np.fft.rfftfreq(n, dt)
    return f, amp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entradas", nargs="+", help="CSVs ou uma pasta com CSVs")
    ap.add_argument("--voltas-fft", type=int, default=3,
                    help="quantas voltas finais usar na FFT (padrão 3)")
    a = ap.parse_args()

    arqs = []
    for e in a.entradas:
        arqs += sorted(glob.glob(os.path.join(e, "*.csv"))) if os.path.isdir(e) else [e]
    arqs = [x for x in arqs if os.path.basename(x) != "resumo_voltas.csv"]
    saida = a.entradas[0] if os.path.isdir(a.entradas[0]) else os.path.dirname(arqs[0]) or "."

    tab = ler_csvs(arqs)
    t = tab.index.values
    print(f"{len(tab)} passos, t = {t[0]:.5f} a {t[-1]:.5f} s "
          f"({t[-1] / T_VOLTA:.2f} voltas). Grandezas: {list(tab.columns)}")

    res = resumo_por_volta(tab)
    res.to_csv(os.path.join(saida, "resumo_voltas.csv"), index=False)
    ult = res["volta"].max()
    print(f"\nMédias da última volta completa ({ult}):")
    for _, r in res[res["volta"] == ult].iterrows():
        dv = r["var_media_%"]
        txt = f"  {r['grandeza']:<22} {r['media']:>12.5g}   [{r['min']:.5g} a {r['max']:.5g}]"
        if pd.notna(dv):
            txt += f"   var. vs volta anterior: {dv:+.2f}%"
        print(txt)

    # Gráfico no tempo, com as fronteiras das voltas
    cols = list(tab.columns)
    fig, axs = plt.subplots(len(cols), 1, figsize=(10, 2.4 * len(cols)), sharex=True)
    axs = np.atleast_1d(axs)
    for ax, c in zip(axs, cols):
        ax.plot(t / T_VOLTA, tab[c].values, lw=0.8)
        m = res[res["grandeza"] == c]
        ax.step(m["volta"], m["media"], where="post", color="C3", lw=1.2,
                label="média da volta")
        ax.set_ylabel(c)
        ax.grid(alpha=0.3)
    axs[0].legend(loc="best")
    axs[-1].set_xlabel("voltas do rotor")
    fig.tight_layout()
    fig.savefig(os.path.join(saida, "transiente.png"), dpi=120)

    # FFT nas últimas voltas
    t_ini = t[-1] - a.voltas_fft * T_VOLTA
    sel = t >= t_ini
    fig, axs = plt.subplots(len(cols), 1, figsize=(10, 2.4 * len(cols)))
    axs = np.atleast_1d(axs)
    print(f"\nFFT das últimas {a.voltas_fft} voltas (resolução "
          f"{1 / (a.voltas_fft * T_VOLTA):.1f} Hz):")
    for ax, c in zip(axs, cols):
        x = tab[c].values[sel]
        ok = np.isfinite(x)
        f, A = fft(t[sel][ok], x[ok])
        ax.plot(f, A, lw=0.9)
        for k in (1, 2, 3):
            ax.axvline(k * F_PAS, color="C3", ls="--", lw=0.7)
        ax.set_xlim(0, 4 * F_PAS)
        ax.set_ylabel(f"|{c}|")
        ax.grid(alpha=0.3)
        i = np.argmax(A[1:]) + 1
        print(f"  {c:<22} pico em {f[i]:7.1f} Hz = {f[i] / F_ROT:5.2f} x f_rot, "
              f"amplitude {A[i]:.4g}")
    axs[-1].set_xlabel(f"frequência (Hz) | tracejado: {F_PAS:.0f}, "
                       f"{2 * F_PAS:.0f}, {3 * F_PAS:.0f} Hz (passagem de pá)")
    fig.tight_layout()
    fig.savefig(os.path.join(saida, "fft.png"), dpi=120)
    print(f"\nArquivos em {os.path.abspath(saida)}: resumo_voltas.csv, "
          f"transiente.png, fft.png")


if __name__ == "__main__":
    main()
