"""Leitura do resumo gerado pela macro ExtrairResumo.java (formato caekit-resumo/1)."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

FORMATO = "caekit-resumo/1"

# Cabeçalhos de CSV que representam o eixo x (iteração/tempo), não uma série.
_PALAVRAS_EIXO_X = ("iteration", "physical time", "time step", "iteração", "iteracao", "tempo")

# Tipos de plot do STAR-CCM+ tratados como resíduos.
_TIPOS_RESIDUO = ("ResidualPlot",)


@dataclass
class Serie:
    nome: str
    x: list[float]
    y: list[float]
    eixo_x: str = "Iteration"
    grafico: str = ""


@dataclass
class Contorno:
    nome: str
    tipo: str


@dataclass
class Regiao:
    nome: str
    tipo: str = ""
    continuo: Optional[str] = None
    contornos: list[Contorno] = field(default_factory=list)


@dataclass
class Continuo:
    nome: str
    tipo: str = ""
    modelos: list[str] = field(default_factory=list)


@dataclass
class Relatorio:
    nome: str
    valor: Optional[float]
    unidade: str = ""
    tipo: str = ""


@dataclass
class Cena:
    nome: str
    arquivo: Path


@dataclass
class Resumo:
    simulacao: dict
    regioes: list[Regiao] = field(default_factory=list)
    continuos: list[Continuo] = field(default_factory=list)
    malha: dict = field(default_factory=dict)
    relatorios: list[Relatorio] = field(default_factory=list)
    residuos: list[Serie] = field(default_factory=list)
    monitores: list[Serie] = field(default_factory=list)
    cenas: list[Cena] = field(default_factory=list)
    avisos_extracao: list[str] = field(default_factory=list)
    pasta: Optional[Path] = None

    @property
    def nome(self) -> str:
        return self.simulacao.get("nome") or "simulacao"

    @property
    def transiente(self) -> bool:
        solvers = self.simulacao.get("solvers") or []
        if any("unsteady" in s.lower() for s in solvers):
            return True
        tempo = self.simulacao.get("tempo_fisico_s")
        return bool(tempo) and tempo > 0

    def relatorio(self, nome: str) -> Optional[Relatorio]:
        for r in self.relatorios:
            if r.nome == nome:
                return r
        return None


def ler_csv_star(caminho: Path, grafico: str = "") -> list[Serie]:
    """Lê o CSV exportado por um plot do STAR-CCM+.

    Tolera os dois formatos usuais: uma coluna de x seguida de várias séries
    (plot de resíduos) ou pares (x, y) por série (plots de monitor com várias
    curvas). Linhas vazias ou não numéricas são ignoradas por série.
    """
    with open(caminho, newline="", encoding="utf-8-sig") as f:
        linhas = [linha for linha in csv.reader(f) if linha]
    if not linhas:
        return []
    cabecalho = [c.strip() for c in linhas[0]]
    dados = linhas[1:]

    series: list[Serie] = []
    coluna_x: Optional[int] = None
    for j, titulo in enumerate(cabecalho):
        if _eh_eixo_x(titulo):
            coluna_x = j
            continue
        xs: list[float] = []
        ys: list[float] = []
        for i, linha in enumerate(dados):
            y = _numero(linha[j]) if j < len(linha) else None
            if coluna_x is None:
                x: Optional[float] = float(i + 1)
            else:
                x = _numero(linha[coluna_x]) if coluna_x < len(linha) else None
            if x is None or y is None:
                continue
            xs.append(x)
            ys.append(y)
        if ys:
            eixo = cabecalho[coluna_x] if coluna_x is not None else "Ponto"
            series.append(Serie(nome=nome_curto(titulo), x=xs, y=ys, eixo_x=eixo, grafico=grafico))
    return series


def carregar(caminho: str | Path) -> Resumo:
    """Carrega resumo.json (ou a pasta que o contém) e os CSVs dos gráficos."""
    caminho = Path(caminho)
    if caminho.is_dir():
        caminho = caminho / "resumo.json"
    with open(caminho, encoding="utf-8") as f:
        bruto = json.load(f)

    formato = bruto.get("formato")
    if formato != FORMATO:
        raise ValueError(f"{caminho}: formato '{formato}' não suportado (esperado '{FORMATO}')")

    pasta = caminho.parent
    resumo = Resumo(
        simulacao=bruto.get("simulacao") or {},
        malha=bruto.get("malha") or {},
        avisos_extracao=list(bruto.get("avisos_extracao") or []),
        pasta=pasta,
    )
    for r in bruto.get("regioes") or []:
        resumo.regioes.append(
            Regiao(
                nome=r.get("nome", ""),
                tipo=r.get("tipo", ""),
                continuo=r.get("continuo"),
                contornos=[Contorno(c.get("nome", ""), c.get("tipo", "")) for c in r.get("contornos") or []],
            )
        )
    for c in bruto.get("continuos") or []:
        resumo.continuos.append(Continuo(c.get("nome", ""), c.get("tipo", ""), list(c.get("modelos") or [])))
    for r in bruto.get("relatorios") or []:
        resumo.relatorios.append(Relatorio(r.get("nome", ""), r.get("valor"), r.get("unidade") or "", r.get("tipo", "")))
    for g in bruto.get("graficos") or []:
        arquivo = pasta / g["arquivo"]
        if not arquivo.is_file():
            resumo.avisos_extracao.append(f"CSV do gráfico '{g.get('nome')}' não encontrado: {arquivo}")
            continue
        series = ler_csv_star(arquivo, grafico=g.get("nome", ""))
        if g.get("tipo") in _TIPOS_RESIDUO:
            resumo.residuos.extend(series)
        elif g.get("tipo") == "XYPlot":
            continue  # perfis espaciais: não são histórico de convergência
        else:
            resumo.monitores.extend(series)
    for c in bruto.get("cenas") or []:
        arquivo = pasta / c["arquivo"]
        if arquivo.is_file():
            resumo.cenas.append(Cena(c.get("nome", ""), arquivo))
    return resumo


def nome_curto(titulo: str) -> str:
    """'Vazao Monitor: Vazao (kg/s)' -> 'Vazao (kg/s)' (padrão de cabeçalho dos monitor plots)."""
    prefixo, sep, resto = titulo.partition(": ")
    if sep and prefixo.strip().lower().endswith("monitor") and resto.strip():
        return resto.strip()
    return titulo


def _eh_eixo_x(titulo: str) -> bool:
    t = titulo.lower()
    return any(p in t for p in _PALAVRAS_EIXO_X)


def _numero(texto: str) -> Optional[float]:
    try:
        valor = float(texto)
    except (TypeError, ValueError):
        return None
    return valor if valor == valor else None  # descarta NaN
