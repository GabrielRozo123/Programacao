"""Relatório em PowerPoint a partir do resumo + check-up.

Com --modelo, usa um .pptx da empresa como base (layouts, cores, logo). Os
slides do modelo são descartados, menos os de encerramento ("Obrigado!"), que
vão para o fim. Os layouts são escolhidos automaticamente (ver _preparar_modelo)
ou pelo nome, com --layout-capa / --layout-conteudo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Optional

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Emu, Inches, Pt

from . import graficos
from .checkup import ATENCAO, GRAVIDADE, INFO, OK, PROBLEMA, Achado, veredito
from .esquema import Resumo

_CORES_NIVEL = {
    OK: RGBColor(0x2E, 0x7D, 0x32),
    INFO: RGBColor(0x55, 0x65, 0x75),
    ATENCAO: RGBColor(0xB2, 0x6A, 0x00),
    PROBLEMA: RGBColor(0xC6, 0x28, 0x28),
}
_LINHAS_POR_TABELA = 12


def gerar_pptx(
    resumo: Resumo,
    achados: list[Achado],
    caminho: str | Path,
    modelo: Optional[str | Path] = None,
    titulo: Optional[str] = None,
    subtitulo: Optional[str] = None,
    criterios: Optional[dict] = None,
    layout_capa: Optional[str] = None,
    layout_conteudo: Optional[str] = None,
) -> Path:
    caminho = Path(caminho)
    prs = Presentation(str(modelo)) if modelo else Presentation()
    if not modelo:
        prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    layouts = _preparar_modelo(prs, layout_capa, layout_conteudo)

    pasta_img = caminho.with_suffix("").parent / (caminho.stem + "_imagens")
    imagens = graficos.gerar_todos(resumo, pasta_img, criterios)

    # 1. Capa
    _capa(prs, layouts.capa, titulo or f"Resultados: {resumo.nome}",
          subtitulo or f"Gerado pelo CAEKit em {date.today():%d/%m/%Y}")

    # 2. Setup
    linhas = []
    for regiao in resumo.regioes:
        for contorno in regiao.contornos:
            linhas.append([regiao.nome, contorno.nome, contorno.tipo])
    for i, bloco in enumerate(_blocos(linhas) or [[]]):
        sufixo = f" ({i + 1})" if len(linhas) > _LINHAS_POR_TABELA else ""
        slide = _slide_titulo(prs, layouts.conteudo, "Regiões e contornos" + sufixo, "Setup")
        _tabela(prs, slide, ["Região", "Contorno", "Tipo"], bloco or [["-", "-", "-"]])

    modelos = [[c.nome, ", ".join(c.modelos) or "-"] for c in resumo.continuos]
    slide = _slide_titulo(prs, layouts.conteudo, "Física e malha", "Setup")
    info = modelos + [
        ["Células", _fmt(resumo.malha.get("n_celulas"))],
        ["Iteração", _fmt(resumo.simulacao.get("iteracao"))],
        ["Regime", "transiente" if resumo.transiente else "permanente"],
    ]
    _tabela(prs, slide, ["Item", "Descrição"], info, larguras=(0.3, 0.7))

    # 3. Convergência
    for img in imagens["residuos"]:
        _slide_imagem(prs, layouts.conteudo, "Resíduos", img, "Convergência")
    for img, serie in zip(imagens["monitores"], resumo.monitores):
        _slide_imagem(prs, layouts.conteudo, serie.nome, img, "Convergência: monitores")

    # 4. Resultados
    valores = [[r.nome, _fmt(r.valor), r.unidade] for r in resumo.relatorios]
    for i, bloco in enumerate(_blocos(valores)):
        sufixo = f" ({i + 1})" if len(valores) > _LINHAS_POR_TABELA else ""
        slide = _slide_titulo(prs, layouts.conteudo, "Resultados" + sufixo, "Reports")
        _tabela(prs, slide, ["Grandeza", "Valor", "Unidade"], bloco, larguras=(0.55, 0.25, 0.2))

    for nome, img in imagens["perfis"]:
        _slide_imagem(prs, layouts.conteudo, nome, img, "Resultados: perfis")

    # 5. Cenas (quando exportadas com -Dcaekit.cenas=true)
    for cena in resumo.cenas:
        _slide_imagem(prs, layouts.conteudo, cena.nome, cena.arquivo, "Cenas")

    # 6. Check-up
    # mostra o que precisa de atenção + os balanços (evidência importante mesmo quando OK)
    relevantes = [a for a in achados if a.nivel != OK or a.regra == "balanco"] or achados
    relevantes = sorted(relevantes, key=lambda a: -GRAVIDADE[a.nivel])
    linhas_chk = [[a.nivel, a.regra, a.mensagem] for a in relevantes]
    for i, bloco in enumerate(_blocos(linhas_chk) or [[]]):
        slide = _slide_titulo(prs, layouts.conteudo, f"Check-up automático: {veredito(achados)}", "Check-up")
        tabela = _tabela(prs, slide, ["Nível", "Regra", "Achado"], bloco or [[OK, "-", "Nenhum achado"]],
                         larguras=(0.12, 0.13, 0.75), fonte=11)
        for lin, dados in enumerate(bloco, start=1):
            celula = tabela.cell(lin, 0)
            for p in celula.text_frame.paragraphs:
                for run in p.runs:
                    run.font.bold = True
                    run.font.color.rgb = _CORES_NIVEL.get(dados[0], _CORES_NIVEL[INFO])

    # 7. Slides de encerramento do modelo ("Obrigado!") vão para o fim
    lista = prs.slides._sldIdLst
    for sld in layouts.finais:
        lista.remove(sld)
        lista.append(sld)

    caminho.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(caminho))
    return caminho


# ---------------------------------------------------------------- auxiliares

_TITULO, _TITULO_CENTRAL = 1, 3  # PP_PLACEHOLDER.TITLE / CENTER_TITLE
_PALAVRAS_ENCERRAMENTO = ("obrigad", "thank you", "dúvidas")


@dataclass
class _Layouts:
    capa: object
    conteudo: object
    finais: list = field(default_factory=list)


def _preparar_modelo(prs, nome_capa: Optional[str], nome_conteudo: Optional[str]) -> _Layouts:
    """Escolhe os layouts e limpa os slides do modelo.

    Sem nomes explícitos, segue a intenção de quem fez o modelo: a capa é o layout
    do 1º slide, e o conteúdo é o layout com título mais usado nos demais slides.
    Slides de encerramento ("Obrigado!") são mantidos e vão para o fim.
    """
    todos = [l for m in prs.slide_masters for l in m.slide_layouts]
    slides = list(prs.slides)

    def por_nome(nome):
        usados = [s.slide_layout for s in slides]
        for l in usados + todos:
            if l.name.strip().lower() == nome.strip().lower():
                return l
        disponiveis = sorted({l.name for l in todos})
        raise ValueError(f"Layout '{nome}' não existe no modelo. Disponíveis: {disponiveis}")

    if nome_capa:
        capa = por_nome(nome_capa)
    elif slides:
        capa = slides[0].slide_layout
    else:
        capa = next((l for l in todos if any(p.placeholder_format.type == _TITULO_CENTRAL for p in l.placeholders)),
                    todos[0])

    if nome_conteudo:
        conteudo = por_nome(nome_conteudo)
    else:
        # Conta por NOME: o mesmo layout costuma existir em vários masters.
        # Dentro do nome vencedor, usa o arquivo de layout mais usado.
        por_nome_uso: dict = {}
        for s in slides[1:]:
            l = s.slide_layout
            if _tem_titulo(l) and l.name != capa.name and not _eh_encerramento(s):
                arquivos = por_nome_uso.setdefault(l.name, {})
                arquivos.setdefault(str(l.part.partname), [l, 0])[1] += 1
        if por_nome_uso:
            nome = max(por_nome_uso, key=lambda n: sum(c for _, c in por_nome_uso[n].values()))
            conteudo = max(por_nome_uso[nome].values(), key=lambda par: par[1])[0]
        else:
            conteudo = _layout_titulo(todos)

    finais = []
    lista = prs.slides._sldIdLst
    for s, sld in zip(slides, list(lista)):
        if s is not slides[0] and _eh_encerramento(s):
            s._element.attrib.pop("show", None)  # o modelo pode deixá-lo oculto
            finais.append(sld)
            continue
        prs.part.drop_rel(sld.rId)
        lista.remove(sld)
    # renumera slide1..N: os slides novos não podem colidir com os nomes dos mantidos
    prs.part.rename_slide_parts([sld.rId for sld in lista])
    return _Layouts(capa, conteudo, finais)


def _tem_titulo(layout) -> bool:
    return any(p.placeholder_format.type in (_TITULO, _TITULO_CENTRAL) for p in layout.placeholders)


def _eh_encerramento(slide) -> bool:
    texto = " ".join(sh.text_frame.text for sh in slide.shapes if sh.has_text_frame).lower()
    return any(p in texto for p in _PALAVRAS_ENCERRAMENTO)


def _layout_titulo(layouts):
    """Layout com título e o mínimo de outros placeholders (equivale a 'Somente título')."""
    preferidos = ("title only", "somente título", "apenas título", "só título")
    for layout in layouts:
        if layout.name.strip().lower() in preferidos:
            return layout
    candidatos = [l for l in layouts if _tem_titulo(l)] or list(layouts)
    return min(candidatos, key=lambda l: len(l.placeholders))


def _capa(prs, layout, titulo: str, subtitulo: str) -> None:
    slide = prs.slides.add_slide(layout)
    if slide.shapes.title is not None:
        slide.shapes.title.text = titulo
    usado = False
    for ph in list(slide.placeholders):
        if ph.placeholder_format.idx == 0:
            continue
        if not usado and ph.has_text_frame:
            ph.text_frame.text = subtitulo
            usado = True
        else:
            ph._element.getparent().remove(ph._element)


def _eh_faixa(ph, slide) -> bool:
    """Placeholder de texto pequeno logo abaixo do título (faixa de subtítulo/seção)."""
    return (ph.has_text_frame and ph.height is not None and ph.top is not None
            and ph.height <= Inches(0.8) and ph.top <= Inches(2.0))


def _slide_titulo(prs, layout, titulo: str, secao: Optional[str] = None):
    slide = prs.slides.add_slide(layout)
    if slide.shapes.title is not None:
        slide.shapes.title.text = titulo
    faixa_usada = False
    for ph in list(slide.placeholders):
        if ph.placeholder_format.idx == 0:
            continue
        if secao and not faixa_usada and _eh_faixa(ph, slide):
            ph.text_frame.text = secao
            faixa_usada = True
            continue
        ph._element.getparent().remove(ph._element)  # remove placeholders vazios
    return slide


def _area_conteudo(prs, slide):
    margem = Inches(0.5)
    topo = Inches(1.4)
    for forma in slide.placeholders:  # título e faixa de seção
        if forma.top is not None and forma.height is not None and forma.top < Inches(2.5):
            topo = max(topo, Emu(forma.top + forma.height + Inches(0.2)))
    return margem, topo, prs.slide_width - 2 * margem, prs.slide_height - topo - Inches(0.4)


def _slide_imagem(prs, layout, titulo: str, imagem: Path, secao: Optional[str] = None) -> None:
    slide = _slide_titulo(prs, layout, titulo, secao)
    esq, topo, larg, alt = _area_conteudo(prs, slide)
    figura = slide.shapes.add_picture(str(imagem), esq, topo)
    escala = min(larg / figura.width, alt / figura.height)
    figura.width, figura.height = int(figura.width * escala), int(figura.height * escala)
    figura.left = int(esq + (larg - figura.width) / 2)


def _tabela(prs, slide, cabecalho, linhas, larguras=None, fonte=12):
    esq, topo, larg, _ = _area_conteudo(prs, slide)
    altura = Inches(0.4) * (len(linhas) + 1)
    forma = slide.shapes.add_table(len(linhas) + 1, len(cabecalho), esq, topo, larg, altura)
    tabela = forma.table
    larguras = larguras or [1 / len(cabecalho)] * len(cabecalho)
    for j, fracao in enumerate(larguras):
        tabela.columns[j].width = int(larg * fracao)
    for j, texto in enumerate(cabecalho):
        _texto_celula(tabela.cell(0, j), texto, fonte, negrito=True)
    for i, linha in enumerate(linhas, start=1):
        for j, texto in enumerate(linha):
            _texto_celula(tabela.cell(i, j), str(texto), fonte)
    return tabela


def _texto_celula(celula, texto, fonte, negrito=False):
    celula.text = texto
    for p in celula.text_frame.paragraphs:
        for run in p.runs:
            run.font.size = Pt(fonte)
            run.font.bold = negrito


def _blocos(linhas: list) -> list[list]:
    return [linhas[i:i + _LINHAS_POR_TABELA] for i in range(0, len(linhas), _LINHAS_POR_TABELA)]


def _fmt(valor) -> str:
    if valor is None:
        return "n/d"
    if isinstance(valor, int) or (isinstance(valor, float) and valor.is_integer() and abs(valor) >= 1000):
        return f"{int(valor):,}".replace(",", ".")
    if isinstance(valor, float):
        return f"{valor:.4g}"
    return str(valor)
