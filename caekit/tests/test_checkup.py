import math

from caekit import checkup, esquema
from caekit.checkup import ATENCAO, OK, PROBLEMA


def _resumo(residuos=(), monitores=(), **kw):
    return esquema.Resumo(simulacao=kw.pop("simulacao", {}), residuos=list(residuos), monitores=list(monitores), **kw)


def _serie(nome, f, n=1000):
    xs = [float(i) for i in range(1, n + 1)]
    return esquema.Serie(nome, xs, [f(x) for x in xs])


def _achados(resumo, regra, **criterios):
    return [a for a in checkup.rodar_checkup(resumo, criterios) if a.regra == regra]


def test_residuo_convergido():
    r = _resumo([_serie("Continuity", lambda i: 10 ** (-4 * i / 1000))], [_serie("Q", lambda i: 1.0)])
    (a,) = _achados(r, "residuos")
    assert a.nivel == OK


def test_residuo_estagnado():
    r = _resumo([_serie("Continuity", lambda i: max(10 ** (-i / 100), 1e-2))], [_serie("Q", lambda i: 1.0)])
    (a,) = _achados(r, "residuos")
    assert a.nivel == ATENCAO and "estagnado" in a.mensagem


def test_residuo_oscilando():
    r = _resumo([_serie("X", lambda i: 10 ** (-1.5 + 0.6 * math.sin(i / 10)))], [_serie("Q", lambda i: 1.0)])
    (a,) = _achados(r, "residuos")
    assert "oscilando" in a.mensagem


def test_residuo_caindo_limpo_nao_e_oscilacao():
    # cai 2.5 décadas em linha reta: não atingiu o critério, mas não é oscilação
    r = _resumo([_serie("X", lambda i: 10 ** (-2.5 * i / 1000))], [_serie("Q", lambda i: 1.0)])
    (a,) = _achados(r, "residuos")
    assert "ainda caindo" in a.mensagem


def test_monitor_niveis():
    estavel = _serie("A", lambda i: 100.0 + 0.001 * math.sin(i))
    variando = _serie("B", lambda i: 100.0 + 2.0 * math.sin(i / 5))
    muito = _serie("C", lambda i: 100.0 + 20.0 * math.sin(i / 5))
    niveis = [a.nivel for a in _achados(_resumo(monitores=[estavel, variando, muito]), "monitores")]
    assert niveis == [OK, ATENCAO, PROBLEMA]


def test_monitor_com_media_perto_de_zero():
    # sustentação de corpo simétrico: partiu de 50, hoje oscila em ±1e-4 em torno de 0
    sustentacao = _serie("Lift", lambda i: 50 * math.exp(-i / 50) + 1e-4 * math.sin(i))
    zerado = _serie("Pressao saida", lambda i: 0.0)
    a, b = _achados(_resumo(monitores=[sustentacao, zerado]), "monitores")
    assert a.nivel == OK and "maior |valor|" in a.mensagem
    assert b.nivel == OK


def test_variacao_minuscula_nao_aparece_como_zero():
    (a,) = _achados(_resumo(monitores=[_serie("T", lambda i: 300 + 1e-8 * math.sin(i))]), "monitores")
    assert "0.00%" not in a.mensagem and "e-" in a.mensagem


def test_sem_monitores_alerta():
    (a,) = _achados(_resumo(), "monitores")
    assert a.nivel == ATENCAO


def test_transiente_nao_cobra_queda_de_residuo():
    r = _resumo([_serie("X", lambda i: 0.1)], [_serie("Q", lambda i: 100 + 20 * math.sin(i / 5))],
                simulacao={"solvers": ["ImplicitUnsteadySolver"]})
    assert all(a.nivel == checkup.INFO for a in checkup.rodar_checkup(r))


def test_balanco():
    rels = [esquema.Relatorio("in", 1.0), esquema.Relatorio("out", -0.999)]
    r = _resumo(relatorios=rels)
    b = {"nome": "massa", "relatorios": ["in", "out"], "tolerancia": 0.005}
    (a,) = _achados(r, "balanco", balancos=[b])
    assert a.nivel == OK
    rels[1].valor = -0.9
    (a,) = _achados(r, "balanco", balancos=[b])
    assert a.nivel == PROBLEMA
    (a,) = _achados(r, "balanco", balancos=[dict(b, relatorios=["in", "nao_existe"])])
    assert a.nivel == ATENCAO


def test_contorno_default():
    reg = esquema.Regiao("Fluido", contornos=[esquema.Contorno("Default", "Wall"), esquema.Contorno("in", "Inlet")])
    achados = _achados(_resumo(regioes=[reg]), "contornos")
    assert len(achados) == 1 and achados[0].nivel == ATENCAO


def test_exemplos_ponta_a_ponta(exemplos):
    for caso, esperado in [("tubo_convergido", OK), ("tanque_nao_convergido", PROBLEMA)]:
        resumo = esquema.carregar(exemplos / caso)
        criterios = checkup.carregar_criterios(exemplos / caso / "criterios.json")
        assert checkup.veredito(checkup.rodar_checkup(resumo, criterios)) == esperado


def test_criterio_desconhecido(tmp_path):
    import pytest
    arq = tmp_path / "c.json"
    arq.write_text('{"queda_minima_ordem": 3}')
    with pytest.raises(ValueError):
        checkup.carregar_criterios(arq)


def test_balanco_automatico_com_reports_do_preparar_caso():
    rels = [esquema.Relatorio("CAE Vazao Inlet", -1.0), esquema.Relatorio("CAE Vazao Outlet", 0.9995),
            esquema.Relatorio("CAE Pressao Inlet", 101.0)]
    (a,) = _achados(_resumo(relatorios=rels), "balanco")
    assert a.nivel == OK and "automático" in a.mensagem
    rels[1].valor = 1.0 - 4e-10  # como no tutorial real: não pode aparecer como "0.000%"
    (a,) = _achados(_resumo(relatorios=rels), "balanco")
    assert "e-08%" in a.mensagem
    rels[1].valor = 0.95
    (a,) = _achados(_resumo(relatorios=rels), "balanco")
    assert a.nivel == PROBLEMA
    assert _achados(_resumo(relatorios=rels), "balanco", balanco_automatico=False) == []


def test_balanco_automatico_nao_duplica_o_configurado():
    rels = [esquema.Relatorio("CAE Vazao Inlet", -1.0), esquema.Relatorio("CAE Vazao Outlet", 1.0)]
    b = {"nome": "massa", "relatorios": ["CAE Vazao Inlet", "CAE Vazao Outlet"]}
    assert len(_achados(_resumo(relatorios=rels), "balanco", balancos=[b])) == 1
