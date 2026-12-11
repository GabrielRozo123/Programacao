import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "exemplos"))


import pytest


@pytest.fixture(scope="session")
def exemplos(tmp_path_factory):
    """Gera os casos sintéticos numa pasta temporária (não depende do que está commitado)."""
    import gerar_exemplos

    pasta = tmp_path_factory.mktemp("exemplos")
    gerar_exemplos.tubo_convergido(pasta / "tubo_convergido")
    gerar_exemplos.tanque_nao_convergido(pasta / "tanque_nao_convergido")
    return pasta
