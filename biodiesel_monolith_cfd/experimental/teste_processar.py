#!/usr/bin/env python3
"""Testes do processador com dados SINTÉTICOS de resposta conhecida. Rodar: python3 teste_processar.py"""
import datetime as dt, glob, math, pathlib, random, subprocess, sys, tempfile, unittest
from openpyxl import Workbook, load_workbook
import montar_planilha as mp, processar as p
from esquema import ABAS, CAB, INICIO, K_ETANOL, M_ETOH, M_TG

G, K, KS, EA = 0.016, 2.0e-6, 4.0e-9, 80e3      # ganho de CaO, constante do CaO, atividade da cerâmica e energia de ativação inventados
DELTA, DP = 3.0, 5.0e-15                         # espessura e difusividade inventadas
LADO, SOLIDO = 1.40, 0.75                        # mm e mm2 da seção da peça
W = G * 0.033e-3 / (29.15e-6 * (4 * .55 * 4 + 4 * LADO))
ETA = p.eta_de(DELTA * 1e-6 * math.sqrt(K * W / (DELTA * 1e-6) / DP))
V = (10 / .887 + 4.755 / .744) * 1e-6

def planilha():
    wb = Workbook(); mp.aba_inicio(wb); mp.aba_gerais(wb); mp.aba_planejar(wb)
    for a in ABAS: mp.aba_dados(wb, a, 2)
    return wb

def por(wb, aba, linhas, ini=0):
    w = wb[ABAS[aba]["titulo"]]; col = {k: j for j, (k, *_) in enumerate(ABAS[aba]["colunas"], 1)}
    for i, r in enumerate(linhas):
        for k, v in r.items(): w.cell(INICIO + ini + i, col[k]).value = v

def cel(wb, aba, k, i=0): return wb[ABAS[aba]["titulo"]].cell(INICIO + i, [c[0] for c in ABAS[aba]["colunas"]].index(k) + 1)
def k_T(T): return K * math.exp(-EA / p.RG * (1 / (T + 273.15) - 1 / 343.15))

def amostras(e, tipo, T=70, tempos=(120, 300, 600, 900, 1300), atraso=0, m=8.0):
    mc = 0 if tipo == "peça pura" else m * 1e-3 * G / (1 + G); taxa = k_T(T) * mc * (ETA if tipo == "peça inteira" else 1) + KS * m * 1e-3 / (1 + (G if mc else 0))
    return [dict(ensaio=e, t=t, X=100 * (1 - math.exp(-taxa / V * 60 * max(t - atraso, 0))), mede="conversão do óleo", metodo="cromatografia", dentro="sim") for t in tempos]

def batel(e, tipo, T=70, **k): return dict(dict(ensaio=e, tipo=tipo, grupo="C00" if tipo == "peça pura" else "C30", m_pecas=8.0, oleo=10.0, etanol=4.755, T=T, rpm=60 if e == "B08" else 120, h_desde=1, fases="uma"), **k)

def pecas():
    base = dict(sal="tetra-hidratado", n_imp=1, n_pecas=50, L=29.15, fora="sim", crua=1.65)
    L = [dict(base, grupo=f"C30-0{i}", conc=30, seca=1.65 * (1 + G * 4.0), calc=1.65 * (1 + G)) for i in (1, 2, 3)]
    return L + [dict(base, grupo="C00-01", conc=0, sal=None, seca=1.65, calc=1.65)]

def completa():
    wb = planilha(); por(wb, "pecas", pecas())
    por(wb, "composicao", [dict(grupo="C00-01", tecnica="FRX", amostra="pó da peça inteira", CaO=0.5), dict(grupo="C30-01", tecnica="FRX", amostra="pó da peça inteira", CaO=100 * (G + .005) / (1 + G))])
    por(wb, "microscopia", [dict(grupo="C30-01", peca="1", posicao="meio", local="canto" if i % 2 else "meio do lado", esp=DELTA, onde="camada na superfície", arquivo="a.tif") for i in range(10)])
    E = [("B01", "peça pura", 70), ("B02", "peça moída", 70), ("B03", "peça inteira", 70), ("B04", "peça moída", 60), ("B05", "peça moída", 65), ("B06", "peça pura", 60), ("B07", "peça pura", 65), ("B08", "peça inteira", 70)]
    por(wb, "bateladas", [batel(*e) for e in E]); por(wb, "amostras", [a for e in E for a in amostras(*e, **({"tempos": (300, 900)} if e[1] == "peça pura" else {}))]); return wb


class Contas(unittest.TestCase):
    def test_massa_fecha(s):
        s.assertLess(abs(sum(p.fluxos().values())), 1e-9); e = p.entrada(9); s.assertAlmostEqual(sum(e.values()), 1, 12); s.assertAlmostEqual(e["Y_TG"], 0.6777, 4)

    def test_geometria_da_peca(s):
        s.assertAlmostEqual(p.area_mm2(.55, .1, 4, 29.15, False) / 100, 2.565, 3); s.assertAlmostEqual(p.solido_mm3(.55, .1, 4, 1), SOLIDO, 9)
        s.assertAlmostEqual(p.area_mm2(.55, .1, 4, 29.15, True) / p.area_mm2(.55, .1, 4, 29.15, False), 1 + 5.6 / 8.8, 9)

    def test_recupera_os_valores_conhecidos(s):
        R = p.processar(completa()); s.assertEqual([x for x in R["problemas"] if x["nivel"] == "ERRO"], []); o = R["parametros"][30.0]; c = next(x for x in o["casos"] if x["T_C"] == 70)
        for achado, certo, tol in ((o["w_kg_m2"], W, 1e-6), (c["k_cat"], K, 1e-3), (c["eta"], ETA, 2e-3), (c["D_p_m2_s"], DP, 2e-2), (c["k_s_m_s"], ETA * K * W, 2e-3), (R["arrhenius"]["Ea_kJ_mol"], EA / 1e3, 5e-3)):
            s.assertLess(abs(achado / certo - 1), tol, (achado, certo))
        s.assertEqual([x["T_C"] for x in o["casos"]], [60, 65, 70]); f = o["casos"][0]; s.assertIn("medida a 70", f["eta_origem"]); s.assertAlmostEqual(f["eta"], p.eta_de(DELTA * 1e-6 * math.sqrt(k_T(60) * W / (DELTA * 1e-6) / DP)), 2)
        s.assertEqual(len([x for x in R["semaforo"] if x["pronto"]]), 9); s.assertIn("limitado pela reação", p.relatorio(R))

    def test_parcial_nao_conta_como_pronto(s):
        wb = planilha(); P = pecas(); por(wb, "pecas", P[:1]); por(wb, "composicao", [dict(grupo="C30-01", tecnica="FRX", amostra="pó da peça inteira", CaO=7.1)]); por(wb, "bateladas", [batel("B02", "peça moída")]); por(wb, "amostras", amostras("B02", "peça moída", tempos=(300, 900)))
        R = p.processar(wb); s.assertEqual([x["situacao"] for x in R["semaforo"][:4]], ["parcial", "parcial", "falta", "parcial"]); m = p.recado(R); s.assertIn("Já dá para usar: fases do líquido na temperatura do ensaio.\n", m); s.assertIn("Próxima medida da lista: carga de CaO", m); s.assertIn("São precisos três", m)

    def test_reator_continuo(s):
        wb = completa(); L = [dict(ensaio=f"R0{i}", grupo="C30", n_pecas=600, d_tubo=20, h_leito=200, V_liq=40, Q=q, razao=9, T_in=70, T_out=69, t=t, X=x0 + d, mede="conversão do óleo") for i, (q, x0) in enumerate(((.25, 40), (.5, 24), (1, 13), (2, 7)), 1) for t, d in ((60, -9), (180, 0), (240, .2), (300, -.2))]
        por(wb, "continuo", L); C = p.processar(wb)["continuo"]; s.assertEqual([round(c["X_pct"]) for c in C], [40, 24, 13, 7]); s.assertTrue(all(c["regime"] for c in C)); s.assertAlmostEqual(C[1]["residencia_min"], 80)
        cel(wb, "continuo", "V_liq").value = 80; s.assertIn("não cabem num leito", str(p.processar(wb)["problemas"]))
        s.assertAlmostEqual(C[1]["u_canal_max_mm_s"], 0.5 * 1000 / 60 / (600 * 29.15 / 200 * 4 * .55 ** 2), 9)

    def test_planilha_vazia(s):
        s.assertEqual(p.faixas([70, 60, 69, 65.5, 71.5]), [[60], [65.5], [69, 70], [71.5]]); R = p.processar(planilha()); s.assertEqual(R["parametros"], {}); s.assertIn("vazia", p.recado(R)); s.assertIn("Ainda não", p.relatorio(R)); s.assertEqual(len(R["problemas"]), 0)


class ErrosComuns(unittest.TestCase):
    """Cada erro que alguém pode cometer precisa gerar o aviso certo, sem derrubar o programa."""
    def caso(s, muda, texto, nivel=None):
        wb = completa(); muda(wb); R = p.processar(wb); achou = [x for x in R["problemas"] if texto.lower() in x["texto"].lower()]
        s.assertTrue(achou, f"não avisou \"{texto}\". Avisos: {[x['texto'] for x in R['problemas']]}"); p.recado(R); p.relatorio(R)
        if nivel: s.assertEqual(achou[0]["nivel"], nivel)
        return R

    def muda(s, aba, k, v, i=0): return lambda wb: setattr(cel(wb, aba, k, i), "value", v)

    def test_pesagem(s):
        M = s.muda
        s.caso(M("pecas", "grupo", dt.datetime(2027, 1, 30)), "virou data", "ERRO"); s.caso(M("pecas", "grupo", "C30-02"), "mais de uma linha", "ERRO")
        s.caso(M("pecas", "crua", None), "falta a massa crua", "FALTA"); s.caso(M("pecas", "crua", 1650), "não bate com o tamanho", "ERRO"); s.caso(M("pecas", "crua", "1,65 g"), "não entendi", "ERRO")
        s.caso(M("pecas", "n_pecas", 5), "não bate com o tamanho", "ERRO"); s.caso(M("pecas", "calc", 1.60), "menor ou igual à crua", "ERRO"); s.caso(M("pecas", "calc", 1.80), "maior que a seca", "ERRO")
        s.caso(M("pecas", "calc", 1.72), "pode não ter terminado", "AVISO"); s.caso(M("pecas", "calc", 1.6615), "úmida", "AVISO"); s.caso(M("pecas", "calc", None), "falta a massa calcinada", "FALTA"); s.caso(M("pecas", "sal", None), "qual nitrato", "FALTA")
        s.caso(M("pecas", "conc", None, 3), "peças puras", "FALTA"); s.caso(M("pecas", "calc", 1.67, 3), "a peça pura mudou", "AVISO"); s.caso(M("pecas", "sal", "sulfato"), "não está entre as opções", "ERRO")

    def test_varias_impregnacoes(s):
        """Com calcinação entre as impregnações sobra mais de 34% da massa. Não é erro, e a planilha não pode acusar."""
        M = s.muda; s.caso(M("pecas", "n_imp", None), "número de impregnações", "FALTA")
        def tres(calc): return lambda wb: (M("pecas", "n_imp", 3)(wb), M("pecas", "calc", calc)(wb))
        wb = completa(); tres(1.72)(wb); s.assertNotIn("pode não ter terminado", str(p.processar(wb)["problemas"])); s.caso(tres(1.6615), "24% ou mais", "AVISO")

    def test_analises(s):
        M = s.muda
        s.caso(M("composicao", "CaO", 7.0, 1), "pode não ser CaO", "AVISO"); s.caso(M("composicao", "CaO", None, 0), "falta analisar a peça pura", "FALTA"); s.caso(M("composicao", "CaO", 140, 1), "não é possível", "ERRO")
        s.caso(M("composicao", "amostra", "superfície", 1), "só na superfície", "AVISO"); s.caso(M("composicao", "grupo", "C77-01", 1), "não está na aba Peças"); s.caso(M("microscopia", "esp", 3000), "não cabe no canal", "ERRO")
        s.caso(M("microscopia", "onde", "dentro da parede"), "dentro da parede", "AVISO"); s.caso(M("microscopia", "esp", None), "São precisas dez", "FALTA")

    def test_bateladas(s):
        M = s.muda
        s.caso(M("bateladas", "T", 85, 1), "fora da faixa"); s.caso(M("bateladas", "perda", 1.0, 1), "perdeu 21% do etanol"); s.caso(M("bateladas", "h_desde", 72, 1), "perde atividade no ar"); s.caso(M("bateladas", "etanol", 47.55, 1), "Conferir as massas")
        s.caso(M("bateladas", "m_pecas", 0.008, 1), "Conferir a unidade", "ERRO"); s.caso(M("bateladas", "m_pecas", 1.5, 1), "de CaO sobre o óleo", "AVISO")
        s.caso(M("bateladas", "oleo", None, 1), "falta a massa de óleo", "FALTA"); s.caso(M("bateladas", "grupo", "C99", 1), "C99"); s.caso(M("bateladas", "tipo", "qualquer", 1), "não está entre as opções", "ERRO"); s.caso(M("bateladas", "tipo", None, 0), "não há ensaio com a peça pura", "FALTA")

    def test_amostras(s):
        M = s.muda
        s.caso(M("amostras", "ensaio", "B99", 2), "não está na aba Bateladas", "ERRO"); s.caso(M("amostras", "X", 130, 3), "não é possível", "ERRO"); s.caso(M("amostras", "metodo", None, 3), "falta o método", "FALTA"); s.caso(M("amostras", "mede", "rendimento em éster", 3), "Usar um só")
        def fracao(wb): [setattr(cel(wb, "amostras", "X", i), "value", cel(wb, "amostras", "X", i).value / 100) for i in range(2, 7)]
        def horas(wb): [setattr(cel(wb, "amostras", "t", i), "value", cel(wb, "amostras", "t", i).value / 60) for i in range(2, 7)]
        def so_final(wb): [setattr(cel(wb, "amostras", "X", i), "value", None) for i in range(2, 6)]
        s.caso(fracao, "como fração"); s.caso(horas, "em horas"); s.caso(so_final, "Só o valor final não dá a velocidade", "FALTA")
        s.caso(lambda wb: por(wb, "amostras", [dict(ensaio="B02", t=1500, X=90, mede="conversão do óleo", metodo="cromatografia", dentro="não")], 40), "Cálcio dissolvido", "AVISO")
        R = s.caso(lambda wb: [setattr(cel(wb, "amostras", "X", i), "value", cel(wb, "amostras", "X", i).value * .5) for i in range(26, 31)], "não está circulando"); c = next(x for x in R["parametros"][30.0]["casos"] if x["T_C"] == 70); s.assertAlmostEqual(c["eta"], ETA, 3); s.assertNotIn("D_p_m2_s", c)
        s.caso(s.muda("bateladas", "fases", "duas", 1), "duas fases"); s.caso(lambda wb: wb["Bateladas"].delete_rows(INICIO + 7), "em outra rotação", "FALTA")
        R = s.caso(lambda wb: por(wb, "amostras", amostras("B02", "peça moída", atraso=100), 2), "engrenar"); b = next(x for x in R["cinetica"] if x["ensaio"] == "B02"); s.assertLess(abs(b["k_cat"] / K - 1), 1e-3)
        s.caso(lambda wb: setattr(cel(wb, "amostras", "X", 4), "value", 2), "o resultado caiu")

    def test_planilha_mexida(s):
        s.caso(lambda wb: wb.remove(wb["Microscopia"]), "aba Microscopia não existe", "ERRO"); w = lambda wb, j, v: setattr(wb["Peças"].cell(CAB, j), "value", v)
        s.caso(lambda wb: w(wb, 9, "Massa crua (mg)"), "unidade da coluna", "ERRO"); s.caso(lambda wb: w(wb, 9, "qualquer"), "falta a coluna", "ERRO"); s.caso(lambda wb: w(wb, 1, "x"), "não achei a linha de títulos", "ERRO")

    def test_medidas_unicas(s):
        def poe(l, v): return lambda wb: setattr(wb["Medidas únicas"].cell(l, 2), "value", v)
        R = s.caso(poe(5, 0), "Abertura do canal: 0 não é possível", "ERRO"); s.assertEqual(R["pesagem"], {}); s.caso(poe(9, -1), "não é possível", "ERRO"); s.caso(poe(6, "0,10 mm"), "não entendi", "ERRO"); s.caso(poe(7, None), "são necessários", "FALTA")

    def test_escritas_equivalentes(s):
        ref = p.processar(completa())["parametros"][30.0]
        def igual(muda):
            wb = completa(); muda(wb); o = p.processar(wb)["parametros"][30.0]; s.assertAlmostEqual(o["w_kg_m2"] / ref["w_kg_m2"], 1, 9); s.assertAlmostEqual(o["casos"][-1]["k_cat"] / ref["casos"][-1]["k_cat"], 1, 9)
        M = s.muda
        igual(M("pecas", "crua", "1,65")); igual(M("pecas", "crua", " 1.65 ")); igual(M("pecas", "grupo", "c30 - 1")); igual(M("pecas", "fora", "SIM")); igual(M("bateladas", "grupo", "c30", 1)); igual(M("bateladas", "tipo", "Pó", 1)); igual(M("amostras", "ensaio", "b2", 2)); igual(M("amostras", "X", "3,5%", 50))
        igual(lambda wb: wb["Peças"].insert_rows(INICIO, 3)); igual(lambda wb: wb["Amostras"].insert_cols(3)); igual(lambda wb: setattr(wb["Peças"], "title", "pecas"))

    def test_nao_com_e_sem_acento(s):
        w = []
        for v in ("não", "nao", "N"):
            wb = completa(); [setattr(cel(wb, "pecas", "fora", i), "value", v) for i in range(3)]; w.append(p.processar(wb)["parametros"][30.0]["w_kg_m2"])
        s.assertEqual(len(set(w)), 1); s.assertAlmostEqual(w[0] / W, 1 + 5.6 / 8.8, 6)

    def test_linha_descartada_nao_entra(s):
        wb = completa(); cel(wb, "pecas", "crua").value = 1650; cel(wb, "pecas", "usar").value = "não"; R = p.processar(wb); s.assertNotIn("não bate", str(R["problemas"])); s.assertEqual(R["pesagem"][30.0]["w_kg_m2"]["n"], 2)

    def test_lixo_aleatorio_nao_derruba(s):
        rnd = random.Random(2027); lixo = [None, "", " ", "abc", -1, 0, 1e9, 1e-12, "1,2,3", "3.000,5", True, dt.datetime(2027, 1, 30), "não sei", "#N/A", "#REF!", float("nan"), "C30", "é", 42, "12/01", "=A1"]
        nomes = [(a, k) for a in ABAS for k, *_ in ABAS[a]["colunas"]]
        for _ in range(200):
            wb = completa()
            for _ in range(rnd.randint(1, 25)): a, k = rnd.choice(nomes); cel(wb, a, k, rnd.randint(0, 12)).value = rnd.choice(lixo)
            for _ in range(rnd.randint(0, 3)): wb["Medidas únicas"].cell(rnd.randint(5, 15), rnd.randint(1, 4)).value = rnd.choice(lixo)
            R = p.processar(wb); p.recado(R); p.relatorio(R)


class PlanilhaContraProcessador(unittest.TestCase):
    """As fórmulas da planilha e o processador fazem a mesma conta por caminhos diferentes. Têm de concordar."""
    def test_formulas(s):
        rec = glob.glob("/root/.claude/skills/synced/*/xlsx/scripts/recalc.py")
        if not rec: s.skipTest("sem LibreOffice para recalcular")
        with tempfile.TemporaryDirectory() as d:
            f = str(pathlib.Path(d) / "x.xlsx"); mp.montar(f); wb = load_workbook(f); c = completa()
            for a in ABAS:
                for l in c[ABAS[a]["titulo"]].iter_rows(min_row=INICIO, max_col=len(ABAS[a]["colunas"])):
                    for x in l:
                        if x.value is not None: wb[ABAS[a]["titulo"]].cell(x.row, x.column).value = x.value
            cel(wb, "pecas", "grupo", 4).value = "C20-01"; por(wb, "pecas", [dict(pecas()[0], grupo="C10-01", conc=10, n_imp=3, seca=1.683, calc=1.6673)], 5); cel(wb, "amostras", "X", 3).value = "21,5"; wb.save(f); r = subprocess.run([sys.executable, rec[0], f, "50"], capture_output=True, text=True); s.assertIn('"total_errors": 0', r.stdout); w = load_workbook(f, data_only=True)
            le = lambda a, k, i=0: w[ABAS[a]["titulo"]][f"{mp.LETRA[a][k]}{INICIO + i}"].value; R = p.processar(f); b = {x["ensaio"]: x for x in R["cinetica"]}
            s.assertAlmostEqual(le("pecas", "ganho"), 100 * G, 9); s.assertAlmostEqual(le("pecas", "carga") / (1e3 * R["pesagem"][30.0]["w_kg_m2"]["media"]), 1, 9); s.assertAlmostEqual(le("pecas", "sobra"), 25, 6)
            s.assertAlmostEqual(le("bateladas", "CaO", 1) / b["B02"]["m_CaO_g"], 1, 9); s.assertAlmostEqual(le("bateladas", "razao", 1) / b["B02"]["razao"], 1, 9); s.assertAlmostEqual(le("bateladas", "V", 1) / (1e6 * b["B02"]["V_m3"]), 1, 9); s.assertAlmostEqual(le("bateladas", "pct", 1) / b["B02"]["CaO_oleo_pct"], 1, 9)
            s.assertAlmostEqual(le("composicao", "g_analise", 1) / (100 * R["composicao"][30.0]["ganho"]), 1, 9); s.assertAlmostEqual(le("composicao", "g_balanca", 1), 100 * G, 9)
            s.assertEqual([le("pecas", "sit", i) for i in range(6)], ["OK"] * 4 + ["Falta a concentração da solução", "OK"]); s.assertGreater(le("pecas", "sobra", 5), 50); s.assertNotIn("C10-01", str(R["problemas"])); s.assertEqual([le("composicao", "sit", i) for i in range(2)], ["OK", "OK"]); s.assertEqual(le("microscopia", "sit", 9), "OK")
            s.assertEqual([le("bateladas", "sit", i) for i in range(8)], ["OK", "Falta completar as amostras: 4 de 5"] + ["OK"] * 6); s.assertEqual(le("amostras", "sit", 2), "OK"); s.assertIn("digite só o número", le("amostras", "sit", 3))
            ini = {l[0]: l for l in w["Leia primeiro"].iter_rows(values_only=True) if l[0]}
            s.assertEqual([ini[k][2] for k in ("Peças impregnadas pesadas", "Peças puras pesadas", "Teor de CaO", "Espessura da camada", "Batelada com peça moída", "Batelada com peça inteira", "Batelada com peça pura", "Cálcio dissolvido", "Reator contínuo")], [4, 1, 2, 10, 2, 2, 3, 0, 0])
            s.assertEqual(ini["Peças"][2:6], (6, 5, 1, 0)); s.assertEqual(ini["Antes de começar, digite 1,5 ao lado"][2], "Falta fazer o teste")
            pl = w["Planejar"]; mc = 8 * 1.6 / 101.6; v = 10 / .887 + pl["B12"].value / .744; s.assertAlmostEqual(pl["B12"].value, 10 / M_TG * 9 * M_ETOH, 9); s.assertAlmostEqual(pl["B14"].value, mc, 9); s.assertAlmostEqual(pl["B17"].value, 100 * 8000 / 33 * 4 * .55 ** 2 * 29.15e-3 / v, 6)
            s.assertAlmostEqual(pl["F9"].value, 100 * (1 - math.exp(-K_ETANOL[0] * 1e3 * mc / v * 8 * 3600)), 6); s.assertTrue(pl["A19"].value.startswith("OK: em 8 h a conversão deve ficar entre 22% e 52%"), pl["A19"].value)

if __name__ == "__main__": unittest.main(verbosity=1)
