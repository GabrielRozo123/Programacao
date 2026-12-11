from pptx import Presentation

from caekit import batch, checkup, cli, esquema, relatorio


def test_pptx(exemplos, tmp_path):
    resumo = esquema.carregar(exemplos / "tanque_nao_convergido")
    achados = checkup.rodar_checkup(resumo)
    saida = relatorio.gerar_pptx(resumo, achados, tmp_path / "rel.pptx", titulo="Teste")
    prs = Presentation(str(saida))
    titulos = [s.shapes.title.text for s in prs.slides if s.shapes.title is not None]
    assert titulos[0] == "Teste"
    assert "Convergência: resíduos" in titulos
    assert any(t.startswith("Check-up automático") for t in titulos)


def test_pptx_com_modelo_remove_slides_do_modelo(exemplos, tmp_path):
    modelo = Presentation()
    modelo.slides.add_slide(modelo.slide_layouts[0]).shapes.title.text = "slide do modelo"
    modelo.save(str(tmp_path / "modelo.pptx"))
    resumo = esquema.carregar(exemplos / "tubo_convergido")
    saida = relatorio.gerar_pptx(resumo, [], tmp_path / "rel.pptx", modelo=tmp_path / "modelo.pptx")
    textos = [s.shapes.title.text for s in Presentation(str(saida)).slides if s.shapes.title is not None]
    assert "slide do modelo" not in textos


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
