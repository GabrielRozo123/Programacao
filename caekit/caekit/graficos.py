"""Gráficos de convergência (PNG) a partir do resumo."""

from __future__ import annotations

import math
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # sem janela: funciona em batch/servidor
import matplotlib.pyplot as plt  # noqa: E402

from .checkup import CRITERIOS_PADRAO  # noqa: E402
from .esquema import Resumo, Serie  # noqa: E402

_TAMANHO = (10, 5.6)  # proporção 16:9 para slides


def grafico_residuos(resumo: Resumo, caminho: Path) -> Path | None:
    if not resumo.residuos:
        return None
    fig, ax = plt.subplots(figsize=_TAMANHO, dpi=150)
    for serie in resumo.residuos:
        pares = [(x, y) for x, y in zip(serie.x, serie.y) if y > 0]
        if pares:
            ax.semilogy([p[0] for p in pares], [p[1] for p in pares], label=serie.nome, linewidth=1.2)
    ax.set_xlabel(resumo.residuos[0].eixo_x)
    ax.set_ylabel("Resíduo")
    ax.set_title("Resíduos")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=8, ncol=2)
    return _salvar(fig, caminho)


def grafico_monitor(serie: Serie, caminho: Path, criterios: dict | None = None) -> Path:
    c = dict(CRITERIOS_PADRAO, **(criterios or {}))
    fig, ax = plt.subplots(figsize=_TAMANHO, dpi=150)
    ax.plot(serie.x, serie.y, linewidth=1.4)
    n = len(serie.x)
    tamanho = min(n, max(c["pontos_minimos_janela"], math.ceil(c["fracao_janela_final"] * n)))
    if n >= 2:
        ax.axvspan(serie.x[-tamanho], serie.x[-1], alpha=0.12, label="janela de avaliação")
        _faixa_tolerancia(ax, serie.y, serie.y[-tamanho:], c["variacao_monitor_max"])
        ax.legend(fontsize=8)
    # sem o "1e-7 + 1.0669e1" do matplotlib: o cliente lê o valor direto no eixo
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_xlabel(serie.eixo_x)
    ax.set_title(serie.nome)
    ax.grid(True, alpha=0.3)
    return _salvar(fig, caminho)


def _faixa_tolerancia(ax, ys: list[float], janela: list[float], tolerancia: float) -> None:
    """Faixa ±tolerância em torno da média final. Se a curva inteira cabe na faixa, o eixo
    mostra a faixa: uma linha reta dentro dela é a leitura correta ("convergiu"), em vez de
    ampliar ruído de 1e-8 até ocupar o gráfico todo."""
    media = sum(janela) / len(janela)
    meia = tolerancia * abs(media)
    if meia <= 0:
        return
    ax.axhspan(media - meia, media + meia, color="tab:green", alpha=0.08,
               label=f"média final ±{tolerancia:.0%}")
    if max(ys) - min(ys) < 2 * meia:
        ax.set_ylim(media - 1.25 * meia, media + 1.25 * meia)


def graficos_perfis(resumo: Resumo, pasta: Path) -> list[tuple[str, Path]]:
    """Um PNG por XY plot do STAR (todas as curvas do plot juntas). Devolve (nome do plot, arquivo)."""
    grupos: dict[str, list[Serie]] = {}
    for serie in resumo.perfis:
        grupos.setdefault(serie.grafico or serie.nome, []).append(serie)
    saida = []
    for i, (nome, series) in enumerate(grupos.items(), start=1):
        fig, ax = plt.subplots(figsize=_TAMANHO, dpi=150)
        for serie in series:
            ax.plot(serie.x, serie.y, linewidth=1.4, label=serie.nome)
        if any(min(s.y) < 0 < max(s.y) for s in series):  # ex.: tensão de cisalhamento troca de sinal
            ax.axhline(0.0, color="0.6", linewidth=0.8)
        ax.set_xlabel(series[0].eixo_x)
        ax.set_title(nome)
        ax.grid(True, alpha=0.3)
        if len(series) > 1:
            ax.legend(fontsize=8)
        else:
            ax.set_ylabel(series[0].nome)
        arquivo = pasta / f"perfil_{i:02d}_{re.sub(r'[^A-Za-z0-9._-]+', '_', nome)[:60]}.png"
        saida.append((nome, _salvar(fig, arquivo)))
    return saida


def gerar_todos(resumo: Resumo, pasta: Path, criterios: dict | None = None) -> dict[str, list]:
    pasta.mkdir(parents=True, exist_ok=True)
    saida: dict[str, list] = {"residuos": [], "monitores": [], "perfis": graficos_perfis(resumo, pasta)}
    r = grafico_residuos(resumo, pasta / "residuos.png")
    if r:
        saida["residuos"].append(r)
    for i, serie in enumerate(resumo.monitores, start=1):
        nome = re.sub(r"[^A-Za-z0-9._-]+", "_", serie.nome)[:60]
        saida["monitores"].append(grafico_monitor(serie, pasta / f"monitor_{i:02d}_{nome}.png", criterios))
    return saida


def _salvar(fig, caminho: Path) -> Path:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(caminho)
    plt.close(fig)
    return caminho
