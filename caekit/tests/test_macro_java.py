"""Compila a macro com stubs do STAR e roda contra uma simulação falsa.

Valida a lógica da macro (reflexão, tolerância a falhas, JSON, CSV) e a
compatibilidade com o leitor Python. NÃO valida os nomes da API real do
STAR-CCM+: isso só rodando na instalação.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

from caekit import batch, esquema

AQUI = Path(__file__).parent / "java"

pytestmark = pytest.mark.skipif(not (shutil.which("javac") and shutil.which("java")), reason="JDK ausente")


def test_macro_ponta_a_ponta(tmp_path):
    classes = tmp_path / "classes"
    fontes = [*map(str, (AQUI / "stubs" / "star" / "common").glob("*.java")),
              str(batch.MACRO_EXTRACAO), str(AQUI / "HarnessExtrator.java")]
    subprocess.run(["javac", "-d", str(classes), *fontes], check=True, capture_output=True)
    saida = tmp_path / "saida"
    subprocess.run(["java", "-cp", str(classes), "HarnessExtrator", str(saida)], check=True, capture_output=True)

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
    # falhas viram avisos, não interrompem a extração
    assert any("Report Quebrado" in a or "RelatorioQueFalha" in a for a in resumo.avisos_extracao)
    assert any("Plot / Estranho" in a for a in resumo.avisos_extracao)
