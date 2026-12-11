"""Relatório em PowerPoint a partir do resumo + check-up.

Com --modelo, usa um .pptx da empresa como base (layouts, cores, logo): os
slides existentes no modelo são removidos e só os layouts são aproveitados.
"""

from __future__ import annotations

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
) -> Path:
    caminho = Path(caminho)
    prs = Presentation(str(modelo)) if modelo else Presentation()
    if modelo:
        _remover_slides(prs)
    else:
        prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)

    pasta_img = caminho.with_suffix("").parent / (caminho.stem + "_imagens")
    imagens = graficos.gerar_todos(resumo, pasta_img, criterios)

    # 1. Capa
    capa = prs.slides.add_slide(prs.slide_layouts[0])
    if capa.shapes.title is not None:
        capa.shapes.title.text = titulo or f"Resultados: {resumo.nome}"
    if len(capa.placeholders) > 1:
        capa.placeholders[1].text = subtitulo or f"Gerado pelo CAEKit em {date.today():%d/%m/%Y}"

    # 2. Setup
    linhas = []
    for regiao in resumo.regioes:
        for contorno in regiao.contornos:
            linhas.append([regiao.nome, contorno.nome, contorno.tipo])
    for i, bloco in enumerate(_blocos(linhas) or [[]]):
        sufixo = f" ({i + 1})" if len(linhas) > _LINHAS_POR_TABELA else ""
        slide = _slide_titulo(prs, "Setup: regiões e contornos" + sufixo)
        _tabela(prs, slide, ["Região", "Contorno", "Tipo"], bloco or [["-", "-", "-"]])

    modelos = [[c.nome, ", ".join(c.modelos) or "-"] for c in resumo.continuos]
    slide = _slide_titulo(prs, "Setup: física e malha")
    info = modelos + [
        ["Células", _fmt(resumo.malha.get("n_celulas"))],
        ["Iteração", _fmt(resumo.simulacao.get("iteracao"))],
        ["Regime", "transiente" if resumo.transiente else "permanente"],
    ]
    _tabela(prs, slide, ["Item", "Descrição"], info, larguras=(0.3, 0.7))

    # 3. Convergência
    for img in imagens["residuos"]:
        _slide_imagem(prs, "Convergência: resíduos", img)
    for img, serie in zip(imagens["monitores"], resumo.monitores):
        _slide_imagem(prs, f"Monitor: {serie.nome}", img)

    # 4. Resultados
    valores = [[r.nome, _fmt(r.valor), r.unidade] for r in resumo.relatorios]
    for i, bloco in enumerate(_blocos(valores)):
        sufixo = f" ({i + 1})" if len(valores) > _LINHAS_POR_TABELA else ""
        slide = _slide_titulo(prs, "Resultados" + sufixo)
        _tabela(prs, slide, ["Grandeza", "Valor", "Unidade"], bloco, larguras=(0.55, 0.25, 0.2))

    # 5. Cenas (quando exportadas com -Dcaekit.cenas=true)
    for cena in resumo.cenas:
        _slide_imagem(prs, cena.nome, cena.arquivo)

    # 6. Check-up
    relevantes = [a for a in achados if a.nivel != OK] or achados
    relevantes = sorted(relevantes, key=lambda a: -GRAVIDADE[a.nivel])
    linhas_chk = [[a.nivel, a.regra, a.mensagem] for a in relevantes]
    for i, bloco in enumerate(_blocos(linhas_chk) or [[]]):
        slide = _slide_titulo(prs, f"Check-up automático: {veredito(achados)}")
        tabela = _tabela(prs, slide, ["Nível", "Regra", "Achado"], bloco or [[OK, "-", "Nenhum achado"]],
                         larguras=(0.12, 0.13, 0.75), fonte=11)
        for lin, dados in enumerate(bloco, start=1):
            celula = tabela.cell(lin, 0)
            for p in celula.text_frame.paragraphs:
                for run in p.runs:
                    run.font.bold = True
                    run.font.color.rgb = _CORES_NIVEL.get(dados[0], _CORES_NIVEL[INFO])

    caminho.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(caminho))
    return caminho


# ---------------------------------------------------------------- auxiliares


def _remover_slides(prs) -> None:
    lista = prs.slides._sldIdLst
    for sld in list(lista):
        prs.part.drop_rel(sld.rId)
        lista.remove(sld)


def _layout_titulo(prs):
    """Layout com título e o mínimo de outros placeholders (equivale a 'Somente título')."""
    preferidos = ("title only", "somente título", "apenas título", "só título")
    for layout in prs.slide_layouts:
        if layout.name.strip().lower() in preferidos:
            return layout
    candidatos = [l for l in prs.slide_layouts if any(p.placeholder_format.type == 1 for p in l.placeholders)]
    candidatos = candidatos or list(prs.slide_layouts)
    return min(candidatos, key=lambda l: len(l.placeholders))


def _slide_titulo(prs, titulo: str):
    slide = prs.slides.add_slide(_layout_titulo(prs))
    if slide.shapes.title is not None:
        slide.shapes.title.text = titulo
    for ph in list(slide.placeholders):  # remove placeholders vazios que sobrarem
        if ph.placeholder_format.idx != 0:
            ph._element.getparent().remove(ph._element)
    return slide


def _area_conteudo(prs, slide):
    margem = Inches(0.5)
    topo = Inches(1.4)
    if slide.shapes.title is not None:
        t = slide.shapes.title
        topo = max(topo, Emu(t.top + t.height + Inches(0.15)))
    return margem, topo, prs.slide_width - 2 * margem, prs.slide_height - topo - Inches(0.4)


def _slide_imagem(prs, titulo: str, imagem: Path) -> None:
    slide = _slide_titulo(prs, titulo)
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
