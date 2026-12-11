from pptx import Presentation

from caekit import batch, checkup, cli, esquema, relatorio


def test_pptx(exemplos, tmp_path):
    resumo = esquema.carregar(exemplos / "tanque_nao_convergido")
    achados = checkup.rodar_checkup(resumo)
    saida = relatorio.gerar_pptx(resumo, achados, tmp_path / "rel.pptx", titulo="Teste")
    prs = Presentation(str(saida))
    titulos = [s.shapes.title.text for s in prs.slides if s.shapes.title is not None]
    assert titulos[0] == "Teste"
    assert "Resíduos" in titulos
    assert any(t.startswith("Check-up automático") for t in titulos)


def test_pptx_com_modelo_remove_slides_do_modelo(exemplos, tmp_path):
    modelo = Presentation()
    modelo.slides.add_slide(modelo.slide_layouts[0]).shapes.title.text = "slide do modelo"
    modelo.save(str(tmp_path / "modelo.pptx"))
    resumo = esquema.carregar(exemplos / "tubo_convergido")
    saida = relatorio.gerar_pptx(resumo, [], tmp_path / "rel.pptx", modelo=tmp_path / "modelo.pptx")
    textos = [s.shapes.title.text for s in Presentation(str(saida)).slides if s.shapes.title is not None]
    assert "slide do modelo" not in textos


def test_modelo_layout_mais_usado_e_encerramento(exemplos, tmp_path):
    modelo = Presentation()
    capa, titulo_conteudo, so_titulo = modelo.slide_layouts[0], modelo.slide_layouts[1], modelo.slide_layouts[5]
    modelo.slides.add_slide(capa).shapes.title.text = "capa do modelo"
    for _ in range(2):
        modelo.slides.add_slide(so_titulo).shapes.title.text = "exemplo"
    modelo.slides.add_slide(titulo_conteudo).shapes.title.text = "outro"
    fim = modelo.slides.add_slide(so_titulo)
    fim.shapes.title.text = "Obrigado!"
    fim._element.set("show", "0")  # oculto no modelo
    modelo.save(str(tmp_path / "modelo.pptx"))

    resumo = esquema.carregar(exemplos / "tubo_convergido")
    saida = relatorio.gerar_pptx(resumo, [], tmp_path / "rel.pptx", modelo=tmp_path / "modelo.pptx")
    slides = list(Presentation(str(saida)).slides)
    assert slides[0].slide_layout.name == capa.name
    assert all(s.slide_layout.name == so_titulo.name for s in slides[1:])  # o mais usado
    assert slides[-1].shapes.title.text == "Obrigado!"
    assert slides[-1]._element.get("show") is None
    assert sum(s.shapes.title.text == "Obrigado!" for s in slides) == 1
    nomes = [str(s.part.partname) for s in slides]
    assert len(nomes) == len(set(nomes))  # sem partes duplicadas no zip


def test_layout_inexistente(exemplos, tmp_path):
    import pytest

    resumo = esquema.carregar(exemplos / "tubo_convergido")
    with pytest.raises(ValueError, match="Disponíveis"):
        relatorio.gerar_pptx(resumo, [], tmp_path / "r.pptx", layout_conteudo="Nao Existe")


def test_comando_batch(tmp_path):
    cmd = batch.montar_comando(tmp_path / "caso.sim", propriedades={"caekit.saida": "out", "a": "1"},
                               starccm="starccm+", np=4)
    assert cmd[:3] == ["starccm+", "-np", "4"]
    assert cmd[cmd.index("-batch") + 1].endswith("ExtrairResumo.java")
    assert cmd.count("-jvmargs") == 2 and "-Da=1" in cmd
    assert cmd[-1].endswith("caso.sim")


def test_comando_batch_simulacao_nova():
    cmd = batch.montar_comando(None, starccm="starccm+")
    assert cmd[1:3] == ["-new", "-batch"]


def test_cli_codigo_de_saida(exemplos):
    assert cli.main(["checkup", str(exemplos / "tubo_convergido")]) == 0
    tanque = exemplos / "tanque_nao_convergido"
    assert cli.main(["checkup", str(tanque), "--criterios", str(tanque / "criterios.json")]) == 2


def test_cli_ignorar(exemplos, capsys):
    tanque = exemplos / "tanque_nao_convergido"
    # sem o monitor de temperatura e sem o balanço de massa, sobra só ATENCAO
    codigo = cli.main(["checkup", str(tanque), "--ignorar", "Temperatura*"])
    assert codigo == 1
    assert "Ignorados (2)" in capsys.readouterr().err  # monitor e report de mesmo nome


def test_rodar_ponta_a_ponta_com_star_falso(tmp_path, exemplos):
    """'caekit rodar' com um starccm+ falso: confere o comando, o caekit.properties
    ao lado da macro (caminho com espaço e acento) e o check-up/relatório no final."""
    import json, os, shutil, stat, sys
    falso = tmp_path / "starccm_falso.py"
    falso.write_text(
        f"#!{sys.executable}\n"
        "import sys, shutil, pathlib, json\n"
        "a = sys.argv[1:]\n"
        "macro = pathlib.Path(a[a.index('-batch') + 1])\n"
        "assert '-jvmargs' not in a and a[-1].endswith('.sim')\n"
        "props = dict(l.split('=', 1) for l in (macro.parent / 'caekit.properties').read_text(encoding='utf-8').splitlines()\n"
        "             if l and not l.startswith('#'))\n"
        "saida = pathlib.Path(props['caekit.saida'].encode().decode('unicode_escape'))\n"
        f"shutil.copytree({str(exemplos / 'tubo_convergido')!r}, saida, dirs_exist_ok=True)\n"
    )
    falso.chmod(falso.stat().st_mode | stat.S_IEXEC)
    pasta = tmp_path / "Área de Trabalho"
    pasta.mkdir()
    sim = pasta / "caso 1.sim"
    sim.write_text("")
    rel = tmp_path / "rel.pptx"
    codigo = cli.main(["rodar", str(sim), "--starccm", str(falso), "--relatorio", str(rel)])
    saida = pasta / "caso 1_caekit"
    assert codigo == 0
    assert (saida / "_macro" / "ExtrairResumo.java").is_file()
    assert (saida / "checkup.md").is_file() and rel.is_file()


def test_linha_windows_bat_preserva_aspas():
    cmd = [r"C:\Program Files\Siemens\x\starccm+.bat", "-batch", r"C:\Projetos\Cliente X\_macro\M.java",
           r"C:\Projetos\Cliente X\caso.sim"]
    linha = batch.linha_windows_bat(cmd)
    assert linha.startswith('cmd.exe /d /s /c ""C:\\Program Files') and linha.endswith('caso.sim""')
    assert '"C:\\Projetos\\Cliente X\\caso.sim"' in linha
