"""Colunas da planilha do laboratório e constantes do modelo.

Fonte única: a planilha (montar_planilha.py), o processador (processar.py) e os testes leem daqui.
Mudou uma coluna aqui, rode montar_planilha.py e teste_processar.py.
"""
import datetime as dt

CAB, EXEMPLO, INICIO = 4, 5, 6          # linhas do cabeçalho, do exemplo e do primeiro dado

# Massas molares, kg/kmol. A do éster etílico fecha a massa da reação exatamente.
M_TG, M_ETOH, M_GL, M_CAO = 872.00, 46.069, 92.094, 56.077
M_FAEE = (M_TG + 3 * M_ETOH - M_GL) / 3
SAL = {"anidro": 164.088, "tetra-hidratado": 236.149}          # Ca(NO3)2

# Constante do CaO em pó com etanol, m3/(kg s), estimada de rendimentos finais a 70 °C publicados.
# Serve para planejar o ensaio. O valor do modelo sai da batelada do laboratório.
K_ETANOL = (1.2e-6, 3.6e-6)
FONTE_K = ("Estimada de três trabalhos com etanol e CaO a 70 °C: Watcharathamrongkul et al. (2010), "
           "Guebara (UNESP, 2021) e Đokić-Stojanović et al. (2019). Será trocada pelo valor medido aqui.")

SIMNAO = ("sim", "não")
TIPOS = ("peça inteira", "peça moída", "peça pura", "sem peça")
MEDE = ("conversão do óleo", "rendimento em éster")
FASES = ("uma", "duas", "não deu para ver")
METODOS = ("cromatografia", "titulação", "densidade", "viscosidade", "índice de refração", "outro")

# (chave, título da coluna, tipo, exemplo, largura). Tipo: cod, num, txt, data ou lista de opções.
ABAS = {
    "pecas": dict(titulo="Peças", linhas=60, ajuda="Uma linha por grupo de peças pesadas juntas. Mesmo grupo nas três pesagens: crua, seca e calcinada. Com várias impregnações, a massa seca é a da última.", colunas=[
        ("grupo", "Grupo", "cod", "C30-01", 11),
        ("data", "Data", "data", dt.date(2027, 1, 11), 11),
        ("conc", "Nitrato na solução (g em 50 mL)", "num", 30, 13),
        ("sal", "Sal usado", tuple(SAL), "tetra-hidratado", 15),
        ("n_imp", "Impregnações", "num", 1, 15),
        ("n_pecas", "Peças no grupo", "num", 50, 9),
        ("L", "Comprimento médio (mm)", "num", 29.15, 13),
        ("fora", "Mergulhada inteira?", SIMNAO, "sim", 12),
        ("crua", "Massa crua (g)", "num", 1.6450, 10),
        ("seca", "Massa seca (g)", "num", 1.7546, 10),
        ("calc", "Massa calcinada (g)", "num", 1.6710, 11),
        ("T_calc", "Calcinação (°C)", "num", 700, 11),
        ("h_calc", "Tempo de calcinação (h)", "num", 4, 12),
        ("usar", "Usar na conta?", SIMNAO, "sim", 10),
        ("obs", "Observação", "txt", "", 28)]),
    "composicao": dict(titulo="Composição", linhas=40, ajuda="Uma linha por amostra analisada. Inclua sempre a peça pura (C00): a cerâmica já tem um pouco de cálcio.", colunas=[
        ("grupo", "Grupo", "cod", "C30-01", 11),
        ("tecnica", "Técnica", ("FRX", "EDS", "titulação"), "FRX", 11),
        ("amostra", "O que foi analisado", ("pó da peça inteira", "seção cortada", "superfície"), "pó da peça inteira", 19),
        ("CaO", "CaO (% em massa)", "num", 2.1, 11),
        ("desvio", "Desvio (%)", "num", 0.2, 10),
        ("n", "Pontos medidos", "num", 3, 10),
        ("arquivo", "Arquivo do laudo", "txt", "C30-01_FRX.pdf", 22),
        ("obs", "Observação", "txt", "", 28)]),
    "microscopia": dict(titulo="Microscopia", linhas=200, ajuda="Uma linha por medida de espessura. Dez ou mais por concentração, no meio dos lados e nos cantos do canal.", colunas=[
        ("grupo", "Grupo", "cod", "C30-01", 11),
        ("peca", "Peça nº", "txt", "1", 9),
        ("posicao", "Posição no comprimento", ("ponta", "meio"), "meio", 14),
        ("local", "Local na seção", ("meio do lado", "canto"), "canto", 14),
        ("esp", "Espessura da camada (µm)", "num", 2.4, 13),
        ("onde", "Onde está o cálcio", ("camada na superfície", "dentro da parede", "nos dois"), "camada na superfície", 20),
        ("arquivo", "Arquivo da imagem", "txt", "C30-01_p1_canto_2000x.tif", 27),
        ("obs", "Observação", "txt", "", 28)]),
    "bateladas": dict(titulo="Bateladas", linhas=40, ajuda="Uma linha por ensaio. As amostras de cada tempo vão na aba Amostras, com o mesmo código.", colunas=[
        ("ensaio", "Ensaio", "cod", "B01", 9),
        ("data", "Data", "data", dt.date(2027, 1, 25), 11),
        ("tipo", "O que foi no balão", TIPOS, "peça moída", 14),
        ("grupo", "Grupo ou concentração", "cod", "C30", 13),
        ("m_pecas", "Massa de peças (g)", "num", 8.0, 10),
        ("oleo", "Óleo (g)", "num", 10.0, 9),
        ("etanol", "Etanol (g)", "num", 4.75, 9),
        ("T", "Temperatura no líquido (°C)", "num", 70, 13),
        ("rpm", "Rotação (rpm)", "num", 120, 10),
        ("h_desde", "Horas desde a calcinação", "num", 2, 13),
        ("perda", "Etanol perdido (g)", "num", 0.1, 10),
        ("fases", "Fases no líquido quente", FASES, "uma", 15),
        ("usar", "Usar na conta?", SIMNAO, "sim", 10),
        ("obs", "Observação", "txt", "", 28)]),
    "amostras": dict(titulo="Amostras", linhas=300, ajuda="Uma linha por amostra. Cinco tempos ou mais por ensaio, com resultado abaixo de 80%.", colunas=[
        ("ensaio", "Ensaio", "cod", "B01", 9),
        ("t", "Tempo (min)", "num", 120, 9),
        ("X", "Resultado (%)", "num", 21.5, 10),
        ("mede", "O que o resultado mede", MEDE, "conversão do óleo", 19),
        ("metodo", "Método", METODOS, "cromatografia", 17),
        ("dentro", "Peças ainda no balão?", SIMNAO, "sim", 12),
        ("arquivo", "Arquivo do resultado", "txt", "B01_120min.pdf", 22),
        ("usar", "Usar na conta?", SIMNAO, "sim", 10),
        ("obs", "Observação", "txt", "", 28)]),
    "continuo": dict(titulo="Contínuo", linhas=100, ajuda="Uma linha por leitura. Três leituras seguidas parecidas mostram que o reator entrou em regime.", colunas=[
        ("ensaio", "Condição", "cod", "R01", 9),
        ("data", "Data", "data", dt.date(2027, 3, 29), 11),
        ("grupo", "Grupo ou concentração", "cod", "C30", 13),
        ("n_pecas", "Peças no leito", "num", 500, 9),
        ("d_tubo", "Diâmetro interno do tubo (mm)", "num", 20, 13),
        ("h_leito", "Altura do leito (mm)", "num", 200, 10),
        ("V_liq", "Líquido que enche o leito (mL)", "num", 52, 13),
        ("Q", "Vazão medida (mL/min)", "num", 0.5, 11),
        ("razao", "Etanol:óleo (mol/mol)", "num", 9, 12),
        ("T_in", "Temperatura na entrada (°C)", "num", 70, 13),
        ("T_out", "Temperatura na saída (°C)", "num", 68.5, 13),
        ("t", "Tempo desde a mudança (min)", "num", 330, 13),
        ("X", "Resultado (%)", "num", 18.0, 10),
        ("mede", "O que o resultado mede", MEDE, "conversão do óleo", 19),
        ("usar", "Usar na conta?", SIMNAO, "sim", 10),
        ("obs", "Observação", "txt", "", 28)]),
}

# Medidas que têm um valor só. (chave, medida, valor inicial, unidade, origem, como obter)
GERAIS = [
    ("abertura", "Abertura do canal", 0.55, "mm", "informado", "Valor do Prof. Suppino, de 26/11/2026. Conferir no microscópio, com a peça pura"),
    ("parede", "Espessura da parede", 0.10, "mm", "informado", "Idem"),
    ("canais", "Canais por peça", 4, "canais", "informado", "Contagem na foto da peça (2 × 2)"),
    ("divisao", "Menor divisão da balança", 0.0001, "g", "estimado", "Está escrita na balança"),
    ("rho_oleo", "Densidade do óleo a 70 °C", 0.887, "g/mL", "estimado", "Picnômetro ou balão volumétrico no banho"),
    ("rho_etanol", "Densidade do etanol a 70 °C", 0.744, "g/mL", "estimado", "Tabela"),
    ("acidez", "Índice de acidez do óleo", None, "mg KOH/g", "", "Titulação. Ácido livre consome o CaO e forma sabão"),
    ("agua_oleo", "Água no óleo", None, "%", "", "Karl Fischer ou laudo do fornecedor"),
    ("agua_etanol", "Água no etanol", None, "%", "", "Rótulo ou laudo. Anidro e 96% dão resultados diferentes"),
    ("rho_mist", "Densidade da mistura óleo e etanol a 70 °C", None, "g/mL", "", "Picnômetro, na razão molar do ensaio"),
    ("mu_mist", "Viscosidade da mistura óleo e etanol a 70 °C", None, "mPa·s", "", "Viscosímetro, na razão molar do ensaio. Dela sai a difusividade"),
]
ORIGENS = ("medido", "informado", "estimado")
