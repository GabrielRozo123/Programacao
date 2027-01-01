#!/usr/bin/env python3
"""Lê a planilha do laboratório, aponta o que falta ou está estranho e calcula os parâmetros do modelo CFD.

  python3 processar.py [planilha.xlsx] [--saida PASTA]

Sem argumento, usa o .xlsx mais novo de dados/. Grava em saida/:
  recado.txt       mensagem pronta para mandar aos alunos
  resumo.md        o que já foi medido, o que falta e os valores para o STAR-CCM+
  parametros.json  tudo o que foi calculado
As colunas calculadas da planilha são ignoradas: as contas são refeitas aqui. Dado ausente fica ausente.
"""
import argparse, datetime as dt, json, math, pathlib, re, statistics as st, unicodedata
from esquema import (ABAS, CAB, GERAIS, INICIO, K_ETANOL, M_CAO, M_ETOH, M_FAEE, M_GL, M_TG, ORIGENS, SAL)

AQUI = pathlib.Path(__file__).resolve().parent
RG = 8.314462618
DP_LIT = (3.0e-13, 4.4e-12)          # Fonseca (2026), m2/s
KM_REF = 1.14e-6                     # m/s, canal quadrado a 1 mm/s e D = 7e-11 (scripts/referencia_canal_quadrado.py)
SINONIMOS = {"s": "sim", "x": "sim", "n": "não", "po": "peça moída", "moida": "peça moída", "pulverizada": "peça moída",
             "inteira": "peça inteira", "peca": "peça inteira", "pura": "peça pura", "branco": "peça pura", "tetra": "tetra-hidratado",
             "tetrahidratado": "tetra-hidratado", "cg": "cromatografia", "eds/edx": "EDS", "edx": "EDS", "xrf": "FRX"}


class Problemas(list):
    """Lista do que impede ou enfraquece o uso dos dados. Níveis: ERRO, FALTA e AVISO."""
    def add(self, nivel, texto, r=None, quem="laboratório"):
        item = dict(nivel=nivel, texto=texto, aba=r["_aba"] if r else None, linha=r["_linha"] if r else None, quem=quem)
        if item not in self: self.append(item)


# ---------------------------------------------------------------- leitura
def norm(s):
    s = "".join(c for c in unicodedata.normalize("NFKD", str(s)) if not unicodedata.combining(c))
    return " ".join(s.lower().replace("μ", "u").split())

def codigo(v):
    """C30-01, c30 - 1 e C30_1 são o mesmo grupo."""
    if isinstance(v, (dt.date, dt.datetime)): raise ValueError("o código virou data. Escreva com a letra na frente, como C30-01")
    s = re.sub(r"[\s_.]+", "", norm(v).upper().replace("–", "-").replace("_", "-"))
    return re.sub(r"([A-Z-])0+(?=\d)", r"\1", s)

def base(c): return c.split("-")[0] if c else c

def numero(v):
    if isinstance(v, bool) or isinstance(v, (dt.date, dt.datetime)): raise ValueError("esperava um número")
    if isinstance(v, (int, float)):
        if not math.isfinite(v): raise ValueError("esperava um número")
        return float(v)
    s = str(v).replace("\u00a0", "").replace(" ", "")
    if "," in s: s = s.replace(".", "").replace(",", ".")
    if not re.fullmatch(r"[-+]?\d*\.?\d+(e[-+]?\d+)?", s, re.I): raise ValueError(f"não entendi \"{v}\". Digite só o número, sem unidade")
    return float(s)

def opcao(v, opcoes):
    n = norm(v); n = norm(SINONIMOS.get(n, n)); ops = {norm(o): o for o in opcoes}
    if n in ops: return ops[n]
    achou = [o for k, o in ops.items() if k.startswith(n) or n.startswith(k)]
    if len(achou) == 1: return achou[0]
    raise ValueError(f"\"{v}\" não está entre as opções: {', '.join(opcoes)}")

def converte(v, tipo):
    if tipo == "num": return numero(v)
    if tipo == "cod": return codigo(v)
    if isinstance(tipo, tuple): return opcao(v, tipo)
    return v if tipo == "data" else str(v).strip()

def vazio(v): return v is None or (isinstance(v, str) and not v.strip())

def ler(caminho, P):
    import openpyxl
    wb = openpyxl.load_workbook(caminho, data_only=True) if isinstance(caminho, (str, pathlib.Path)) else caminho; folhas = {norm(w.title): w for w in wb.worksheets}; D = {}
    for chave, aba in ABAS.items():
        D[chave] = []; w = folhas.get(norm(aba["titulo"]))
        if w is None: P.add("ERRO", f"a aba {aba['titulo']} não existe na planilha"); continue
        linhas = list(w.iter_rows(values_only=True)); prim = norm(aba["colunas"][0][1])
        cab = next((i for i, l in enumerate(linhas[:20]) if any(not vazio(v) and norm(v) == prim for v in l)), None)
        if cab is None: P.add("ERRO", f"aba {aba['titulo']}: não achei a linha de títulos, que começa com \"{aba['colunas'][0][1]}\""); continue
        titulos = {}
        for j, v in enumerate(linhas[cab]):
            if not vazio(v): titulos.setdefault(norm(v), j)
        onde = {}
        for k, t, *_ in aba["colunas"]:
            n = norm(t)
            if n in titulos: onde[k] = titulos[n]; continue
            parecido = [x for x in titulos if x.split(" (")[0] == n.split(" (")[0]]
            P.add("ERRO", f"aba {aba['titulo']}: a unidade da coluna \"{t}\" foi trocada. Volte o título e os valores para a unidade original" if parecido
                  else f"aba {aba['titulo']}: falta a coluna \"{t}\"")
        for i, l in enumerate(linhas[cab + 1:], cab + 2):
            bruto = {k: (l[j] if j < len(l) else None) for k, j in onde.items()}
            if all(vazio(v) for v in bruto.values()): continue
            if norm(bruto.get(aba["colunas"][0][0]) or "").startswith("exemplo"): continue
            r = {k: None for k, *_ in aba["colunas"]}; r.update(_aba=aba["titulo"], _linha=i, _ruim=set())
            for k, t, tipo, *_ in aba["colunas"]:
                v = bruto.get(k)
                if vazio(v): continue
                try: r[k] = converte(v, tipo)
                except ValueError as e: r["_ruim"].add(k); P.add("ERRO", f"{t}: {e}", r)
            r["_id"] = str(bruto.get(aba["colunas"][0][0]) or "").strip()
            if r.get("usar") != "não": D[chave].append(r)
    D["gerais"] = {k: dict(valor=v, origem=o, nome=n) for k, n, v, _, o, _ in GERAIS}
    w = folhas.get(norm("Medidas únicas")); nomes = {norm(n): k for k, n, *_ in GERAIS}
    if w is None: P.add("ERRO", "a aba Medidas únicas não existe na planilha")
    else:
        for i, l in enumerate(w.iter_rows(values_only=True), 1):
            k = nomes.get(norm(l[0])) if l and not vazio(l[0]) else None
            if not k: continue
            r = dict(_aba="Medidas únicas", _linha=i); g = D["gerais"][k]; o = l[3] if len(l) > 3 else None
            try: g["valor"] = None if vazio(l[1]) else numero(l[1]); g["origem"] = "" if vazio(o) else opcao(o, ORIGENS)
            except ValueError as e: P.add("ERRO", f"{g['nome']}: {e}", r); g["valor"] = None
            pode_zero = k.startswith("agua") or k == "acidez"
            if g["valor"] is not None and (g["valor"] < 0 or g["valor"] == 0 and not pode_zero): P.add("ERRO", f"{g['nome']}: {g['valor']:g} não é possível", r); g["valor"] = None
    return D


# ---------------------------------------------------------------- contas
def resumo(v): return dict(media=st.mean(v), dp=st.stdev(v) if len(v) > 1 else None, n=len(v))
def fluxos(): return {"TG": -M_TG, "EtOH": -3 * M_ETOH, "FAEE": 3 * M_FAEE, "GL": M_GL}
def entrada(z): t = M_TG + z * M_ETOH; return {"Y_TG": M_TG / t, "Y_EtOH": z * M_ETOH / t}
def eta_de(phi): return math.tanh(phi) / phi if phi > 1e-9 else 1.0

def phi_de(eta):
    a, b = 1e-6, 1e3
    for _ in range(200):
        m = (a + b) / 2; a, b = (m, b) if eta_de(m) > eta else (a, m)
    return (a + b) / 2

def area_mm2(a, t, n, L, fora): return L * (4 * a * n + (4 * (math.sqrt(n) * a + (math.sqrt(n) + 1) * t) if fora else 0))
def solido_mm3(a, t, n, L): return L * ((math.sqrt(n) * a + (math.sqrt(n) + 1) * t) ** 2 - n * a * a)

def grupo(linhas, f):
    g = {}
    for r in linhas: g.setdefault(f(r), []).append(r)
    return g

def unico(R, P):
    """Código repetido: nenhum dos dois é confiável."""
    for c, L in grupo([r for r in R if r[ID[r["_aba"]]]], lambda r: r[ID[r["_aba"]]]).items():
        if len(L) > 1: P.add("ERRO", f"{L[0]['_id']} aparece em mais de uma linha. Cada linha precisa de um código próprio", L[-1])

ID = {a["titulo"]: a["colunas"][0][0] for a in ABAS.values()}

def falta(r, P, **campos):
    """Anota os campos vazios de uma linha. Devolve True se algum deles impede a conta."""
    nomes = [t for k, t in campos.items() if r[k] is None and k not in r["_ruim"]]
    if nomes: P.add("FALTA", f"{r['_id'] or 'linha sem código'}: falta " + (", ".join(nomes[:-1]) + " e " + nomes[-1] if len(nomes) > 1 else nomes[0]), r)
    return any(r[k] is None for k in campos)


def pesagem(D, P):
    """Carga de CaO por área de parede, kg/m2, por concentração da solução."""
    G = {k: v["valor"] for k, v in D["gerais"].items()}; unico(D["pecas"], P); W, puras, grupos = {}, [], {}
    if None in (G["abertura"], G["parede"], G["canais"]): P.add("FALTA", "aba Medidas únicas: abertura do canal, parede e canais por peça são necessários"); return {}, {}, 0.0
    for r in D["pecas"]:
        if falta(r, P, grupo="o código do grupo", conc="a concentração da solução", crua="a massa crua", n_pecas="o número de peças", L="o comprimento"): continue
        if min(r["crua"], r["n_pecas"], r["L"]) <= 0: P.add("ERRO", f"{r['_id']}: massa, número de peças e comprimento precisam ser maiores que zero", r); continue
        dens = 1000 * r["crua"] / r["n_pecas"] / solido_mm3(G["abertura"], G["parede"], G["canais"], r["L"]); r["_dens"] = dens
        if not 0.8 <= dens <= 2.6:
            P.add("ERRO", f"{r['_id']}: {1000 * r['crua'] / r['n_pecas']:.{0 if r['crua'] / r['n_pecas'] >= .01 else 2}f} mg por peça não bate com o tamanho dela. Conferir a unidade da massa, o número de peças e o comprimento", r); continue
        if r["conc"] > 0: falta(r, P, sal="dizer qual nitrato foi usado", n_imp="o número de impregnações")
        if r["calc"] is None or r["seca"] is None: falta(r, P, seca="a massa seca", calc="a massa calcinada")
        if r["calc"] is None: continue
        dm, ds = r["calc"] - r["crua"], (r["seca"] - r["crua"]) if r["seca"] is not None else None
        if r["conc"] == 0: puras.append(dm / r["crua"]); continue
        if dm <= 0: P.add("ERRO", f"{r['_id']}: a massa calcinada é menor ou igual à crua", r); continue
        if ds is not None and dm > ds: P.add("ERRO", f"{r['_id']}: a massa calcinada é maior que a seca. Conferir se as duas foram trocadas", r); continue
        if ds:
            s, uma = 100 * dm / ds, (r["n_imp"] or 1) < 2      # com calcinação entre as impregnações a sobra passa de 34% sem haver erro
            if s > 38 and uma: P.add("AVISO", f"{r['_id']}: sobrou {s:.0f}% da massa depois de calcinar, e o esperado é de 24% a 34%. A calcinação pode não ter terminado, ou a peça pegou umidade antes de ser pesada", r)
            elif s < 20: P.add("AVISO", f"{r['_id']}: sobrou só {s:.0f}% da massa depois de calcinar, e o esperado é de 24% {'a 34%' if uma else 'ou mais'}. A peça podia estar úmida na segunda pesagem, ou soltou material", r)
        if G["divisao"] and dm < 20 * G["divisao"]: P.add("AVISO", f"{r['_id']}: o ganho de massa é de só {1000 * dm:.1f} mg. Pesar mais peças juntas diminui o erro", r)
        grupos[r["grupo"]] = r
    g0 = st.mean(puras) if puras else 0.0
    if abs(g0) > 0.003: P.add("AVISO", f"a peça pura mudou {100 * g0:+.2f}% de massa ao passar pelas etapas. Esse valor foi descontado das outras", quem="modelo")
    for r in grupos.values():
        r["_g"] = (r["calc"] - r["crua"]) / r["crua"] - g0
        r["_w"] = r["_g"] * r["crua"] / (r["n_pecas"] * area_mm2(G["abertura"], G["parede"], G["canais"], r["L"], r["fora"] != "não")) * 1e3
    for c, R in sorted(grupo(grupos.values(), lambda r: r["conc"]).items()):
        W[c] = dict(w_kg_m2=resumo([r["_w"] for r in R]), ganho=resumo([r["_g"] for r in R]), grupos=[r["_id"] for r in R])
        if len(R) < 3: P.add("FALTA", f"concentração {c:g}: {len(R)} grupo{'s' if len(R) > 1 else ''} com as três massas. São precisos três")
        d = W[c]["w_kg_m2"]
        if d["dp"] and d["dp"] > 0.25 * d["media"]: P.add("AVISO", f"concentração {c:g}: a carga de CaO varia {100 * d['dp'] / d['media']:.0f}% entre os grupos. Conferir as pesagens", quem="modelo")
    if W and not puras: P.add("FALTA", "falta um grupo de peças puras (C00) pesado nas mesmas três etapas")
    return W, grupos, g0


def conc_de(c, D, P, r):
    """Concentração a que um código se refere: o grupo exato ou todos os grupos com a mesma base. Sem ela, anota o motivo."""
    v = {x["conc"] for x in D["pecas"] if x["grupo"] and x["conc"] is not None and (x["grupo"] == c or base(x["grupo"]) == c)}
    if len(v) == 1: return v.pop()
    P.add("ERRO", f"{r['_id']}: " + (f"os grupos {c} têm concentrações diferentes na aba Peças" if v else f"o grupo {c} não está na aba Peças, ou está sem concentração"), r); return None

def composicao(D, W, P):
    out, puro = {}, []
    for r in D["composicao"]:
        if falta(r, P, grupo="o código do grupo", CaO="o teor de CaO", tecnica="a técnica"): continue
        if not 0 <= r["CaO"] < 100: P.add("ERRO", f"{r['_id']}: CaO de {r['CaO']:g}% não é possível", r); continue
        r["_c"] = conc_de(r["grupo"], D, P, r)
        if r["_c"] == 0: puro.append(r)
    med = [r for r in D["composicao"] if r.get("_c")]
    if med and not puro: P.add("FALTA", "composição: falta analisar a peça pura (C00). Sem ela não dá para descontar o cálcio da cerâmica")
    f0 = st.mean(r["CaO"] for r in puro) if puro else 0.0
    for c, R in sorted(grupo(med, lambda r: r["_c"]).items()):
        bulk = [r for r in R if r["amostra"] != "superfície" and r["amostra"] != "seção cortada"] or R
        if all(r["amostra"] in ("superfície", "seção cortada") for r in R):
            P.add("AVISO", f"concentração {c:g}: a composição foi medida só na superfície ou na seção. Isso mostra onde está o cálcio, mas não a quantidade total na peça", quem="modelo")
        f = st.mean(r["CaO"] for r in bulk); g = (f - f0) / (100 - f); out[c] = dict(CaO_pct=f, fundo_pct=f0 if puro else None, ganho=g, n=len(bulk), tecnica=bulk[0]["tecnica"])
        p = W.get(c, {}).get("ganho", {}).get("media")
        if puro and p and abs(g - p) > 0.25 * p: P.add("AVISO", f"concentração {c:g}: a análise indica {100 * g:.2f}% de CaO ganho e a balança, {100 * p:.2f}%. Parte da massa pode não ser CaO")
    return out

def microscopia(D, P):
    out = {}; ok = []
    for r in D["microscopia"]:
        if falta(r, P, grupo="o código do grupo", esp="a espessura", local="o local na seção"): continue
        if r["esp"] <= 0 or r["esp"] > 275: P.add("ERRO", f"{r['_id']}: espessura de {r['esp']:g} µm não cabe no canal", r); continue
        r["_c"] = conc_de(r["grupo"], D, P, r)
        if r["_c"]: ok.append(r)
    for c, R in sorted(grupo(ok, lambda r: r["_c"]).items()):
        meio, canto = ([r["esp"] for r in R if r["local"] == l] for l in ("meio do lado", "canto")); onde = {r["onde"] for r in R if r["onde"]}
        out[c] = dict(delta_um=resumo(meio or canto), canto_um=resumo(canto) if canto else None, onde=sorted(onde))
        if len(R) < 10: P.add("FALTA", f"concentração {c:g}: {len(R)} medida{'s' if len(R) > 1 else ''} de espessura. São precisas dez")
        if not meio or not canto: P.add("FALTA", f"concentração {c:g}: faltam medidas {'no meio dos lados' if not meio else 'nos cantos do canal'}")
        if onde - {"camada na superfície"}: P.add("AVISO", f"concentração {c:g}: há cálcio dentro da parede. A espessura da camada deixa de representar o catalisador, e o modelo passa a usar meia parede", quem="modelo")
    return out


def reta(x, y):
    """Mínimos quadrados com intercepto. Devolve a, b, erro de a, erro de b e R2."""
    n, mx, my = len(x), st.mean(x), st.mean(y); sxx = sum((i - mx) ** 2 for i in x)
    b = sum((i - mx) * (j - my) for i, j in zip(x, y)) / sxx; a = my - b * mx
    sq = sum((j - a - b * i) ** 2 for i, j in zip(x, y)); tot = sum((j - my) ** 2 for j in y); s2 = sq / (n - 2) if n > 2 else 0.0
    return a, b, math.sqrt(s2 * (1 / n + mx * mx / sxx)), math.sqrt(s2 / sxx), 1 - sq / tot if tot else 1.0

def reta_origem(x, y):
    b = sum(i * j for i, j in zip(x, y)) / sum(i * i for i in x); sq = sum((j - b * i) ** 2 for i, j in zip(x, y))
    return b, math.sqrt(sq / (len(x) - 1) / sum(i * i for i in x)) if len(x) > 1 else None

def perto(a, b, tol): return a is not None and b is not None and abs(a - b) <= tol

def cinetica(D, W, Q, P):
    """Constante por massa de CaO, m3/(kg s), de cada batelada."""
    G = {k: v["valor"] for k, v in D["gerais"].items()}; unico(D["bateladas"], P); E = {r["ensaio"]: r for r in D["bateladas"] if r["ensaio"]}; A = {}
    for r in D["amostras"]:
        if falta(r, P, ensaio="o código do ensaio", t="o tempo", X="o resultado"): continue
        if r["ensaio"] not in E: P.add("ERRO", f"{r['_id']}: esse ensaio não está na aba Bateladas", r); continue
        if not 0 <= r["X"] <= 100: P.add("ERRO", f"{r['_id']}, {r['t']:g} min: resultado de {r['X']:g}% não é possível", r); continue
        if r["t"] < 0: P.add("ERRO", f"{r['_id']}: tempo negativo", r); continue
        falta(r, P, mede="o que o resultado mede", metodo="o método"); A.setdefault(r["ensaio"], []).append(r)
    out, brancos, lix = [], [], []
    for e, r in sorted(E.items(), key=lambda i: i[1]["tipo"] not in ("peça pura", "sem peça")):
        nome = r["_id"]; S = sorted(A.get(e, []), key=lambda s: s["t"])
        if falta(r, P, tipo="dizer o que foi no balão", oleo="a massa de óleo", etanol="a massa de etanol", T="a temperatura"): continue
        if r["oleo"] <= 0 or r["etanol"] <= 0: P.add("ERRO", f"{nome}: massas de óleo e de etanol precisam ser maiores que zero", r); continue
        raz = r["etanol"] / M_ETOH / (r["oleo"] / M_TG); V = (r["oleo"] / (G["rho_oleo"] or .887) + r["etanol"] / (G["rho_etanol"] or .744)) * 1e-6
        if not 55 <= r["T"] <= 78: P.add("AVISO", f"{nome}: {r['T']:g} °C está fora da faixa combinada, de 60 a 70 °C", r)
        if not 3 <= raz <= 30: P.add("AVISO", f"{nome}: a razão etanol:óleo deu {raz:.1f}. Conferir as massas", r)
        if r["perda"] and r["perda"] > 0.05 * r["etanol"]: P.add("AVISO", f"{nome}: perdeu {100 * r['perda'] / r['etanol']:.0f}% do etanol. A razão molar mudou durante o ensaio", r)
        if r["h_desde"] and r["h_desde"] > 24 and r["tipo"] in ("peça inteira", "peça moída"): P.add("AVISO", f"{nome}: o catalisador ficou {r['h_desde']:g} h guardado depois de calcinar. O CaO perde atividade no ar. Calcinar de novo antes do ensaio", r)
        if r["fases"] == "duas": P.add("AVISO", f"{nome}: o líquido tem duas fases a {r['T']:g} °C. O modelo supõe uma só", r, quem="modelo")
        if not S: P.add("FALTA", f"{nome}: nenhuma amostra na aba Amostras", r); continue
        if len(S) > 2 and max(s["X"] for s in S) <= 1: P.add("AVISO", f"{nome}: todos os resultados são menores que 1%. Conferir se foram digitados como fração (0,35 no lugar de 35)", r)
        if len(S) > 2 and max(s["t"] for s in S) <= 24: P.add("AVISO", f"{nome}: os tempos vão só até {max(s['t'] for s in S):g}. Conferir se estão em horas. A coluna pede minutos", r)
        dentro, fora = [s for s in S if s["dentro"] != "não"], [s for s in S if s["dentro"] == "não"]
        if fora and dentro and fora[-1]["t"] > dentro[-1]["t"]:
            d = fora[-1]["X"] - dentro[-1]["X"]; lix.append(dict(ensaio=nome, antes=dentro[-1]["X"], depois=fora[-1]["X"]))
            if d > 3: P.add("AVISO", f"{nome}: sem as peças, o resultado ainda subiu de {dentro[-1]['X']:g}% para {fora[-1]['X']:g}%. Cálcio dissolvido também está reagindo, e o modelo só tem reação na parede", r, quem="modelo")
        for a, b in zip(dentro, dentro[1:]):
            if b["X"] < a["X"] - 5: P.add("AVISO", f"{nome}: o resultado caiu de {a['X']:g}% para {b['X']:g}% entre {a['t']:g} e {b['t']:g} min. Repetir a análise dessas amostras", r)
        if len({s["mede"] for s in dentro if s["mede"]}) > 1: P.add("AVISO", f"{nome}: há conversão do óleo e rendimento em éster no mesmo ensaio. Usar um só", r)
        pts = [(60 * s["t"], -math.log(1 - s["X"] / 100)) for s in dentro if s["t"] > 0 and s["X"] <= 90]; cedo = len({p[0] for p in pts if p[1] <= 1.61}); branco = r["tipo"] in ("peça pura", "sem peça")
        if cedo < (2 if branco else 5): P.add("FALTA", f"{nome}: {cedo} tempo{'s' if cedo != 1 else ''} com resultado abaixo de 80%. São precisos {'dois' if branco else 'cinco'}. Só o valor final não dá a velocidade da reação", r)
        if len({p[0] for p in pts}) < 2: continue
        x, y = zip(*pts); k, ep = reta_origem(x, y); R2, partida = None, None
        if len({i for i in x}) >= 4:
            a, b, ea, eb, R2 = reta(x, y); atraso = -a / b / 60 if b > 0 else 0
            if b > 0 and a < -2.5 * ea and atraso > 0.05 * max(x) / 60:
                k, ep, partida = b, eb, atraso; P.add("AVISO", f"{nome}: a reação demora cerca de {atraso:.0f} min para engrenar. A constante foi tirada do trecho depois disso", r, quem="modelo")
            if R2 < 0.95 and not branco: P.add("AVISO", f"{nome}: os pontos não formam uma reta (R² = {R2:.2f}). Conferir tempos e resultados antes de usar a constante", r)
        o = dict(ensaio=nome, tipo=r["tipo"], T_C=r["T"], rpm=r["rpm"], fases=r["fases"], razao=raz, V_m3=V, k_obs_1_s=k, ep_k_obs=ep, R2=R2, partida_min=partida, pontos=len(pts), tempos_uteis=cedo)
        if branco: o["k_suporte"] = k * V / (r["m_pecas"] * 1e-3) if r["tipo"] == "peça pura" and r["m_pecas"] else None; brancos.append(o); out.append(o); continue
        if falta(r, P, grupo="o grupo ou a concentração das peças", m_pecas="a massa de peças"): continue
        if not 0.02 <= r["m_pecas"] / r["oleo"] <= 20: P.add("ERRO", f"{nome}: {r['m_pecas']:g} g de peças para {r['oleo']:g} g de óleo não faz sentido. Conferir a unidade", r); continue
        c = conc_de(r["grupo"], D, P, r); g = (W.get(c) or {}).get("ganho", {}).get("media") or (Q.get(c) or {}).get("ganho")
        if c is None: continue
        if c == 0: P.add("ERRO", f"{nome}: o grupo {r['grupo']} é de peças puras. Marcar \"peça pura\" em O que foi no balão", r); continue
        if not g or g <= 0: P.add("FALTA", f"{nome}: falta a carga de CaO das peças com {c:g} g de nitrato (pesagem calcinada ou composição)", r); continue
        mc = r["m_pecas"] * 1e-3 * g / (1 + g); b = next((b for b in brancos if b.get("k_suporte") is not None and perto(b["T_C"], r["T"], 2) and perto(b["razao"], raz, 0.1 * raz)), None)
        sup = b["k_suporte"] * r["m_pecas"] * 1e-3 / (1 + g) if b else 0.0
        o.update(concentracao=c, m_CaO_g=1e3 * mc, CaO_oleo_pct=1e5 * mc / r["oleo"], branco=b["ensaio"] if b else None, k_cat=(k * V - sup) / mc, ep_k_cat=ep * V / mc if ep is not None else None); out.append(o)
        if o["k_cat"] <= 0: P.add("AVISO", f"{nome}: a atividade não passou da peça pura", r)
        elif not 1e-8 <= o["k_cat"] <= 1e-3: P.add("AVISO", f"{nome}: a constante deu {o['k_cat']:.1e} m³/(kg s), muito longe do que se conhece para CaO. Conferir massas, tempos e resultados", r, quem="modelo")
        if o["CaO_oleo_pct"] < 1: P.add("AVISO", f"{nome}: só {o['CaO_oleo_pct']:.2g}% de CaO sobre o óleo. Ver a aba Planejar antes do próximo ensaio", r)
        if not b: P.add("FALTA", f"{nome}: não há ensaio com a peça pura perto de {r['T']:g} °C e {raz:.0f}:1. A atividade da cerâmica fica somada à do CaO")
    return out, lix

def arrhenius(B):
    p = [(1 / (b["T_C"] + 273.15), math.log(b["k_cat"])) for b in B if b["tipo"] == "peça moída" and b.get("k_cat", 0) > 0]
    if len({round(1 / x) for x, _ in p}) < 3: return None
    a, b, _, eb, _ = reta(*zip(*p)); return dict(Ea_kJ_mol=-b * RG / 1e3, ep=eb * RG / 1e3, ln_A=a, n=len(p))

def continuo(D, P):
    G, out = D["gerais"], []; L0 = [r["L"] for r in D["pecas"] if r["L"]]; L = st.mean(L0) if L0 else 29.15
    for r in D["continuo"]:
        if falta(r, P, ensaio="o código da condição", Q="a vazão", X="o resultado", t="o tempo desde a mudança", T_in="a temperatura na entrada", n_pecas="o número de peças", h_leito="a altura do leito", d_tubo="o diâmetro do tubo"): continue
        if not 0 <= r["X"] <= 100: P.add("ERRO", f"{r['_id']}: resultado de {r['X']:g}% não é possível", r); continue
        if min(r["Q"], r["n_pecas"], r["h_leito"], r["d_tubo"]) <= 0: P.add("ERRO", f"{r['_id']}: vazão e dimensões precisam ser maiores que zero", r); continue
        tubo = math.pi / 4 * r["d_tubo"] ** 2 * r["h_leito"] / 1000
        if r["V_liq"] and r["V_liq"] > tubo: P.add("ERRO", f"{r['_id']}: {r['V_liq']:g} mL de líquido não cabem num leito de {tubo:.0f} mL. Conferir diâmetro, altura e volume", r); continue
        if r["T_out"] is not None and abs(r["T_in"] - r["T_out"]) > 3: P.add("AVISO", f"{r['_id']}: {abs(r['T_in'] - r['T_out']):.1f} °C entre entrada e saída. O modelo é isotérmico", r)
        r["_ok"] = True
    for e, R in grupo([r for r in D["continuo"] if r.get("_ok")], lambda r: r["ensaio"]).items():
        R = sorted(R, key=lambda r: r["t"]); ult = [r["X"] for r in R[-3:]]; m = st.mean(ult); r = R[-1]
        regime = len(ult) == 3 and max(ult) - min(ult) <= max(0.1 * m, 1.0)
        if not regime: P.add("FALTA", f"{r['_id']}: as três últimas leituras ainda não são parecidas. Sem isso não há regime", r)
        secao = r["n_pecas"] * L / r["h_leito"] * (G["canais"]["valor"] or 4) * (G["abertura"]["valor"] or .55) ** 2     # mm2 de canal por seção do leito
        out.append(dict(condicao=r["_id"], X_pct=m, dp=st.stdev(ult) if len(ult) > 1 else None, regime=regime, Q_mL_min=r["Q"], T_C=r["T_in"], razao=r["razao"],
                        residencia_min=r["V_liq"] / r["Q"] if r["V_liq"] else None, u_canal_max_mm_s=r["Q"] * 1000 / 60 / secao))
    if out and len({round(o["Q_mL_min"], 3) for o in out}) < 4: P.add("FALTA", f"reator contínuo: {len({round(o['Q_mL_min'], 3) for o in out})} vazões. São precisas quatro para comparar a tendência com o modelo")
    return out

def parametros(c, W, M, B, D, P):
    """Entradas do modelo CFD para uma concentração de impregnação."""
    w = (W.get(c) or {}).get("w_kg_m2", {}).get("media"); m = M.get(c) or {}; o = dict(w_kg_m2=w, casos=[])
    d = (m.get("delta_um") or {}).get("media"); meia = (D["gerais"]["parede"]["valor"] or .1) * 500
    o["delta_um"], o["delta_origem"] = (meia, "meia parede: há cálcio dentro da cerâmica") if "dentro da parede" in m.get("onde", []) else (d, "medido" if d else None)
    if w and o["delta_um"]: o["rho_cat_kg_m3"] = w / (o["delta_um"] * 1e-6)
    po, pc = ([b for b in B if b["tipo"] == t and b.get("k_cat", 0) > 0 and (t == "peça moída" or b["concentracao"] == c)] for t in ("peça moída", "peça inteira"))
    for Ts in faixas([b["T_C"] for b in po + pc]):
        T = round(st.mean(Ts), 1); rot = grupo([x for x in pc if x["T_C"] in Ts and x["rpm"]], lambda x: x["rpm"]); parado = False
        if len(rot) > 1:          # o líquido só se renova dentro dos canais se a rotação der conta
            baixa, alta = (st.mean(x["k_cat"] for x in rot[n]) for n in (min(rot), max(rot))); parado = alta > 1.2 * baixa
            if parado: P.add("AVISO", f"concentração {c:g}, {T:g} °C: a peça inteira reage {alta / baixa:.1f} vezes mais rápido a {max(rot):g} rpm que a {min(rot):g} rpm. O líquido não está circulando direito por dentro dos canais. Repetir com rotação maior")
        elif pc and po and any(x["T_C"] in Ts for x in pc): P.add("FALTA", f"concentração {c:g}, {T:g} °C: repetir a batelada com peça inteira em outra rotação. Ela mostra se o líquido circula por dentro dos canais")
        a, b = ([x["k_cat"] for x in L if x["T_C"] in Ts and not (parado and L is pc and x["rpm"] != max(rot))] for L in (po, pc)); k = st.mean(a) if a else None; kp = st.mean(b) if b else None; s = dict(T_C=T, k_cat=k, k_peca=kp)
        if k and kp:
            e = kp / k; s["eta"], s["eta_origem"] = (e, "medido, peça inteira sobre peça moída") if e < 1 else (1.0, "peça e pó iguais dentro do erro")
            if e > 1.15: P.add("AVISO", f"concentração {c:g}, {T:g} °C: a peça inteira rendeu {e:.2f} vezes o pó. Conferir a massa de CaO e a agitação do ensaio com pó")
            if parado: s["eta_origem"] = "peça inteira sobre peça moída, ainda com efeito da rotação"
            elif 0 < e < 0.97 and o.get("rho_cat_kg_m3"): s["phi"] = phi_de(e); s["D_p_m2_s"] = (o["delta_um"] * 1e-6) ** 2 * k * o["rho_cat_kg_m3"] / s["phi"] ** 2
        elif k and o.get("rho_cat_kg_m3"):
            f = [eta_de(o["delta_um"] * 1e-6 * math.sqrt(k * o["rho_cat_kg_m3"] / Dp)) for Dp in DP_LIT]; s["eta"], s["eta_faixa"], s["eta_origem"] = st.mean(f), f, "estimado com a difusividade de Fonseca (2026)"
        elif kp: s.update(k_cat=kp, eta=1.0, eta_origem="embutido: a constante veio da peça inteira e já inclui a difusão")
        o["casos"].append(s)
    Dp = [(s["D_p_m2_s"], s["T_C"]) for s in o["casos"] if s.get("D_p_m2_s")]
    for s in o["casos"]:
        if Dp and "eta_faixa" in s:          # há difusividade medida em outra temperatura: vale mais que a da literatura
            s["eta"], s["eta_origem"] = eta_de(o["delta_um"] * 1e-6 * math.sqrt(s["k_cat"] * o["rho_cat_kg_m3"] / Dp[-1][0])), f"calculado com a difusividade medida a {Dp[-1][1]:g} °C"; del s["eta_faixa"]
        if w and s.get("eta") and s["k_cat"]: s["k_s_m_s"] = s["eta"] * s["k_cat"] * w; s["Da_ref"] = s["k_s_m_s"] / KM_REF
    return o

def faixas(T, tol=2):
    """Junta temperaturas a menos de 2 °C da primeira do grupo."""
    g = []
    for t in sorted(set(T)):
        if g and t - g[-1][0] <= tol: g[-1].append(t)
        else: g.append([t])
    return g

def regime(Da): return "limitado pela reação (o líquido chega à parede com folga)" if Da < 0.1 else "misto" if Da <= 10 else "limitado pelo transporte"


# ---------------------------------------------------------------- saídas
def semaforo(R, D):
    """Cada entrada do modelo: situação, valor e de onde veio."""
    W, M, B, A, C, G = R["pesagem"], R["microscopia"], R["cinetica"], R["arrhenius"], R["continuo"], D["gerais"]
    tipo = lambda t: [b for b in B if b["tipo"] == t and (b.get("k_cat") or t == "peça pura")]
    Dp = [s["D_p_m2_s"] for o in R["parametros"].values() for s in o["casos"] if s.get("D_p_m2_s")]
    faixa = lambda v, f: f.format(min(v)) if max(v) - min(v) < 1e-3 * abs(max(v)) else f"{f.format(min(v))} a {f.format(max(v))}"
    def linha(nome, v, quem, completo=True): return dict(entrada=nome, pronto=v is not None and bool(completo), situacao="falta" if v is None else "pronto" if completo else "parcial", valor=v or "", origem=quem)
    return [linha("Carga de CaO na parede, w", faixa([1e3 * x["w_kg_m2"]["media"] for x in W.values()], "{:.2f}") + " g/m²" if W else None, "três pesagens de três grupos", any(x["ganho"]["n"] >= 3 for x in W.values())),
            linha("Teor de CaO conferido por análise", ", ".join(f"{x['CaO_pct']:.2f}%" for x in R["composicao"].values()) or None, "FRX, EDS ou titulação, com a peça pura", all(x["fundo_pct"] is not None for x in R["composicao"].values())),
            linha("Espessura da camada", faixa([x["delta_um"]["media"] for x in M.values()], "{:.1f}") + " µm" if M else None, "microscopia, dez medidas", any(x["delta_um"]["n"] + (x["canto_um"] or {"n": 0})["n"] >= 10 for x in M.values())),
            linha("Constante da reação, k_cat", faixa([b["k_cat"] for b in tipo("peça moída")], "{:.2e}") + " m³/(kg s)" if tipo("peça moída") else None, "batelada com peça moída, cinco tempos", any(b["tempos_uteis"] >= 5 for b in tipo("peça moída"))),
            linha("Perda por difusão na camada, η", faixa([s["eta"] for o in R["parametros"].values() for s in o["casos"] if "medido" in s.get("eta_origem", "") or "iguais" in s.get("eta_origem", "")], "{:.2f}") if any("medido" in s.get("eta_origem", "") or "iguais" in s.get("eta_origem", "") for o in R["parametros"].values() for s in o["casos"]) else None, "batelada com peça inteira e com peça moída"),
            linha("Difusividade no poro, D_p", faixa(Dp, "{:.1e}") + " m²/s" if Dp else None, "calculada de η e da espessura"),
            linha("Atividade da cerâmica sem CaO", f"{max(b['k_obs_1_s'] for b in tipo('peça pura')):.1e} 1/s" if tipo("peça pura") else None, "batelada com peça pura"),
            linha("Fases do líquido na temperatura do ensaio", ", ".join(sorted({b["fases"] for b in B if b["fases"] in ("uma", "duas")})) or None, "observar o líquido quente, sem as peças"),
            linha("Cálcio que se dissolve", f"{R['lixiviacao'][0]['antes']:g}% para {R['lixiviacao'][0]['depois']:g}% sem as peças" if R["lixiviacao"] else None, "amostra depois de tirar as peças"),
            linha("Energia de ativação", f"{A['Ea_kJ_mol']:.0f} kJ/mol" if A else None, "peça moída em três temperaturas"),
            linha("Densidade e viscosidade da mistura", f"{G['rho_mist']['valor']:g} g/mL e {G['mu_mist']['valor']:g} mPa·s" if G["rho_mist"]["valor"] and G["mu_mist"]["valor"] else None, "aba Medidas únicas"),
            linha("Conversão contra vazão, para validar", f"{sum(c['regime'] for c in C)} condições em regime" if any(c["regime"] for c in C) else None, "reator contínuo, quatro vazões", len({c["Q_mL_min"] for c in C if c["regime"]}) >= 4)]

def recado(R):
    """Mensagem curta para os alunos, só com o que depende deles."""
    itens = [p for p in R["problemas"] if p["quem"] == "laboratório"]; ordem = {"ERRO": 0, "FALTA": 1, "AVISO": 2}; itens.sort(key=lambda p: ordem[p["nivel"]])
    if not R["linhas"]: return "Oi, pessoal! A planilha ainda está vazia. O primeiro passo é a aba Peças: pesar os grupos crus antes de impregnar.\n"
    minusc = lambda s: s["entrada"][0].lower() + s["entrada"][1:].split(",")[0]; feito = [minusc(s) for s in R["semaforo"] if s["pronto"]]; L = ["Oi, pessoal! Olhei a planilha."]
    if feito: L += ["", "Já dá para usar: " + ", ".join(feito) + "."]
    for nivel, titulo in (("ERRO", "Para corrigir primeiro:"), ("FALTA", "Ainda falta:"), ("AVISO", "Para conferir:")):
        X = [p for p in itens if p["nivel"] == nivel]
        if X: L += ["", titulo] + [f"{i}. " + (f"Aba {p['aba']}, linha {p['linha']}. " if p["aba"] else "") + p["texto"][0].upper() + p["texto"][1:] + "." for i, p in enumerate(X[:8], 1)]
        if len(X) > 8: L += [f"E mais {len(X) - 8} do mesmo tipo. Resolvendo esses, eu olho o resto."]
    prox = next((s for s in R["semaforo"] if not s["pronto"]), None)
    if not itens: L += ["", "Está tudo certo com o que foi preenchido."]
    if prox: L += ["", f"Próxima medida da lista: {minusc(prox)} ({prox['origem']})."]
    return re.sub(r"(?<=\d)\.(?=\d)", ",", "\n".join(L + ["", "Qualquer dúvida, me chamem.", ""]))

def g(x, f="{:.4g}"): return "falta" if x is None else f.format(x)

def relatorio(R):
    L = [f"# Dados do laboratório: {R['arquivo']}", "", "## O que o modelo já tem", "", "| Entrada do modelo | Situação | Valor | De onde vem |", "|---|---|---|---|"]
    L += [f"| {s['entrada']} | {s['situacao']} | {s['valor']} | {s['origem']} |" for s in R["semaforo"]]
    L += ["", "## Para digitar no STAR-CCM+", ""]
    if not any(s.get("k_s_m_s") for o in R["parametros"].values() for s in o["casos"]): L += ["Ainda não. São precisas a carga de CaO e ao menos uma batelada com cinco tempos.", ""]
    else:
        L += ["`washcoat_factor` recebe o valor direto, sem `rho_washcoat` nem `delta_washcoat`. `r_wall` continua com a mesma definição.", "", "| Peças | T (°C) | `washcoat_factor` (kg/m²) | `k_cat` (m³/kg s) | `eta_washcoat` | Origem de η | Da na referência | Regime |", "|---|---:|---:|---:|---:|---|---:|---|"]
        for c, o in R["parametros"].items():
            L += [f"| {c:g} g em 50 mL | {s['T_C']:g} | {o['w_kg_m2']:.3e} | {s['k_cat']:.3e} | {s['eta']:.2f} | {s['eta_origem']} | {s['Da_ref']:.3f} | {regime(s['Da_ref'])} |" for s in o["casos"] if s.get("k_s_m_s")]
        L += ["", "Da na referência vale para 1 mm/s no canal e D = 7,0e-11 m²/s. Para o valor exato, rodar `scripts/referencia_canal_quadrado.py` com o k_s medido.", ""]
    L += ["Fluxos de parede, em kg por kmol de óleo consumido:", ""] + [f"- `Flux_{k}`: `{v:.3f}*${{r_wall}}`" for k, v in R["fluxos"].items()] + ["", "| Etanol:óleo | `Y_TG` na entrada | `Y_EtOH` na entrada |", "|---:|---:|---:|"]
    L += [f"| {z} | {e['Y_TG']:.4f} | {e['Y_EtOH']:.4f} |" for z, e in R["entrada"].items()] + [""]
    if R["cinetica"]: L += ["## Bateladas", "", "| Ensaio | O que foi no balão | T (°C) | Etanol:óleo | CaO/óleo (%) | k_obs (1/s) | k_cat (m³/kg s) | Erro | R² |", "|---|---|---:|---:|---:|---:|---:|---:|---:|"] + [f"| {b['ensaio']} | {b['tipo']} | {b['T_C']:g} | {b['razao']:.1f} | {g(b.get('CaO_oleo_pct'), '{:.1f}')} | {b['k_obs_1_s']:.2e} | {g(b.get('k_cat'), '{:.2e}')} | {g(b.get('ep_k_cat'), '{:.1e}')} | {g(b['R2'], '{:.3f}')} |" for b in R["cinetica"]] + [""]
    if R["continuo"]: L += ["## Reator contínuo", "", "| Condição | Vazão (mL/min) | T (°C) | Tempo no leito (min) | Resultado (%) | Regime | Velocidade máxima no canal (mm/s) |", "|---|---:|---:|---:|---:|---|---:|"] + [f"| {c['condicao']} | {c['Q_mL_min']:g} | {c['T_C']:g} | {g(c['residencia_min'], '{:.0f}')} | {c['X_pct']:.1f} ± {g(c['dp'], '{:.1f}')} | {'sim' if c['regime'] else 'não'} | {c['u_canal_max_mm_s']:.2f} |" for c in R["continuo"]] + ["", "A velocidade máxima supõe que todo o líquido passa por dentro dos canais. No leito aleatório parte dele contorna as peças.", ""]
    L += ["## Pendências", ""] + ([f"- {p['nivel']}" + (f", aba {p['aba']}, linha {p['linha']}" if p["aba"] else "") + f": {p['texto']} ({p['quem']})" for p in R["problemas"]] or ["- nenhuma"])
    return "\n".join(L) + "\n"

def processar(caminho):
    P = Problemas(); D = ler(caminho, P); W, _, g0 = pesagem(D, P); Q = composicao(D, W, P); M = microscopia(D, P); B, lix = cinetica(D, W, Q, P); C = continuo(D, P)
    conc = sorted(set(W) | {b["concentracao"] for b in B if b.get("concentracao")}); raz = sorted({round(b["razao"]) for b in B} | {c["razao"] for c in C if c["razao"]}) or [9]
    R = dict(arquivo=pathlib.Path(caminho).name if isinstance(caminho, (str, pathlib.Path)) else "planilha", linhas=sum(len(D[a]) for a in ABAS), pesagem=W, ganho_peca_pura=g0, composicao=Q, microscopia=M, cinetica=B, lixiviacao=lix, arrhenius=arrhenius(B), continuo=C,
             parametros={c: parametros(c, W, M, B, D, P) for c in conc}, fluxos=fluxos(), entrada={f"{z:g}": entrada(z) for z in raz}, problemas=P)
    R["semaforo"] = semaforo(R, D); return R

def mais_nova(pasta):
    x = sorted((p for p in pathlib.Path(pasta).glob("*.xlsx") if not p.name.startswith("~$")), key=lambda p: p.stat().st_mtime)
    if not x: raise SystemExit(f"Nenhuma planilha .xlsx em {pasta}")
    return x[-1]

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("planilha", nargs="?"); a.add_argument("--saida", default=AQUI / "saida"); a = a.parse_args()
    R = processar(a.planilha or mais_nova(AQUI / "dados")); s = pathlib.Path(a.saida); s.mkdir(parents=True, exist_ok=True)
    (s / "recado.txt").write_text(recado(R), encoding="utf-8"); (s / "resumo.md").write_text(relatorio(R), encoding="utf-8"); (s / "parametros.json").write_text(json.dumps(R, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(relatorio(R)); print("=" * 60 + "\nRECADO PARA O LABORATÓRIO\n" + "=" * 60); print(recado(R)); print(f"Gravado em {s}")
