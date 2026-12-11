"""Leitura do resumo gerado pela macro ExtrairResumo.java (formato caekit-resumo/1)."""

from __future__ import annotations

import csv
import fnmatch
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

FORMATO = "caekit-resumo/1"

# Cabeçalhos de CSV que representam o eixo x de histórico (iteração/tempo), não uma série.
_EIXO_X = re.compile(r"^(iteration|physical time|time step|time|iteração|iteracao|tempo)(\s*\(.*\))?$")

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
    perfis: list[Serie] = field(default_factory=list)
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

    A 1ª coluna é sempre o eixo x. Formatos tolerados:
      - x seguido de várias séries (plot de resíduos);
      - pares (x, y) por série (monitor plots e XY plots com várias curvas):
        uma coluna é tratada como novo x quando é iteração/tempo ou tem o
        mesmo tipo de cabeçalho do primeiro x (ex.: '...: Direction [1,0,0] (m)').
    Células vazias ou não numéricas são ignoradas por série.
    """
    with open(caminho, newline="", encoding="utf-8-sig") as f:
        linhas = [linha for linha in csv.reader(f) if linha]
    if not linhas:
        return []
    cabecalho = [c.strip() for c in linhas[0]]
    dados = linhas[1:]
    assinatura_x = _assinatura_eixo(cabecalho[0])

    series: list[Serie] = []
    coluna_x = 0
    for j, titulo in enumerate(cabecalho):
        if j == 0 or _eh_eixo_x(titulo) or _assinatura_eixo(titulo) == assinatura_x:
            coluna_x = j
            continue
        xs: list[float] = []
        ys: list[float] = []
        for linha in dados:
            y = _numero(linha[j]) if j < len(linha) else None
            x = _numero(linha[coluna_x]) if coluna_x < len(linha) else None
            if x is None or y is None:
                continue
            xs.append(x)
            ys.append(y)
        if ys:
            series.append(Serie(nome=nome_curto(titulo), x=xs, y=ys, eixo_x=nome_curto(cabecalho[coluna_x]),
                                grafico=grafico))
    return series


def eh_historico(serie: Serie) -> bool:
    """True se o eixo x é iteração/tempo (convergência); False se é posição (perfil)."""
    return _eh_eixo_x(serie.eixo_x)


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
        for serie in ler_csv_star(arquivo, grafico=g.get("nome", "")):
            if not eh_historico(serie):
                resumo.perfis.append(serie)  # XY plot: grandeza ao longo de uma linha/superfície
            elif g.get("tipo") in _TIPOS_RESIDUO:
                resumo.residuos.append(serie)
            else:
                resumo.monitores.append(serie)
    for c in bruto.get("cenas") or []:
        arquivo = pasta / c["arquivo"]
        if arquivo.is_file():
            resumo.cenas.append(Cena(c.get("nome", ""), arquivo))
    return resumo


def nome_curto(titulo: str) -> str:
    """Simplifica os cabeçalhos que o STAR-CCM+ gera.

    'Vazao Monitor: Vazao (kg/s)'                 -> 'Vazao (kg/s)'
    'Continuity: Residual'                        -> 'Continuity'
    'Regiao: Contorno: NusseltNumber'             -> 'Contorno: NusseltNumber'
    """
    titulo = titulo.strip()
    if titulo.endswith(": Residual"):
        return titulo[: -len(": Residual")]
    partes = [p.strip() for p in titulo.split(": ")]
    if len(partes) == 2 and partes[0].lower().endswith("monitor") and partes[1]:
        return partes[1]
    if len(partes) >= 3:
        return ": ".join(partes[-2:])
    return titulo


def filtrar(resumo: Resumo, padroes: list[str]) -> list[str]:
    """Remove do resumo gráficos, séries, reports e cenas cujo nome case com algum padrão.

    Padrões no estilo do Windows/glob, sem diferenciar maiúsculas: 'Nusselt*', '*Shear*'.
    Devolve os nomes removidos (para registro no relatório/terminal).
    """
    if not padroes:
        return []
    removidos: list[str] = []

    def casa(*nomes: str) -> bool:
        return any(fnmatch.fnmatch((n or "").lower(), p.lower()) for n in nomes for p in padroes)

    for atributo in ("residuos", "monitores", "perfis"):
        manter = []
        for serie in getattr(resumo, atributo):
            if casa(serie.nome, serie.grafico):
                removidos.append(serie.nome)
            else:
                manter.append(serie)
        setattr(resumo, atributo, manter)
    removidos += [r.nome for r in resumo.relatorios if casa(r.nome)]
    resumo.relatorios = [r for r in resumo.relatorios if not casa(r.nome)]
    removidos += [c.nome for c in resumo.cenas if casa(c.nome)]
    resumo.cenas = [c for c in resumo.cenas if not casa(c.nome)]
    return removidos


def _assinatura_eixo(titulo: str) -> str:
    """Parte final do cabeçalho, sem o prefixo de região/contorno: identifica colunas de x repetidas."""
    return titulo.split(": ")[-1].strip().lower()


def _eh_eixo_x(titulo: str) -> bool:
    """Cabeçalho de iteração/tempo, exato (ignora prefixo 'Regiao: ' e unidade entre parênteses)."""
    ultimo = titulo.split(": ")[-1].strip().lower()
    return bool(_EIXO_X.match(ultimo))


def _numero(texto: str) -> Optional[float]:
    try:
        valor = float(texto)
    except (TypeError, ValueError):
        return None
    return valor if valor == valor else None  # descarta NaN
