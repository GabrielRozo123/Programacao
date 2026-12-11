"""Check-up de convergência e de setup a partir do resumo extraído.

Cada regra devolve Achados com nível OK / INFO / ATENCAO / PROBLEMA. Os limites
ficam em CRITERIOS_PADRAO e podem ser sobrescritos por um JSON de critérios
(por projeto ou por cliente).
"""

from __future__ import annotations

import copy
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .esquema import Resumo, Serie

OK, INFO, ATENCAO, PROBLEMA = "OK", "INFO", "ATENCAO", "PROBLEMA"
GRAVIDADE = {OK: 0, INFO: 0, ATENCAO: 1, PROBLEMA: 2}

CRITERIOS_PADRAO: dict = {
    # Resíduos (regime permanente)
    "queda_minima_ordens": 3.0,        # queda mínima, em décadas, desde o início
    "residuo_final_aceitavel": 1e-4,   # abaixo disso o resíduo é aceito mesmo sem a queda mínima
    "oscilacao_max_decadas": 0.25,     # desvio padrão de log10(resíduo) na janela final
    "inclinacao_estagnado": 0.05,      # queda mais lenta que isso (décadas/1000 it) = estagnado
    # Janela final usada para avaliar estabilidade
    "fracao_janela_final": 0.10,
    "pontos_minimos_janela": 20,
    # Monitores de grandezas de engenharia
    "variacao_monitor_max": 0.01,      # (máx - mín)/|média| na janela final
    # "auto" decide pelo solver/tempo físico; ou "permanente" / "transiente"
    "regime": "auto",
    # Balanços, ex.: [{"nome": "massa", "relatorios": ["Vazao Entrada", "Vazao Saida"], "tolerancia": 0.005}]
    "balancos": [],
    # Balanço de massa automático com os reports "CAE Vazao *" criados pela macro PrepararCaso
    "balanco_automatico": True,
    "tolerancia_balanco_automatico": 0.005,
    # Contornos cujo nome indica superfícies não atribuídas
    "nomes_contorno_suspeitos": ["Default"],
    # Gráficos/séries/reports/cenas que este projeto não usa (padrões: "Nusselt*", "*Shear*")
    "ignorar": [],
}


@dataclass
class Achado:
    nivel: str
    regra: str
    mensagem: str
    sugestao: str = ""


def carregar_criterios(caminho: Optional[str | Path] = None) -> dict:
    criterios = copy.deepcopy(CRITERIOS_PADRAO)
    if caminho:
        with open(caminho, encoding="utf-8") as f:
            usuario = json.load(f)
        desconhecidos = set(usuario) - set(CRITERIOS_PADRAO)
        if desconhecidos:
            raise ValueError(f"Critérios desconhecidos em {caminho}: {sorted(desconhecidos)}")
        criterios.update(usuario)
    return criterios


def rodar_checkup(resumo: Resumo, criterios: Optional[dict] = None) -> list[Achado]:
    c = copy.deepcopy(CRITERIOS_PADRAO)
    c.update(criterios or {})

    transiente = resumo.transiente if c["regime"] == "auto" else c["regime"] == "transiente"
    achados: list[Achado] = []
    achados += _regra_extracao(resumo)
    achados += _regra_contornos_suspeitos(resumo, c)
    achados += _regra_residuos(resumo, c, transiente)
    achados += _regra_monitores(resumo, c, transiente)
    achados += _regra_balancos(resumo, c)
    return achados


def veredito(achados: list[Achado]) -> str:
    pior = max((GRAVIDADE[a.nivel] for a in achados), default=0)
    return {0: OK, 1: ATENCAO, 2: PROBLEMA}[pior]


def formatar_texto(resumo: Resumo, achados: list[Achado]) -> str:
    """Relatório do check-up em Markdown (lê bem no terminal também)."""
    regime = "transiente" if resumo.transiente else "permanente"
    linhas = [
        f"# Check-up CAEKit: {resumo.nome}",
        "",
        f"- Iteração: {resumo.simulacao.get('iteracao')}  |  regime detectado: {regime}",
        f"- Células: {_fmt_int(resumo.malha.get('n_celulas'))}",
        f"- **Veredito: {veredito(achados)}**",
        "",
    ]
    for nivel in (PROBLEMA, ATENCAO, INFO, OK):
        grupo = [a for a in achados if a.nivel == nivel]
        if not grupo:
            continue
        linhas.append(f"## {nivel} ({len(grupo)})")
        for a in grupo:
            linhas.append(f"- [{a.regra}] {a.mensagem}")
            if a.sugestao:
                linhas.append(f"  - Sugestão: {a.sugestao}")
        linhas.append("")
    return "\n".join(linhas)


# ------------------------------------------------------------------- regras


def _regra_extracao(resumo: Resumo) -> list[Achado]:
    if not resumo.avisos_extracao:
        return []
    exemplos = "; ".join(resumo.avisos_extracao[:3])
    return [
        Achado(
            INFO,
            "extracao",
            f"{len(resumo.avisos_extracao)} item(ns) não puderam ser extraídos (ex.: {exemplos}).",
            "Normal em versões diferentes do STAR-CCM+; veja 'avisos_extracao' no resumo.json.",
        )
    ]


def _regra_contornos_suspeitos(resumo: Resumo, c: dict) -> list[Achado]:
    suspeitos = {n.lower() for n in c["nomes_contorno_suspeitos"]}
    achados = []
    for regiao in resumo.regioes:
        for contorno in regiao.contornos:
            if contorno.nome.lower() in suspeitos:
                achados.append(
                    Achado(
                        ATENCAO,
                        "contornos",
                        f"Região '{regiao.nome}' tem o contorno '{contorno.nome}' (tipo {contorno.tipo}).",
                        "Superfícies não atribuídas a um contorno nomeado ficam com a condição padrão "
                        "(em geral parede). Confirme se isso é intencional.",
                    )
                )
    return achados


def _regra_residuos(resumo: Resumo, c: dict, transiente: bool) -> list[Achado]:
    if not resumo.residuos:
        return [Achado(INFO, "residuos", "Nenhum gráfico de resíduos foi exportado.")]
    if transiente:
        return [
            Achado(
                INFO,
                "residuos",
                "Regime transiente: a queda global de resíduos não é critério de convergência.",
                "Avalie a convergência dentro de cada passo de tempo (iterações internas).",
            )
        ]
    achados = []
    for serie in resumo.residuos:
        achados.append(_avaliar_residuo(serie, c))
    return achados


def _avaliar_residuo(serie: Serie, c: dict) -> Achado:
    pares = [(x, y) for x, y in zip(serie.x, serie.y) if y > 0]
    if len(pares) < 2:
        return Achado(INFO, "residuos", f"'{serie.nome}': pontos insuficientes para avaliar.")
    ys = [y for _, y in pares]
    referencia = max(ys[: min(5, len(ys))])
    final = ys[-1]
    queda = math.log10(referencia / final)
    texto_base = f"'{serie.nome}': caiu {queda:.1f} décadas (final {final:.2e})"

    if queda >= c["queda_minima_ordens"] or final <= c["residuo_final_aceitavel"]:
        return Achado(OK, "residuos", texto_base + ".")

    janela = _janela(pares, c)
    xs = [x for x, _ in janela]
    logs = [math.log10(y) for _, y in janela]
    inclinacao_bruta = _inclinacao(xs, logs)
    inclinacao = inclinacao_bruta * 1000.0  # décadas por 1000 iterações
    # oscilação medida em torno da tendência linear (uma queda limpa não é oscilação)
    media_x, media_log = sum(xs) / len(xs), sum(logs) / len(logs)
    desvio = _desvio_padrao([y - (media_log + inclinacao_bruta * (x - media_x)) for x, y in zip(xs, logs)])

    if desvio > c["oscilacao_max_decadas"]:
        return Achado(
            ATENCAO,
            "residuos",
            f"{texto_base}; oscilando (desvio de {desvio:.2f} décadas na janela final).",
            "Oscilação persistente costuma indicar escoamento com natureza transiente, malha ruim "
            "em alguma região ou fatores de sub-relaxação altos.",
        )
    if inclinacao > -c["inclinacao_estagnado"]:
        return Achado(
            ATENCAO,
            "residuos",
            f"{texto_base}; estagnado (tendência de {inclinacao:+.3f} décadas/1000 it na janela final).",
            "Mais iterações não devem ajudar. Verifique qualidade de malha, condições de contorno "
            "e se os monitores de engenharia já estabilizaram (eles são o critério principal).",
        )
    return Achado(
        ATENCAO,
        "residuos",
        f"{texto_base}; ainda caindo (tendência de {inclinacao:+.2f} décadas/1000 it).",
        "Rodar mais iterações.",
    )


def _regra_monitores(resumo: Resumo, c: dict, transiente: bool) -> list[Achado]:
    if not resumo.monitores:
        return [
            Achado(
                ATENCAO,
                "monitores",
                "Nenhum monitor de grandeza de engenharia (vazão, pressão, força, temperatura) foi exportado.",
                "Resíduo baixo não garante resultado convergido: crie report monitors das grandezas "
                "de interesse do projeto.",
            )
        ]
    achados = []
    for serie in resumo.monitores:
        if len(serie.y) < 2:
            achados.append(Achado(INFO, "monitores", f"'{serie.nome}': pontos insuficientes."))
            continue
        janela = [y for _, y in _janela(list(zip(serie.x, serie.y)), c)]
        media = sum(janela) / len(janela)
        amplitude = max(janela) - min(janela)
        if transiente:
            achados.append(
                Achado(
                    INFO,
                    "monitores",
                    f"'{serie.nome}': média na janela final {media:.4g}, amplitude {amplitude:.3g}.",
                    "Em transiente, confirme se a média e a amplitude já são periódicas/estatisticamente estáveis.",
                )
            )
            continue
        # Média ~0 (ex.: pressão manométrica na saída, sustentação de corpo simétrico):
        # a variação relativa à média explode; normaliza pelo maior |valor| do histórico.
        pico = max(abs(y) for y in serie.y)
        perto_de_zero = abs(media) < 1e-3 * pico
        escala = pico if perto_de_zero else abs(media)
        variacao = amplitude / escala if escala > 1e-30 else amplitude
        tolerancia = c["variacao_monitor_max"]
        referencia = "do maior |valor| do histórico" if perto_de_zero else "da média"
        texto = (f"'{serie.nome}': variação de {_fmt_pct(variacao)} {referencia} na janela final "
                 f"(média {media:.4g}).")
        if variacao <= tolerancia:
            achados.append(Achado(OK, "monitores", texto))
        elif variacao <= 5 * tolerancia:
            achados.append(Achado(ATENCAO, "monitores", texto, f"Acima da tolerância de {tolerancia:.1%}; rodar mais iterações."))
        else:
            achados.append(
                Achado(
                    PROBLEMA,
                    "monitores",
                    texto,
                    f"Muito acima da tolerância de {tolerancia:.1%}: o valor ainda não é confiável para relatório.",
                )
            )
    return achados


PREFIXO_VAZAO = "CAE Vazao "


def _balancos(resumo: Resumo, c: dict) -> list[dict]:
    """Balanços configurados + o de massa automático (reports 'CAE Vazao *' do PrepararCaso)."""
    balancos = list(c["balancos"])
    if c["balanco_automatico"]:
        vazoes = [r.nome for r in resumo.relatorios if r.nome.startswith(PREFIXO_VAZAO)]
        ja_usados = {n for b in balancos for n in b.get("relatorios", [])}
        if len(vazoes) >= 2 and not ja_usados.intersection(vazoes):
            balancos.append({"nome": "massa (automático)", "relatorios": vazoes,
                             "tolerancia": c["tolerancia_balanco_automatico"]})
    return balancos


def _regra_balancos(resumo: Resumo, c: dict) -> list[Achado]:
    achados = []
    for balanco in _balancos(resumo, c):
        nome = balanco.get("nome", "balanço")
        nomes = balanco.get("relatorios", [])
        tolerancia = balanco.get("tolerancia", 0.005)
        relatorios = [resumo.relatorio(n) for n in nomes]
        faltando = [n for n, r in zip(nomes, relatorios) if r is None or r.valor is None]
        if faltando:
            achados.append(Achado(ATENCAO, "balanco", f"Balanço de {nome}: reports sem valor ou ausentes: {faltando}."))
            continue
        valores = [r.valor for r in relatorios]
        escala = sum(abs(v) for v in valores) / 2.0
        if escala == 0:
            achados.append(Achado(INFO, "balanco", f"Balanço de {nome}: todos os fluxos são zero."))
            continue
        desbalanco = abs(sum(valores)) / escala
        valor = _fmt_pct(desbalanco, casas=3)
        texto = f"Balanço de {nome}: desbalanço de {valor} (tolerância {tolerancia:.2%})."
        if desbalanco <= tolerancia:
            achados.append(Achado(OK, "balanco", texto))
        else:
            achados.append(
                Achado(
                    PROBLEMA,
                    "balanco",
                    texto,
                    "Confira o sinal dos reports (saída negativa), se todos os contornos de entrada/saída "
                    "estão incluídos e se a solução convergiu.",
                )
            )
    return achados


# --------------------------------------------------------------- utilidades


def _janela(pares: list[tuple[float, float]], c: dict) -> list[tuple[float, float]]:
    n = len(pares)
    tamanho = max(c["pontos_minimos_janela"], math.ceil(c["fracao_janela_final"] * n))
    return pares[-min(n, tamanho):]


def _desvio_padrao(valores: list[float]) -> float:
    media = sum(valores) / len(valores)
    return math.sqrt(sum((v - media) ** 2 for v in valores) / len(valores))


def _inclinacao(xs: list[float], ys: list[float]) -> float:
    """Inclinação por mínimos quadrados (unidades de y por unidade de x)."""
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx


def _fmt_pct(fracao: float, casas: int = 2) -> str:
    """Percentual legível também para valores minúsculos (3.2e-08% em vez de 0.00%)."""
    if fracao == 0 or abs(fracao) >= 10 ** -(casas + 2):
        return f"{fracao:.{casas}%}"
    return f"{fracao * 100:.1e}%"


def _fmt_int(valor) -> str:
    return f"{int(valor):,}".replace(",", ".") if isinstance(valor, (int, float)) else "n/d"
