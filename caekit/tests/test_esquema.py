import json

import pytest

from caekit import esquema


def test_csv_residuos_uma_coluna_x(tmp_path):
    arq = tmp_path / "r.csv"
    arq.write_text('"Iteration","Continuity","X-momentum"\n1,1.0,1.0\n2,0.1,\n3,0.01,0.02\n')
    series = esquema.ler_csv_star(arq)
    assert [s.nome for s in series] == ["Continuity", "X-momentum"]
    assert series[0].y == [1.0, 0.1, 0.01]
    assert series[1].x == [1.0, 3.0]  # célula vazia ignorada


def test_csv_monitores_em_pares_e_nome_curto(tmp_path):
    arq = tmp_path / "m.csv"
    arq.write_text('"Iteration","Dp Monitor: Dp (Pa)","Iteration","Q Monitor: Q (kg/s)"\n1,10,1,0.5\n2,11,2,0.6\n')
    series = esquema.ler_csv_star(arq)
    assert [s.nome for s in series] == ["Dp (Pa)", "Q (kg/s)"]
    assert series[1].y == [0.5, 0.6]


def test_carregar_exemplo(exemplos):
    resumo = esquema.carregar(exemplos / "tubo_convergido")
    assert resumo.nome == "tubo_convergido"
    assert len(resumo.residuos) == 6
    assert len(resumo.monitores) == 2
    assert not resumo.transiente
    assert resumo.relatorio("Vazao Entrada").valor == 1.25


def test_formato_errado(tmp_path):
    (tmp_path / "resumo.json").write_text(json.dumps({"formato": "outro/9"}))
    with pytest.raises(ValueError):
        esquema.carregar(tmp_path)


def test_transiente_por_solver():
    r = esquema.Resumo(simulacao={"solvers": ["ImplicitUnsteadySolver"], "tempo_fisico_s": 0.0})
    assert r.transiente
