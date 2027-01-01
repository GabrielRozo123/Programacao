#!/usr/bin/env python3
"""Testes do processador com dados SINTÉTICOS de resposta conhecida. Rodar: python3 teste_processar.py"""
import math, pathlib, tempfile, unittest
import processar as p

K, W_REAL, DELTA, DP = 4.0e-5, 6.0e-3, 20e-6, 2.0e-12   # valores inventados para o teste
AREA = (4 * 4 * 0.55 + 4 * 1.40) * 29.15 * 1e-6           # peça de 2 x 2 canais, com as faces externas

def grava(d, nome, linhas): (pathlib.Path(d) / nome).write_text("# sintético\n" + "\n".join(linhas), encoding="utf-8")
def pesagem(linhas): return ["peca;concentracao;sal;n_impregnacoes;abertura_mm;parede_mm;comprimento_mm;n_canais;faces_externas;m_crua_g;m_seca_g;m_calcinada_g;observacao"] + linhas
def batel(linhas): return ["ensaio;forma;concentracao;T_C;razao_molar;volume_mL;massa_CaO_g;rotacao_rpm;tempo_min;conversao_pct;metodo;observacao"] + linhas
def serie(forma, k, T=65, tempos=(15, 30, 60, 90, 120)):
    kobs = k * 0.5e-3 / 50e-6          # m_CaO = 0,5 g em 50 mL
    return [f"E;{forma};30;{T};9;50;0,5;100;{t};{100 * (1 - math.exp(-kobs * 60 * t)):.6f};cromatografia;".replace(".", ",") for t in tempos]

class T(unittest.TestCase):
    def setUp(s): s.t = tempfile.TemporaryDirectory(); s.d = s.t.name
    def tearDown(s): s.t.cleanup()
    def textos(s, R): return " | ".join(x["texto"] for x in R["problemas"])

    def test_massa_fecha(s):
        s.assertLess(abs(sum(p.fluxos().values())), 1e-9); e = p.entrada(9); s.assertAlmostEqual(sum(e.values()), 1, 12); s.assertAlmostEqual(e["Y_TG"], 0.6777, 4)

    def test_area_da_peca(s):
        s.assertAlmostEqual(p.area_peca(.55, .1, 29.15, 4, False) * 1e4, 2.565, 3)   # valor do registro, só por dentro
        s.assertAlmostEqual(p.area_peca(.55, .1, 29.15, 4, True) / p.area_peca(.55, .1, 29.15, 4, False), 1 + 5.6 / 8.8, 6)

    def test_sem_dados_nao_quebra(s):
        R = p.processar(s.d); s.assertEqual(R["parametros"], {}); p.relatorio(R)

    def test_recupera_parametros_conhecidos(s):
        m = W_REAL * AREA * 1e3
        grava(s.d, "pesagem.csv", pesagem([f"P{i};30;tetrahidratado;1;0,55;0,10;29,15;4;sim;2,0000;{2 + 4 * m:.8f};{2 + m:.8f};" for i in range(3)]))
        grava(s.d, "microscopia.csv", ["peca;concentracao;local;espessura_um;observacao"] + ["P1;30;superficie;20;"] * 10)
        eta = p.eta_de(DELTA * math.sqrt(K * W_REAL / DELTA / DP))
        grava(s.d, "batelada.csv", batel(serie("po", K) + serie("peca", K * eta)))
        o = p.processar(s.d)["parametros"]["30"]
        s.assertAlmostEqual(o["w_kg_m2"] / W_REAL, 1, 3); s.assertAlmostEqual(o["eta"] / eta, 1, 3); s.assertAlmostEqual(o["D_p_m2_s"] / DP, 1, 2)

    def test_sem_calcinacao_vira_estimativa(s):
        grava(s.d, "pesagem.csv", pesagem(["P1;30;tetrahidratado;1;0,55;0,10;29,15;4;sim;2,0;2,1332;;"])); R = p.processar(s.d)
        a, b = R["pesagem"]["30"]["w_kg_m2"]["faixa"]; s.assertAlmostEqual(a / b, 164.088 / 236.149, 6); s.assertIn("sem massa calcinada", s.textos(R)); s.assertIsNone(R["parametros"]["30"]["w_kg_m2"])

    def test_erros_sao_apontados(s):
        grava(s.d, "pesagem.csv", pesagem(["P1;30;anidro;1;0,55;0,10;29,15;4;sim;2,0;2,1;1,9;", "P2;30;anidro;1;0,55;0,10;29,15;4;sim;2,0;2,1;2,2;"]))
        grava(s.d, "batelada.csv", batel(["E;peca;30;80;9;50;0,5;100;60;120;;"])); t = s.textos(p.processar(s.d))
        for x in ("menor ou igual à crua", "não pode aumentar", "fora de 0 a 100", "fora da faixa prevista", "método de quantificação"): s.assertIn(x, t)

    def test_so_peca_avisa_dupla_contagem(s):
        grava(s.d, "batelada.csv", batel(serie("peca", K))); t = s.textos(p.processar(s.d)); s.assertIn("duas vezes", t); s.assertIn("branco", t)

    def test_branco_e_descontado(s):
        grava(s.d, "batelada.csv", batel(serie("po", K) + serie("branco", K / 10))); B = p.processar(s.d)["cinetica"]; s.assertAlmostEqual(B[0]["k_cat_m3_kg_s"] / (0.9 * K), 1, 3)

    def test_rendimento_final_nao_e_cinetica(s):
        grava(s.d, "batelada.csv", batel(serie("po", K, tempos=(120,)))); s.assertIn("não fornece cinética", s.textos(p.processar(s.d)))

    def test_arrhenius(s):
        k = lambda T: 1.0 * math.exp(-50e3 / p.RG / (T + 273.15)) * 5e3; grava(s.d, "batelada.csv", batel(sum((serie("po", k(T), T) for T in (60, 65, 70)), [])))
        s.assertAlmostEqual(p.processar(s.d)["arrhenius"]["Ea_kJ_mol"], 50, 1)

    def test_composicao_contra_pesagem(s):
        grava(s.d, "pesagem.csv", pesagem([f"P{i};30;anidro;1;0,55;0,10;29,15;4;sim;2,0;2,3;2,1332;" for i in range(3)]))
        grava(s.d, "composicao.csv", ["peca;concentracao;tecnica;CaO_pct;desvio_pct;n_pontos;observacao", "P0;pura;FRX;0,5;;;", "P1;30;FRX;3,0;;;"]); s.assertIn("pode não ser CaO", s.textos(p.processar(s.d)))

if __name__ == "__main__": unittest.main(verbosity=1)
