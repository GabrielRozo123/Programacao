#!/usr/bin/env python3
"""Monta a planilha que o laboratório preenche, a partir de esquema.py.

  python3 montar_planilha.py [saida.xlsx]

Os avisos da coluna Situação são só para quem preenche. Quem vale é processar.py, que refaz tudo.
"""
import pathlib, sys
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from esquema import ABAS, CAB, EXEMPLO, FONTE_K, GERAIS, INICIO, K_ETANOL, M_ETOH, M_TG, ORIGENS

AQUI = pathlib.Path(__file__).resolve().parent
FONTE = "Arial"
AZUL, CINZA, AMARELO, CLARO, TEXTO, FRACO = "1F3A5F", "5F6B7A", "FFF6CC", "F0F2F5", "1A1A1A", "5F6B7A"
fio = Side(style="thin", color="C9CED6"); BORDA = Border(left=fio, right=fio, top=fio, bottom=fio)
fundo = lambda c: PatternFill("solid", start_color=c, end_color=c)

def põe(w, cel, v, neg=False, tam=10, cor=TEXTO, cheio=None, fmt=None, h="left", v_="center", ital=False, borda=False, quebra=True):
    c = w[cel]; c.value = v; c.font = Font(name=FONTE, size=tam, bold=neg, italic=ital, color=cor); c.alignment = Alignment(horizontal=h, vertical=v_, wrap_text=quebra)
    if cheio: c.fill = fundo(cheio)
    if fmt: c.number_format = fmt
    if borda: c.border = BORDA
    return c

def cadeia(pares, fim):
    s = fim
    for cond, msg in reversed(pares): s = f"IF({cond},{msg},{s})"
    return "=" + s

LETRA = {a: {k: get_column_letter(i) for i, (k, *_) in enumerate(d["colunas"], 1)} for a, d in ABAS.items()}
CALC = {"pecas": ["mpeca", "ganho", "carga", "sobra", "sit"], "composicao": ["g_analise", "g_balanca", "sit"], "microscopia": ["sit"],
        "bateladas": ["razao", "CaO", "pct", "V", "n_am", "sit"], "amostras": ["ln", "sit"], "continuo": ["t_leito", "sit"]}
ILUSTRA = {"pecas": (32.9, 1.58, 1.24, 24), "composicao": (1.63, 1.58), "microscopia": (), "bateladas": (9.0, 0.124, 1.2, 17.7, 5), "amostras": (0.242,), "continuo": (104,)}   # linha de exemplo
for a, ks in CALC.items():
    for i, k in enumerate(ks, len(ABAS[a]["colunas"]) + 1): LETRA[a][k] = get_column_letter(i)
MU = {k: f"'Medidas únicas'!$B${5 + i}" for i, (k, *_) in enumerate(GERAIS)}

def faixa(a, k):
    t, L = ABAS[a]["titulo"], LETRA[a][k]; return f"'{t}'!${L}${INICIO}:${L}${INICIO + ABAS[a]['linhas'] - 1}"

def formulas(a, r):
    """Colunas calculadas de uma linha: lista de (título, fórmula, formato, largura)."""
    c = {k: f"${L}{r}" for k, L in LETRA[a].items()}; cols = ABAS[a]["colunas"]; n = lambda *k: "AND(" + ",".join(f"ISNUMBER({c[x]})" for x in k) + ")"
    nums = ",".join(c[k] for k, _, t, *_ in cols if t == "num"); ult = LETRA[a][cols[-1][0]]; prim = c[cols[0][0]]
    vazia = (f"COUNTA($A{r}:${ult}{r})=0", '""'); texto = (f"COUNTA({nums})>COUNT({nums})", '"Conferir: digite só o número, sem letra nem unidade"'); desc = (f'{c.get("usar")}="não"', '"Descartado"')
    rep = (f"COUNTIF({faixa(a, cols[0][0])},{prim})>1", '"Conferir: código repetido"'); tem = lambda k: f"COUNTIF({faixa('pecas', 'grupo')},{c[k]}&\"*\")"
    falta = lambda k, m: (f'{c[k]}=""', f'"Falta {m}"')
    gm = f"AVERAGEIFS({faixa('pecas', 'ganho')},{faixa('pecas', 'grupo')},{c.get('grupo')}&\"*\",{faixa('pecas', 'ganho')},\">0\")"      # só ganhos positivos
    if a == "pecas":
        ab, pa, ca = MU["abertura"], MU["parede"], MU["canais"]; lado = f"(SQRT({ca})*{ab}+(SQRT({ca})+1)*{pa})"
        area = f"({c['n_pecas']}*{c['L']}*(4*{ab}*{ca}+IF({c['fora']}=\"não\",0,4*{lado})))"; dens = f"{c['mpeca']}/({c['L']}*({lado}^2-{ca}*{ab}^2))"
        return [("Massa por peça (mg)", f"=IF({n('crua', 'n_pecas')},IF({c['n_pecas']}>0,1000*{c['crua']}/{c['n_pecas']},\"\"),\"\")", "0.0", 10),
                ("Ganho de CaO (%)", f"=IF({c['usar']}=\"não\",\"\",IF({n('crua', 'calc')},IF({c['crua']}>0,100*({c['calc']}-{c['crua']})/{c['crua']},\"\"),\"\"))", "0.00", 10),
                ("CaO por área (g/m²)", f"=IF({n('crua', 'calc', 'n_pecas', 'L')},IF({c['n_pecas']}*{c['L']}>0,1000000*({c['calc']}-{c['crua']})/{area},\"\"),\"\")", "0.00", 10),
                ("Sobra da calcinação (%)", f"=IF({n('crua', 'seca', 'calc', 'conc')},IF(AND({c['conc']}>0,{c['seca']}>{c['crua']}),100*({c['calc']}-{c['crua']})/({c['seca']}-{c['crua']}),\"\"),\"\")", "0", 12),
                ("Situação", cadeia([vazia, desc, falta("grupo", "o código do grupo"), rep, texto, falta("conc", "a concentração da solução"), falta("n_pecas", "o número de peças"), falta("L", "o comprimento"), falta("crua", "a massa crua"),
                    (f"OR({dens}<0.8,{dens}>2.6)", '"Conferir: a massa por peça não bate com o tamanho"'), falta("seca", "a massa seca"), falta("calc", "a massa calcinada"), (f"{c['conc']}=0", '"OK"'), falta("sal", "o sal usado"), falta("n_imp", "o número de impregnações"),
                    (f"{c['calc']}<={c['crua']}", '"Conferir: calcinada menor que a crua"'), (f"{c['calc']}>{c['seca']}", '"Conferir: calcinada maior que a seca"'),
                    (f"AND({c['sobra']}>38,{c['n_imp']}<2)", '"Conferir: calcinação incompleta ou peça úmida"'), (f"{c['sobra']}<20", '"Conferir: estava úmida na segunda pesagem ou perdeu material"'),
                    (f"{c['calc']}-{c['crua']}<20*{MU['divisao']}", '"Conferir: ganho pequeno, pese mais peças juntas"')], '"OK"'), None, 44)]
    if a == "composicao":
        G, X = faixa(a, "grupo"), faixa(a, "CaO"); pura = f'AVERAGEIF({G},"C00*",{X})'
        return [("Ganho pela análise (%)", f"=IF(AND(ISNUMBER({c['CaO']}),LEFT({c['grupo']},3)<>\"C00\",COUNTIFS({G},\"C00*\",{X},\">=0\")>0),100*({c['CaO']}-{pura})/(100-{c['CaO']}),\"\")", "0.00", 11),
                ("Ganho pela balança (%)", f"=IF(OR({c['grupo']}=\"\",LEFT({c['grupo']},3)=\"C00\"),\"\",IFERROR({gm},\"\"))", "0.00", 11),
                ("Situação", cadeia([vazia, falta("grupo", "o código do grupo"), (f"{tem('grupo')}=0", '"Conferir: esse grupo não está na aba Peças"'), texto, falta("CaO", "o teor de CaO"), falta("tecnica", "a técnica"), falta("amostra", "dizer o que foi analisado"),
                    (f"OR({c['CaO']}<0,{c['CaO']}>=100)", '"Conferir: teor impossível"'), (f'LEFT({c["grupo"]},3)="C00"', '"OK"'), (f"{c['g_analise']}=\"\"", '"Falta analisar a peça pura (C00)"'),
                    (f"IF(AND(ISNUMBER({c['g_balanca']}),{c['amostra']}=\"pó da peça inteira\"),ABS({c['g_analise']}-{c['g_balanca']})>0.25*{c['g_balanca']},FALSE)", '"Conferir: análise e balança não batem"')], '"OK"'), None, 44)]
    if a == "microscopia":
        return [("Situação", cadeia([vazia, falta("grupo", "o código do grupo"), (f"{tem('grupo')}=0", '"Conferir: esse grupo não está na aba Peças"'), texto, falta("esp", "a espessura"), (f"OR({c['esp']}<=0,{c['esp']}>275)", '"Conferir: espessura impossível"'),
                    falta("local", "o local na seção"), falta("onde", "dizer onde está o cálcio"), falta("arquivo", "o arquivo da imagem")], '"OK"'), None, 44)]
    if a == "bateladas":
        cat = f"OR({c['tipo']}=\"peça inteira\",{c['tipo']}=\"peça moída\")"; quer = f"IF({cat},5,2)"
        return [("Etanol:óleo (mol/mol)", f"=IF({n('oleo', 'etanol')},IF({c['oleo']}>0,({c['etanol']}/{M_ETOH})/({c['oleo']}/{M_TG:g}),\"\"),\"\")", "0.0", 12),
                ("CaO no balão (g)", f"=IF({cat},IF(AND(ISNUMBER({c['m_pecas']}),{c['grupo']}<>\"\"),IFERROR({c['m_pecas']}*{gm}/(100+{gm}),\"\"),\"\"),IF({c['tipo']}=\"\",\"\",0))", "0.000", 10),
                ("CaO sobre o óleo (%)", f"=IF({n('CaO', 'oleo')},IF({c['oleo']}>0,100*{c['CaO']}/{c['oleo']},\"\"),\"\")", "0.0", 10),
                ("Volume de líquido (mL)", f"=IF({n('oleo', 'etanol')},{c['oleo']}/{MU['rho_oleo']}+{c['etanol']}/{MU['rho_etanol']},\"\")", "0.0", 10),
                ("Amostras", f"=IF({c['ensaio']}=\"\",\"\",COUNTIFS({faixa('amostras', 'ensaio')},{c['ensaio']},{faixa('amostras', 'X')},\">=0\"))", "0", 11),
                ("Situação", cadeia([vazia, desc, falta("ensaio", "o código do ensaio"), rep, texto, falta("tipo", "dizer o que foi no balão"), falta("oleo", "a massa de óleo"), falta("etanol", "a massa de etanol"), falta("T", "a temperatura"),
                    (f"OR({c['T']}<55,{c['T']}>78)", '"Conferir: temperatura fora da faixa de 60 a 70 °C"'), (f"AND({cat},{c['grupo']}=\"\")", '"Falta o grupo ou a concentração das peças"'),
                    (f"AND({c['tipo']}<>\"sem peça\",{c['m_pecas']}=\"\")", '"Falta a massa de peças"'), (f"IF({cat},{tem('grupo')}=0,FALSE)", '"Conferir: esse grupo não está na aba Peças"'),
                    (f"{c['CaO']}=\"\"", '"Falta pesar esse grupo calcinado (aba Peças)"'), falta("rpm", "a rotação"), falta("fases", "dizer quantas fases tem o líquido"), (f"AND({cat},{c['pct']}<1)", '"Conferir: pouco CaO, veja a aba Planejar"'),
                    (f"{c['n_am']}<{quer}", f"\"Falta completar as amostras: \"&{c['n_am']}&\" de \"&{quer}")], '"OK"'), None, 44)]
    if a == "amostras":
        return [("-ln(1-X)", f"=IF(ISNUMBER({c['X']}),IF(AND({c['X']}>=0,{c['X']}<100),-LN(1-{c['X']}/100),\"\"),\"\")", "0.000", 10),
                ("Situação", cadeia([vazia, desc, falta("ensaio", "o código do ensaio"), (f"COUNTIF({faixa('bateladas', 'ensaio')},{c['ensaio']})=0", '"Conferir: esse ensaio não está na aba Bateladas"'), texto, falta("t", "o tempo"), falta("X", "o resultado"),
                    (f"OR({c['X']}<0,{c['X']}>100)", '"Conferir: resultado impossível"'), (f"COUNTIFS({faixa(a, 'ensaio')},{c['ensaio']},{faixa(a, 'X')},\">1\")=0", '"Conferir: o resultado é em %, e não em fração"'), falta("mede", "dizer o que o resultado mede"), falta("metodo", "o método")], '"OK"'), None, 44)]
    return [("Tempo no leito (min)", f"=IF({n('V_liq', 'Q')},IF({c['Q']}>0,{c['V_liq']}/{c['Q']},\"\"),\"\")", "0", 10),
            ("Situação", cadeia([vazia, desc, falta("ensaio", "o código da condição"), texto, falta("n_pecas", "o número de peças"), falta("d_tubo", "o diâmetro do tubo"), falta("h_leito", "a altura do leito"), falta("V_liq", "o volume de líquido no leito"), falta("Q", "a vazão"), falta("T_in", "a temperatura na entrada"),
                falta("t", "o tempo desde a mudança"), falta("X", "o resultado"), (f"OR({c['X']}<0,{c['X']}>100)", '"Conferir: resultado impossível"'), (f"{c['V_liq']}>PI()/4*{c['d_tubo']}^2*{c['h_leito']}/1000", '"Conferir: o líquido não cabe nesse tubo"'), (f"IF({n('T_in', 'T_out')},ABS({c['T_in']}-{c['T_out']})>3,FALSE)", '"Conferir: diferença de temperatura maior que 3 °C"'), falta("mede", "dizer o que o resultado mede")], '"OK"'), None, 44)]

def titulo(w, t, ajuda, ultima):
    põe(w, "A1", t, neg=True, tam=14, cor=AZUL, quebra=False); põe(w, "A2", ajuda, cor=FRACO, quebra=False); w.row_dimensions[1].height = 24; w.row_dimensions[2].height = 16; w.sheet_view.showGridLines = False

def cores(w, col, ini, fim):
    for ini_txt, fundo_, cor in (("OK", "D8EFDD", "14532D"), ("Falta", "FFE8B3", "7A4A00"), ("Conferir", "F9D0CC", "8A1C12"), ("Descartado", "E3E5E8", "5F6B7A")):
        w.conditional_formatting.add(f"{col}{ini}:{col}{fim}", FormulaRule(formula=[f'LEFT(${col}{ini},{len(ini_txt)})="{ini_txt}"'], fill=fundo(fundo_), font=Font(color=cor, bold=ini_txt != "OK")))

def aba_dados(wb, a, linhas=None):
    d = ABAS[a]; w = wb.create_sheet(d["titulo"]); N = linhas or d["linhas"]; cols, calc = d["colunas"], formulas(a, EXEMPLO); fim = INICIO + d["linhas"] - 1; total = len(cols) + len(calc)
    titulo(w, d["titulo"], d["ajuda"], total); põe(w, "A3", "Amarelo: preencher. Cinza: calculado, não digitar.", cor=FRACO, ital=True, tam=9, quebra=False)
    for i, (k, t, tipo, ex, larg) in enumerate(cols, 1):
        L = get_column_letter(i); w.column_dimensions[L].width = larg; põe(w, f"{L}{CAB}", t, neg=True, cor="FFFFFF", cheio=AZUL, h="center", borda=True); fmt = {"cod": "@", "txt": "@", "data": "dd/mm/yyyy"}.get(tipo) if not isinstance(tipo, tuple) else "@"
        fmt = {"crua": "0.0000", "seca": "0.0000", "calc": "0.0000", "X": "0.0", "CaO": "0.00", "esp": "0.0"}.get(k, fmt)
        põe(w, f"{L}{EXEMPLO}", ("EXEMPLO" if i == 1 else ex) or None, ital=True, cor=FRACO, fmt=fmt or "General", h="center" if k not in ("obs", "arquivo") else "left", borda=True, quebra=False)
        for r in range(INICIO, INICIO + N):
            c = w[f"{L}{r}"]; c.fill = fundo(AMARELO); c.border = BORDA; c.font = Font(name=FONTE, size=10, color=TEXTO); c.alignment = Alignment(horizontal="left" if k in ("obs", "arquivo") else "center"); c.number_format = fmt or "General"
        if isinstance(tipo, tuple):
            dv = DataValidation(type="list", formula1='"' + ",".join(tipo) + '"', allow_blank=True, showErrorMessage=True, errorTitle="Opção", error="Escolha uma das opções da lista."); w.add_data_validation(dv); dv.add(f"{L}{INICIO}:{L}{fim}")
    for r in [EXEMPLO] + list(range(INICIO, INICIO + N)):
        for j, (t, f, fmt, larg) in enumerate(formulas(a, r), len(cols) + 1):
            L = get_column_letter(j)
            if r == EXEMPLO: w.column_dimensions[L].width = larg; põe(w, f"{L}{CAB}", t, neg=True, cor="FFFFFF", cheio=CINZA, h="center", borda=True)
            if r == EXEMPLO: f = "Exemplo, não entra na conta" if t == "Situação" else ILUSTRA[a][j - len(cols) - 1]
            põe(w, f"{L}{r}", f, cheio=CLARO, fmt=fmt or "General", h="left" if t == "Situação" else "center", borda=True, quebra=False, ital=r == EXEMPLO, cor=FRACO if r == EXEMPLO else TEXTO)
    w.row_dimensions[CAB].height = 54; w.freeze_panes = f"B{INICIO}"; sit = LETRA[a]["sit"]; cores(w, sit, INICIO, fim)
    w.page_setup.orientation = "landscape"; w.page_setup.paperSize = 9; w.page_setup.fitToWidth = 1; w.page_setup.fitToHeight = 0; w.sheet_properties.pageSetUpPr.fitToPage = True; w.print_title_rows = f"{CAB}:{CAB}"; w.sheet_properties.tabColor = AZUL
    return w

def aba_gerais(wb):
    w = wb.create_sheet("Medidas únicas"); titulo(w, "Medidas únicas", "Valores que valem para todos os ensaios. Troque o valor e mude a origem para \"medido\" quando medir.", 5)
    for i, (t, l) in enumerate((("Medida", 44), ("Valor", 11), ("Unidade", 13), ("Origem", 13), ("Como obter", 78)), 1): L = get_column_letter(i); w.column_dimensions[L].width = l; põe(w, f"{L}4", t, neg=True, cor="FFFFFF", cheio=AZUL, h="center", borda=True)
    for r, (k, nome, v, u, o, como) in enumerate(GERAIS, 5):
        põe(w, f"A{r}", nome, borda=True); põe(w, f"B{r}", v, cheio=AMARELO, h="center", borda=True); põe(w, f"C{r}", u, h="center", borda=True); põe(w, f"D{r}", o or None, cheio=AMARELO, h="center", borda=True); põe(w, f"E{r}", como, cor=FRACO, borda=True); w.row_dimensions[r].height = 18
    dv = DataValidation(type="list", formula1='"' + ",".join(ORIGENS) + '"', allow_blank=True); w.add_data_validation(dv); dv.add(f"D5:D{4 + len(GERAIS)}"); w.freeze_panes = "A5"; w.sheet_properties.tabColor = CINZA; w.page_setup.orientation = "landscape"; w.page_setup.fitToHeight = 0; w.sheet_properties.pageSetUpPr.fitToPage = True

def aba_planejar(wb):
    w = wb.create_sheet("Planejar"); titulo(w, "Planejar a batelada", "Mude as células amarelas antes de separar as peças. Com pouco CaO a reação acontece e ninguém vê.", 8)
    for L, l in zip("ABCDEFGH", (42, 12, 13, 4, 20, 16, 16, 4)): w.column_dimensions[L].width = l
    def quadro(r, t, cor=AZUL): [põe(w, f"{L}{r}", x, neg=True, cor="FFFFFF", cheio=cor, h="left" if L == "A" else "center", borda=True) for L, x in zip("ABC", (t, "Valor", "Unidade"))]
    def linha(r, t, v, u, cheio, fmt=None): põe(w, f"A{r}", t, borda=True); põe(w, f"B{r}", v, cheio=cheio, h="center", fmt=fmt, borda=True); põe(w, f"C{r}", u, h="center", borda=True)
    quadro(4, "O que você escolhe"); quadro(11, "O que sai da conta", CINZA); quadro(21, "Velocidade usada na conta", CINZA)
    for r, (t, v, u) in enumerate((("Óleo", 10, "g"), ("Etanol:óleo", 9, "mol/mol"), ("Massa de peças", 8, "g"), ("Ganho de CaO das peças (ver aba Peças)", 1.6, "%"), ("Massa de uma peça (ver aba Peças)", 33, "mg")), 5): linha(r, t, v, u, AMARELO)
    canal = f"({MU['canais']}*{MU['abertura']}^2*IFERROR(AVERAGE({faixa('pecas', 'L')}),29.15)/1000)"       # mL de canal por peça
    for r, (t, f, u, fmt) in enumerate((("Etanol para pesar", f"B5/{M_TG:g}*B6*{M_ETOH}", "g", "0.00"), ("Volume de líquido", f"B5/{MU['rho_oleo']}+B12/{MU['rho_etanol']}", "mL", "0.0"), ("CaO no balão", "B7*B8/(100+B8)", "g", "0.000"),
                                          ("CaO sobre o óleo", "100*B14/B5", "%", "0.0"), ("Número de peças", "1000*B7/B9", "peças", "0"), ("Parte do líquido que fica dentro dos canais", f"100*B16*{canal}/B13", "%", "0")), 12): linha(r, t, f'=IFERROR({f},"")', u, CLARO, fmt)
    põe(w, "A19", '=IFERROR(IF(MIN(B5:B9)*(COUNT(B5:B9)=5)<=0,"Conferir: há uma célula amarela vazia ou com zero.",IF(B17>50,"Conferir: pouco líquido para cobrir as peças. Use mais óleo e etanol, ou menos peças.",'
        'IF(F9<15,"Conferir: a conversão pode ficar abaixo de 15% em 8 h. Planeje um ensaio mais longo.",IF(F5>50,"Conferir: reação rápida demais para cinco amostras. Use menos peças.",'
        '"OK: em 8 h a conversão deve ficar entre "&ROUND(F9,0)&"% e "&ROUND(G9,0)&"%.")))),"Conferir: há uma célula amarela vazia ou com zero.")', neg=True); w.merge_cells("A19:C19"); w.row_dimensions[19].height = 30; cores(w, "A", 19, 19)
    for L, t in zip("EFG", ("Tempo (h)", "Conversão, caso lento (%)", "Conversão, caso rápido (%)")): põe(w, f"{L}4", t, neg=True, cor="FFFFFF", cheio=CINZA, h="center", borda=True)
    w.row_dimensions[4].height = 30; taxa = lambda k: f"{k}*1000*$B$14/$B$13"
    for r, h in enumerate((1, 2, 4, 6, 8, 12, 24), 5):
        põe(w, f"E{r}", h, h="center", borda=True, cheio=CLARO)
        for L, k in zip("FG", ("$B$22", "$B$23")): põe(w, f"{L}{r}", f'=IFERROR(100*(1-EXP(-{taxa(k)}*E{r}*3600)),"")', fmt="0", h="center", borda=True, cheio=CLARO)
    põe(w, "E13", "Tempos sugeridos para as amostras", neg=True, quebra=False)
    for L, t in zip("EF", ("Conversão (%)", "Tempo (min)")): põe(w, f"{L}14", t, neg=True, cor="FFFFFF", cheio=CINZA, h="center", borda=True)
    for r, x in enumerate((15, 30, 45, 60, 75), 15): põe(w, f"E{r}", x, h="center", borda=True, cheio=CLARO); põe(w, f"F{r}", f'=IFERROR(10*ROUND(-LN(1-E{r}/100)/({taxa("SQRT($B$22*$B$23)")})/600,0),"")', fmt="0", h="center", borda=True, cheio=CLARO)
    for r, t, k in ((22, "Constante do CaO em pó, caso lento", K_ETANOL[0]), (23, "Constante do CaO em pó, caso rápido", K_ETANOL[1])): linha(r, t, k, "m³/(kg s)", AMARELO, "0.0E+00")
    põe(w, "A25", FONTE_K, cor=FRACO, v_="top", tam=9); w.merge_cells("A25:G26"); w.sheet_properties.tabColor = CINZA; w.page_setup.orientation = "landscape"; w.page_setup.paperSize = 9; w.sheet_properties.pageSetUpPr.fitToPage = True

def aba_inicio(wb):
    w = wb.active; w.title = "Leia primeiro"; titulo(w, "Planilha de medidas do laboratório", "CaO em monólito de cordierita, rota etílica. Os números daqui viram os parâmetros do modelo CFD.", 6)
    for L, l in zip("ABCDEF", (34, 52, 12, 12, 12, 12)): w.column_dimensions[L].width = l
    def secao(r, t): põe(w, f"A{r}", t, neg=True, tam=12, cor=AZUL)
    def cab(r, *ts): [põe(w, f"{L}{r}", t, neg=True, cor="FFFFFF", cheio=AZUL, h="center", borda=True) for L, t in zip("ABCDEF", ts)]
    regras = ("Preencha só as células amarelas. As cinzas são calculadas.", "Olhe a coluna Situação no fim de cada linha. Se aparecer Falta ou Conferir, resolva no mesmo dia, enquanto a peça ainda existe.",
              "Digite só o número. A unidade está no título da coluna.", "Não deu para medir? Deixe vazio e escreva o motivo em Observação. Não invente valor.",
              "Um ensaio deu errado? Não apague. Marque \"não\" em Usar na conta e conte o que houve.", "Não mude os títulos das colunas nem os nomes das abas.")
    secao(4, "Como preencher")
    for r, t in enumerate(regras, 5): põe(w, f"A{r}", f"{r - 4}. {t}"); w.merge_cells(f"A{r}:F{r}"); w.row_dimensions[r].height = 17
    põe(w, "A12", "Antes de começar, digite 1,5 ao lado", neg=True, borda=True); põe(w, "B12", None, cheio=AMARELO, h="center", borda=True)
    põe(w, "C12", '=IF(B12="","Falta fazer o teste",IF(B12=1.5,"OK: a planilha entende a vírgula","Conferir: mude o idioma da planilha para português"))', quebra=False, cheio=CLARO, borda=True); w.merge_cells("C12:F12"); cores(w, "C", 12, 12)
    secao(14, "Códigos")
    for r, (x, t) in enumerate((("C30-01", "Grupo 1 das peças feitas com 30 g de nitrato em 50 mL"), ("C00-01", "Grupo 1 das peças puras, sem nitrato"), ("B01", "Batelada 1"), ("R01", "Condição 1 do reator contínuo")), 15): põe(w, f"A{r}", x, neg=True, borda=True, h="center"); põe(w, f"B{r}", t, borda=True)
    secao(20, "Situação da planilha"); cab(21, "Aba", "O que vai nela", "Linhas", "OK", "Falta", "Conferir")
    oque = dict(pecas="As três pesagens de cada grupo", composicao="Teor de CaO por FRX, EDS (EDX) ou titulação", microscopia="Espessura e posição da camada", bateladas="Condições de cada ensaio", amostras="Resultado em cada tempo", continuo="Leituras do reator contínuo")
    for r, a in enumerate(ABAS, 22):
        S = faixa(a, "sit"); põe(w, f"A{r}", ABAS[a]["titulo"], neg=True, borda=True); põe(w, f"B{r}", oque[a], borda=True); põe(w, f"C{r}", f"=SUM(D{r}:F{r})", h="center", borda=True, cheio=CLARO)
        for L, t in zip("DEF", ("OK", "Falta", "Conferir")): põe(w, f"{L}{r}", f"=COUNTIF({S},\"{t}*\")", h="center", borda=True, cheio=CLARO)
    secao(29, "O mínimo para o modelo"); cab(30, "Medida", "Quanto", "Feito", "Mínimo")
    f = faixa; bat = lambda t, m: f"COUNTIFS({f('bateladas', 'tipo')},\"{t}\",{f('bateladas', 'n_am')},\">={m}\")"
    lista = (("Peças impregnadas pesadas", "Três grupos da concentração escolhida, com as três massas", f"=COUNTIFS({f('pecas', 'conc')},\">0\",{f('pecas', 'sit')},\"OK\")", 3),
             ("Peças puras pesadas", "Um grupo C00, nas mesmas três etapas", f"=COUNTIFS({f('pecas', 'conc')},0,{f('pecas', 'sit')},\"OK\")", 1),
             ("Teor de CaO", "Peça pura e cada concentração", f"=COUNTIF({f('composicao', 'sit')},\"OK\")", 4),
             ("Espessura da camada", "Dez medidas na concentração escolhida", f"=COUNTIF({f('microscopia', 'sit')},\"OK\")", 10),
             ("Batelada com peça moída", "Cinco tempos", "=" + bat("peça moída", 5), 1), ("Batelada com peça inteira", "Cinco tempos, em duas rotações", "=" + bat("peça inteira", 5), 2),
             ("Batelada com peça pura", "Dois tempos, mesma temperatura", "=" + bat("peça pura", 2), 1), ("Cálcio dissolvido", "Uma amostra depois de tirar as peças", f"=COUNTIF({f('amostras', 'dentro')},\"não\")", 1),
             ("Reator contínuo", "Quatro vazões, três leituras em cada", f"=COUNTIF({f('continuo', 'sit')},\"OK\")", 12))
    for r, (t, q, fo, mi) in enumerate(lista, 31):
        põe(w, f"A{r}", t, neg=True, borda=True); põe(w, f"B{r}", q, borda=True); põe(w, f"C{r}", fo, h="center", borda=True, cheio=CLARO); põe(w, f"D{r}", mi, h="center", borda=True)
        w.conditional_formatting.add(f"C{r}", FormulaRule(formula=[f"$C{r}>=$D{r}"], fill=fundo("D8EFDD"), font=Font(color="14532D", bold=True)))
    w.sheet_properties.tabColor = "2E7D32"; w.page_setup.orientation = "portrait"; w.page_setup.paperSize = 9; w.sheet_properties.pageSetUpPr.fitToPage = True

def montar(caminho, linhas=None):
    """linhas: número de linhas formatadas por aba. Só os testes usam, para ficar rápido."""
    wb = Workbook(); aba_inicio(wb); aba_gerais(wb); aba_planejar(wb)
    for a in ABAS: aba_dados(wb, a, linhas)
    wb.properties.title = "Planilha de medidas do laboratório"; wb.properties.creator = "Gabriel Rozo, FEQ/UNICAMP"; wb.calculation.fullCalcOnLoad = True; wb.save(caminho); return caminho

if __name__ == "__main__":
    print(montar(sys.argv[1] if len(sys.argv) > 1 else AQUI / "modelos" / "planilha_laboratorio.xlsx"))
