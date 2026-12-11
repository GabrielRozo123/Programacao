"""Compila as macros com stubs do STAR e roda contra simulações falsas.

Valida a lógica das macros (reflexão, tolerância a falhas, JSON, CSV, criação de
reports) e a compatibilidade com o leitor Python. Os nomes da API real foram
validados à parte, rodando no STAR-CCM+ 2602 (ver README).
"""

import shutil
import subprocess
from pathlib import Path

import pytest

from caekit import batch, esquema

AQUI = Path(__file__).parent / "java"

pytestmark = pytest.mark.skipif(not (shutil.which("javac") and shutil.which("java")), reason="JDK ausente")


@pytest.fixture(scope="module")
def classes(tmp_path_factory):
    destino = tmp_path_factory.mktemp("classes")
    fontes = [str(p) for p in (AQUI / "stubs").rglob("*.java")]
    fontes += [str(p) for p in batch.MACROS.glob("*.java")]
    fontes += [str(AQUI / "HarnessExtrator.java"), str(AQUI / "HarnessPreparar.java")]
    r = subprocess.run(["javac", "-Xlint:all", "-Werror", "-d", str(destino), *fontes], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return destino


def _java(classes, *args, cwd=None, props=()):
    cmd = ["java", *[f"-D{p}" for p in props], "-cp", str(classes), *args]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


def test_extrator_ponta_a_ponta(classes, tmp_path):
    saida = tmp_path / "saida"
    _java(classes, "HarnessExtrator", str(saida), cwd=tmp_path)

    resumo = esquema.carregar(saida)
    assert resumo.nome == 'tubo "teste"'
    assert resumo.simulacao["iteracao"] == 1500
    assert resumo.simulacao["solvers"] == ["SegregatedFlowSolver"]
    assert resumo.malha["n_celulas"] == 123456
    assert [c.nome for c in resumo.regioes[0].contornos] == ["entrada", "saida", "Default"]
    assert resumo.regioes[0].contornos[0].tipo == "Velocity Inlet"
    assert resumo.continuos[0].modelos == ["Segregated Flow", "K-Epsilon Turbulence"]
    assert resumo.relatorio("Vazao Saida").valor == -1.249
    assert resumo.relatorio("Report Quebrado").valor is None
    assert [s.nome for s in resumo.residuos] == ["Continuity", "X-momentum"]
    assert resumo.cenas == []  # cenas desligadas por padrão
    # falhas viram avisos, não interrompem a extração
    assert any("RelatorioQueFalha" in a for a in resumo.avisos_extracao)
    assert any("Plot / Estranho" in a for a in resumo.avisos_extracao)


def test_extrator_le_caekit_properties(classes, tmp_path):
    (tmp_path / "caekit.properties").write_text("caekit.cenas = true\ncaekit.cena_largura=1200\n")
    saida = tmp_path / "saida"
    # -D na linha de comando prevalece sobre o arquivo
    saida_java = _java(classes, "HarnessExtrator", str(saida), cwd=tmp_path, props=["caekit.cena_altura=700"])
    assert "opcoes lidas de" in saida_java

    resumo = esquema.carregar(saida)
    (cena,) = resumo.cenas
    assert cena.nome == "Vector Scene 1"
    assert cena.arquivo.read_text() == "png 1200x700"


def _preparar(classes, energia: bool):
    linhas = _java(classes, "HarnessPreparar", str(energia).lower()).splitlines()
    reports = [l.split("|")[1:] for l in linhas if l.startswith("REPORT|")]
    monitores = [l.split("|")[1] for l in linhas if l.startswith("MONITOR|")]
    graficos = [l.split("|")[1:] for l in linhas if l.startswith("PLOT|")]
    return reports, monitores, graficos, "\n".join(linhas)


def test_preparar_caso_com_energia(classes):
    reports, monitores, graficos, log = _preparar(classes, energia=True)
    nomes = [r[1] for r in reports]
    # 'Outlet' existe nas duas regiões: o rótulo ganha o nome da região
    assert nomes == [
        "CAE Vazao Inlet", "CAE Pressao Inlet", "CAE Temperatura Inlet",
        "CAE Vazao Fluido Outlet", "CAE Pressao Fluido Outlet", "CAE Temperatura Fluido Outlet",
        "CAE Vazao Solido Outlet", "CAE Pressao Solido Outlet", "CAE Temperatura Solido Outlet",
    ]
    tipos = {r[1]: (r[0], r[2], r[3]) for r in reports}
    assert tipos["CAE Vazao Inlet"] == ("MassFlowReport", "Inlet", "null")
    assert tipos["CAE Pressao Inlet"] == ("AreaAverageReport", "Inlet", "Pressure")
    assert tipos["CAE Temperatura Fluido Outlet"] == ("MassFlowAverageReport", "Outlet", "Temperature")
    assert monitores == nomes  # um monitor por report, sem duplicar na 2ª execução
    # createMonitorAndPlot não criou gráfico: a macro cria e nomeia um por monitor
    assert graficos == [[f"{n} Monitor Plot", f"{n} Monitor"] for n in nomes]
    assert "ja existiam (mantidos)" in log
    assert "AVISO" not in log


def test_preparar_caso_sem_energia(classes):
    reports, _, _, log = _preparar(classes, energia=False)
    assert len(reports) == 6
    assert not any(r[1].startswith("CAE Temperatura") for r in reports)
    assert "sem modelo de energia" in log
