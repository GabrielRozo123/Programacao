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


# Cabeçalhos copiados de exportações reais do STAR-CCM+ 2602 (tutorial Backward Facing Step)
def test_csv_residuos_formato_real(tmp_path):
    arq = tmp_path / "Residuals.csv"
    arq.write_text('"Iteration","Continuity: Residual","Tke: Residual"\n1.0,1.0,1.0\n2.0,0.93,6.7E-1\n')
    series = esquema.ler_csv_star(arq)
    assert [s.nome for s in series] == ["Continuity", "Tke"]
    assert all(esquema.eh_historico(s) for s in series)


def test_csv_perfil_xy_formato_real(tmp_path):
    arq = tmp_path / "Nusselt_Number.csv"
    arq.write_text('"Backward Facing Step: Step Bottom: Direction [1,0,0] (m)",'
                   '"Backward Facing Step: Step Bottom: NusseltNumber"\n0.05,18.4\n0.15,15.1\n')
    (serie,) = esquema.ler_csv_star(arq, grafico="Nusselt Number")
    assert serie.nome == "Step Bottom: NusseltNumber"
    assert serie.x == [0.05, 0.15]
    assert not esquema.eh_historico(serie)


def test_csv_perfil_xy_varias_curvas(tmp_path):
    arq = tmp_path / "xy.csv"
    arq.write_text('"R: A: Direction [1,0,0] (m)","R: A: T (K)","R: B: Direction [1,0,0] (m)","R: B: T (K)"\n'
                   '0,300,0,310\n1,301,1,311\n')
    series = esquema.ler_csv_star(arq)
    assert [s.nome for s in series] == ["A: T (K)", "B: T (K)"]
    assert series[1].y == [310.0, 311.0]


def test_report_com_tempo_no_nome_nao_vira_eixo(tmp_path):
    arq = tmp_path / "m.csv"
    arq.write_text('"Iteration","Tempo de Residencia Monitor: Tempo de Residencia (s)"\n1,2.0\n2,2.1\n')
    (serie,) = esquema.ler_csv_star(arq)
    assert serie.nome == "Tempo de Residencia (s)"


def test_perfis_separados_dos_monitores(tmp_path):
    graficos = tmp_path / "graficos"
    graficos.mkdir()
    (graficos / "r.csv").write_text('"Iteration","Continuity: Residual"\n1,1\n2,0.1\n')
    (graficos / "p.csv").write_text('"R: W: Direction [1,0,0] (m)","R: W: Nu"\n0,1\n1,2\n')
    (tmp_path / "resumo.json").write_text(json.dumps({
        "formato": esquema.FORMATO, "simulacao": {},
        "graficos": [{"nome": "Residuals", "tipo": "ResidualPlot", "arquivo": "graficos/r.csv"},
                     {"nome": "Nusselt", "tipo": "Cartesian2DPlot", "arquivo": "graficos/p.csv"}]}))
    resumo = esquema.carregar(tmp_path)
    assert len(resumo.residuos) == 1 and len(resumo.perfis) == 1 and not resumo.monitores


def test_filtrar(exemplos):
    resumo = esquema.carregar(exemplos / "tubo_convergido")
    removidos = esquema.filtrar(resumo, ["queda*", "VAZAO ENTRADA"])
    assert "Queda de Pressao (Pa)" in removidos and "Vazao Entrada" in removidos
    assert [s.nome for s in resumo.monitores] == ["Vazao Saida (kg/s)"]
    assert resumo.relatorio("Vazao Entrada") is None


def test_csv_monitor_plot_formato_real(tmp_path):
    # cabeçalho real do STAR 2602 (gráfico criado pelo PrepararCaso via createMonitorPlot)
    arq = tmp_path / "CAE_Vazao_Outlet_Monitor_Plot.csv"
    arq.write_text('"Iteration","CAE Vazao Outlet Monitor: CAE Vazao Outlet Monitor (kg/s)"\n'
                   "1501.0,10.669312169429991\n1502.0,10.669312396484065\n")
    (s,) = esquema.ler_csv_star(arq)
    assert esquema.eh_historico(s)
    assert s.x == [1501.0, 1502.0] and s.y[0] == 10.669312169429991
    assert esquema.nome_curto(s.nome) == "CAE Vazao Outlet Monitor (kg/s)"
