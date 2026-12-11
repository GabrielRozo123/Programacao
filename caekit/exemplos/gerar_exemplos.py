"""Gera dois casos sintéticos no formato que a macro ExtrairResumo.java produz.

    tubo_convergido/          resíduos caem 4+ décadas, monitores estáveis, balanço fecha
    tanque_nao_convergido/    resíduo estagnado, outro oscilando, monitor variando,
                              contorno 'Default' esquecido, balanço de massa aberto

Rode:  python exemplos/gerar_exemplos.py
"""

from __future__ import annotations

import csv
import json
import math
import random
from pathlib import Path

AQUI = Path(__file__).parent


def _gravar_csv(caminho: Path, cabecalho: list[str], linhas: list[list[float]]) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, quoting=csv.QUOTE_NONNUMERIC)
        w.writerow(cabecalho)
        w.writerows(linhas)


def _resumo(nome, iteracao, regioes, modelos, n_celulas, relatorios, graficos):
    return {
        "formato": "caekit-resumo/1",
        "simulacao": {
            "nome": nome,
            "arquivo": f"C:\\projetos\\{nome}.sim",
            "data_extracao": "2026-12-11T10:00:00",
            "iteracao": iteracao,
            "tempo_fisico_s": 0.0,
            "solvers": ["SegregatedFlowSolver", "KEpsilonTurbSolver"],
        },
        "regioes": regioes,
        "continuos": [{"nome": "Physics 1", "tipo": "PhysicsContinuum", "modelos": modelos, "modelos_classes": []}],
        "malha": {"representacao": "Volume Mesh", "n_celulas": n_celulas},
        "relatorios": relatorios,
        "graficos": graficos,
        "cenas": [],
        "avisos_extracao": [],
    }


def tubo_convergido(pasta: Path) -> None:
    rnd = random.Random(1)
    n = 1500
    its = list(range(1, n + 1))
    nomes = ["Continuity", "X-momentum", "Y-momentum", "Z-momentum", "Tke", "Tdr"]
    linhas = []
    for i in its:
        linha = [float(i)]
        for k, _ in enumerate(nomes):
            decaimento = 10 ** (-4.5 * (1 - math.exp(-i / 350)) - 0.2 * k)
            linha.append(decaimento * (1 + 0.15 * rnd.uniform(-1, 1)))
        linhas.append(linha)
    _gravar_csv(pasta / "graficos" / "Residuals.csv", ["Iteration"] + nomes, linhas)

    # Plot com duas curvas no formato de pares (x, y) por série
    mon = []
    for i in its:
        dp = 1850 * (1 - 0.6 * math.exp(-i / 200)) + rnd.uniform(-1, 1)
        q = 1.25 * (1 - 0.4 * math.exp(-i / 150)) + rnd.uniform(-1e-4, 1e-4)
        mon.append([float(i), dp, float(i), q])
    _gravar_csv(
        pasta / "graficos" / "Monitores.csv",
        ["Iteration", "Queda de Pressao Monitor: Queda de Pressao (Pa)", "Iteration", "Vazao Saida Monitor: Vazao Saida (kg/s)"],
        mon,
    )
    regioes = [{"nome": "Fluido", "tipo": "Region", "continuo": "Physics 1", "contornos": [
        {"nome": "entrada", "tipo": "Mass Flow Inlet"},
        {"nome": "saida", "tipo": "Pressure Outlet"},
        {"nome": "parede", "tipo": "Wall"},
    ]}]
    relatorios = [
        {"nome": "Vazao Entrada", "tipo": "MassFlowReport", "valor": 1.25, "unidade": "kg/s"},
        {"nome": "Vazao Saida", "tipo": "MassFlowReport", "valor": -1.2499, "unidade": "kg/s"},
        {"nome": "Queda de Pressao", "tipo": "PressureDropReport", "valor": 1850.3, "unidade": "Pa"},
    ]
    graficos = [
        {"nome": "Residuals", "tipo": "ResidualPlot", "arquivo": "graficos/Residuals.csv"},
        {"nome": "Monitores", "tipo": "MonitorPlot", "arquivo": "graficos/Monitores.csv"},
    ]
    resumo = _resumo("tubo_convergido", n, regioes, ["Three Dimensional", "Steady", "Segregated Flow",
                     "Constant Density", "K-Epsilon Turbulence"], 842_311, relatorios, graficos)
    (pasta / "resumo.json").write_text(json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8")
    (pasta / "criterios.json").write_text(json.dumps({"balancos": [
        {"nome": "massa", "relatorios": ["Vazao Entrada", "Vazao Saida"], "tolerancia": 0.005}]}, indent=2),
        encoding="utf-8")


def tanque_nao_convergido(pasta: Path) -> None:
    rnd = random.Random(2)
    n = 2000
    its = list(range(1, n + 1))
    nomes = ["Continuity", "X-momentum", "Energy"]
    linhas = []
    for i in its:
        cont = 10 ** (-2.0 * (1 - math.exp(-i / 150))) * (1 + 0.1 * rnd.uniform(-1, 1))  # estagna em 1e-2
        xmom = 10 ** (-2.5 * (1 - math.exp(-i / 150)) + 0.6 * math.sin(i / 15))           # oscila
        ener = 10 ** (-5.0 * (1 - math.exp(-i / 300)))                                     # converge
        linhas.append([float(i), cont, xmom, ener])
    _gravar_csv(pasta / "graficos" / "Residuals.csv", ["Iteration"] + nomes, linhas)

    mon = [[float(i), 350 + 8 * math.sin(i / 40) * (1 - math.exp(-i / 300))] for i in its]
    _gravar_csv(pasta / "graficos" / "Temperatura_Saida.csv",
                ["Iteration", "Temperatura Saida Monitor: Temperatura Saida (K)"], mon)
    regioes = [{"nome": "Tanque", "tipo": "Region", "continuo": "Physics 1", "contornos": [
        {"nome": "entrada_quente", "tipo": "Velocity Inlet"},
        {"nome": "saida", "tipo": "Pressure Outlet"},
        {"nome": "Default", "tipo": "Wall"},
    ]}]
    relatorios = [
        {"nome": "Vazao Entrada", "tipo": "MassFlowReport", "valor": 0.80, "unidade": "kg/s"},
        {"nome": "Vazao Saida", "tipo": "MassFlowReport", "valor": -0.74, "unidade": "kg/s"},
        {"nome": "Temperatura Saida", "tipo": "SurfaceAverageReport", "valor": 351.2, "unidade": "K"},
    ]
    graficos = [
        {"nome": "Residuals", "tipo": "ResidualPlot", "arquivo": "graficos/Residuals.csv"},
        {"nome": "Temperatura Saida Monitor Plot", "tipo": "MonitorPlot", "arquivo": "graficos/Temperatura_Saida.csv"},
    ]
    resumo = _resumo("tanque_nao_convergido", n, regioes, ["Three Dimensional", "Steady", "Segregated Flow",
                     "Segregated Fluid Temperature", "Realizable K-Epsilon Two-Layer"], 1_204_877, relatorios, graficos)
    (pasta / "resumo.json").write_text(json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8")
    (pasta / "criterios.json").write_text(json.dumps({"balancos": [
        {"nome": "massa", "relatorios": ["Vazao Entrada", "Vazao Saida"], "tolerancia": 0.005}]}, indent=2),
        encoding="utf-8")


if __name__ == "__main__":
    tubo_convergido(AQUI / "tubo_convergido")
    tanque_nao_convergido(AQUI / "tanque_nao_convergido")
    print("Exemplos gerados em", AQUI)
