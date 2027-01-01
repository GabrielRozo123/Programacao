#!/usr/bin/env python3
"""Converte as medidas do laboratório nos parâmetros do modelo CFD da rota etílica.

Lê os CSV de dados/ (mesmos nomes e cabeçalhos de modelos/), valida, calcula e grava
saida/parametros.json e saida/parametros.md. Só usa a biblioteca padrão.

  python3 processar.py [--dados PASTA] [--saida PASTA]
"""
import argparse, csv, json, math, pathlib, statistics as st

AQUI = pathlib.Path(__file__).resolve().parent
M_TG, M_ETOH, M_GL, M_CAO = 872.00, 46.069, 92.094, 56.077
M_FAEE = (M_TG + 3 * M_ETOH - M_GL) / 3              # fecha a massa exatamente
SAL = {"anidro": 164.088, "tetrahidratado": 236.149}  # Ca(NO3)2
DP_LIT = {"inferior": 3.0e-13, "superior": 4.4e-12}   # Fonseca (2026), m2/s
RG = 8.314462618

def num(s):
    s = (s or "").strip().replace(",", ".")
    return float(s) if s else None

def ler(pasta, nome, numericos, probl):
    p = pathlib.Path(pasta) / nome
    if not p.exists(): return []
    linhas = [l for l in p.read_text(encoding="utf-8-sig").splitlines() if l.strip() and not l.startswith("#")]
    out = []
    for i, r in enumerate(csv.DictReader(linhas, delimiter=";"), 2):
        try: out.append({k: (num(v) if k in numericos else (v or "").strip()) for k, v in r.items() if k})
        except ValueError as e: probl.append(("ERRO", f"{nome}, linha {i}: {e}"))
    return out

def resumo(v):
    return {"media": st.mean(v), "dp": st.stdev(v) if len(v) > 1 else None, "n": len(v)}

def fluxos():
    """Coeficientes mássicos por mol de TG consumido, kg/kmol. A soma é zero."""
    return {"TG": -M_TG, "EtOH": -3 * M_ETOH, "FAEE": 3 * M_FAEE, "GL": M_GL}

def entrada(razao):
    t = M_TG + razao * M_ETOH
    return {"Y_TG": M_TG / t, "Y_EtOH": razao * M_ETOH / t}

def eta_de(phi): return math.tanh(phi) / phi if phi > 1e-9 else 1.0

def phi_de(eta):
    a, b = 1e-6, 1e3
    for _ in range(200):
        m = (a + b) / 2
        a, b = (m, b) if eta_de(m) > eta else (a, m)
    return (a + b) / 2

def reta_origem(x, y):
    b = sum(i * j for i, j in zip(x, y)) / sum(i * i for i in x)
    sq = sum((j - b * i) ** 2 for i, j in zip(x, y)); tot = sum(j * j for j in y)
    return b, math.sqrt(sq / (len(x) - 1) / sum(i * i for i in x)) if len(x) > 1 else None, 1 - sq / tot if tot else None

def grupo(linhas, *chaves):
    g = {}
    for r in linhas: g.setdefault(tuple(r.get(c) for c in chaves), []).append(r)
    return g

def area_peca(a, t, l, n, externas=True):
    """Área recoberta em m2. A peça inteira é mergulhada na solução, então as faces laterais externas também contam."""
    A = 4 * a * l * n
    if externas and t: A += 4 * (math.sqrt(n) * a + (math.sqrt(n) + 1) * t) * l
    return A * 1e-6

def pesagem(L, probl):
    out = {}
    for (conc,), R in grupo(L, "concentracao").items():
        w, ganho, est = [], [], []
        for r in R:
            a, l, n = r["abertura_mm"], r["comprimento_mm"], r["n_canais"]
            crua, seca, calc = r["m_crua_g"], r["m_seca_g"], r["m_calcinada_g"]
            if None in (a, l, n, crua): probl.append(("ERRO", f"pesagem {r['peca']}: falta massa crua, abertura, comprimento ou número de canais")); continue
            A = area_peca(a, r.get("parede_mm"), l, n, (r.get("faces_externas") or "sim").lower() != "nao")
            if calc is not None:
                if calc <= crua: probl.append(("ERRO", f"pesagem {r['peca']}: massa calcinada menor ou igual à crua")); continue
                if seca is not None and calc > seca: probl.append(("ERRO", f"pesagem {r['peca']}: a calcinação não pode aumentar a massa")); continue
                w.append((calc - crua) * 1e-3 / A); ganho.append(100 * (calc - crua) / crua)
            elif seca is not None:
                est.append({s: (seca - crua) * M_CAO / M * 1e-3 / A for s, M in SAL.items()})
        o = {}
        if w: o = {"w_kg_m2": resumo(w), "ganho_pct": resumo(ganho), "origem": "medido"}
        elif est:
            o = {"w_kg_m2": {"faixa": [min(e["tetrahidratado"] for e in est), max(e["anidro"] for e in est)]}, "origem": "estimado do nitrato"}
            probl.append(("AVISO", f"concentração {conc}: sem massa calcinada. O CaO foi estimado pelo nitrato e não deve ser usado como medida"))
        if w and len(w) < 3: probl.append(("AVISO", f"concentração {conc}: menos de três peças pesadas"))
        if o: out[conc] = o
    return out

def composicao(L, W, probl):
    """Ganho de CaO pela análise química, descontado o cálcio da peça pura, contra o ganho por pesagem."""
    puro = [r["CaO_pct"] for r in L if r["concentracao"] in ("0", "pura") and r["CaO_pct"] is not None]; out = {}
    if L and not puro: probl.append(("AVISO", "composição sem a peça pura: o cálcio de fundo da cerâmica não pode ser descontado"))
    f0 = st.mean(puro) if puro else 0.0
    for (conc,), R in grupo([r for r in L if r["concentracao"] not in ("0", "pura") and r["CaO_pct"] is not None], "concentracao").items():
        f = st.mean(r["CaO_pct"] for r in R); g = 100 * (f - f0) / (100 - f); out[conc] = {"CaO_pct": f, "fundo_pct": f0, "ganho_pct": g}
        p = W.get(conc, {}).get("ganho_pct", {}).get("media")
        if p and abs(g - p) > 0.2 * p: probl.append(("AVISO", f"concentração {conc}: a análise química indica ganho de {g:.2f}% e a pesagem, {p:.2f}%. Parte da massa pode não ser CaO"))
    return out

def microscopia(L, probl):
    out = {}
    for (conc,), R in grupo(L, "concentracao").items():
        v = [r["espessura_um"] for r in R if r["espessura_um"]]; loc = sorted({r["local"] for r in R})
        if v:
            out[conc] = {"delta_um": resumo(v), "local": loc}
            if len(v) < 10: probl.append(("AVISO", f"concentração {conc}: menos de dez medidas de espessura"))
        if len(loc) > 1: probl.append(("AVISO", f"concentração {conc}: o óxido aparece em mais de um local {loc}. Decidir a representação no modelo"))
    return out

def batelada(L, probl):
    out, k0 = [], {}
    for r in L:
        if r["conversao_pct"] is not None and not 0 <= r["conversao_pct"] <= 100: probl.append(("ERRO", f"batelada {r['ensaio']}: conversão fora de 0 a 100%")); r["conversao_pct"] = None
        if r["T_C"] and not 55 <= r["T_C"] <= 75: probl.append(("AVISO", f"batelada {r['ensaio']}: {r['T_C']} °C está fora da faixa prevista de 60 a 70 °C"))
        if not r["metodo"]: probl.append(("AVISO", f"batelada {r['ensaio']}: método de quantificação não informado"))
    G = grupo([r for r in L if r["conversao_pct"] is not None], "forma", "concentracao", "T_C", "razao_molar")
    for (forma, conc, T, raz), R in sorted(G.items(), key=lambda g: g[0][0] != "branco"):
        P = [(60 * r["tempo_min"], -math.log(1 - r["conversao_pct"] / 100)) for r in R if r["tempo_min"] and r["conversao_pct"] < 95]
        if len({p[0] for p in P}) < 4: probl.append(("AVISO", f"{forma}, {conc}, {T} °C: menos de quatro tempos abaixo de 95%. Rendimento final não fornece cinética")); 
        if len(P) < 2: continue
        k, ep, r2 = reta_origem(*zip(*P))
        if forma == "branco": k0[(T, raz)] = k; continue
        V, m = R[0]["volume_mL"], R[0]["massa_CaO_g"]
        if not (V and m): probl.append(("ERRO", f"{forma}, {conc}, {T} °C: falta volume ou massa de CaO")); continue
        b = k0.get((T, raz)); f = V * 1e-6 / (m * 1e-3)
        out.append({"forma": forma, "concentracao": conc, "T_C": T, "razao_molar": raz, "k_obs_1_s": k, "erro_padrao": ep, "r2_origem": r2,
                    "k_branco_1_s": b, "k_cat_m3_kg_s": (k - (b or 0)) * f, "ep_k_cat": ep * f if ep else None, "pontos": len(P)})
    if out and not k0: probl.append(("AVISO", "sem ensaio branco com a peça pura. A atividade do suporte fica embutida na do CaO"))
    if any(o["forma"] == "peca" for o in out) and not any(o["forma"] == "po" for o in out):
        probl.append(("AVISO", "só há batelada com peça inteira. A constante é aparente e já contém a difusão: usar eta = 1 no modelo para não contar a resistência interna duas vezes"))
    return out

def arrhenius(B):
    P = [(1 / (b["T_C"] + 273.15), math.log(b["k_cat_m3_kg_s"])) for b in B if b["forma"] == "po" and b["k_cat_m3_kg_s"] > 0]
    if len({p[0] for p in P}) < 3: return None
    x, y = zip(*P); mx, my = st.mean(x), st.mean(y)
    a = sum((i - mx) * (j - my) for i, j in P) / sum((i - mx) ** 2 for i in x)
    return {"Ea_kJ_mol": -a * RG / 1e3, "A_m3_kg_s": math.exp(my - a * mx), "temperaturas": len(set(x))}

def parametros(conc, W, D, B, probl):
    w = W.get(conc, {}).get("w_kg_m2", {}).get("media"); d = D.get(conc, {}).get("delta_um", {}).get("media")
    po = [b for b in B if b["forma"] == "po"]; pc = [b for b in B if b["forma"] == "peca" and b["concentracao"] == conc]
    o = {"w_kg_m2": w, "delta_um": d}
    if not (w and d): return o
    o["rho_cat_kg_m3"] = w / (d * 1e-6)
    par = next(((p, q) for p in po for q in pc if p["T_C"] == q["T_C"] and p["razao_molar"] == q["razao_molar"]), None)
    if par:
        eta = par[1]["k_cat_m3_kg_s"] / par[0]["k_cat_m3_kg_s"]; kv = par[0]["k_cat_m3_kg_s"] * o["rho_cat_kg_m3"]
        if 0 < eta < 1:
            phi = phi_de(eta); o.update(origem_eta="medido (peça / pó)", eta=eta, phi=phi, D_p_m2_s=(d * 1e-6) ** 2 * kv / phi ** 2, k_s_m_s=eta * par[0]["k_cat_m3_kg_s"] * w)
        else: probl.append(("AVISO", f"concentração {conc}: a razão entre peça e pó deu {eta:.2f}. Conferir agitação e massa de CaO"))
    if "eta" not in o and po:
        kv = po[0]["k_cat_m3_kg_s"] * o["rho_cat_kg_m3"]; o["origem_eta"] = "literatura (faixa de D_p)"
        for n, Dp in DP_LIT.items():
            e = eta_de(d * 1e-6 * math.sqrt(kv / Dp)); o[f"eta_{n}"] = e; o[f"k_s_{n}_m_s"] = e * po[0]["k_cat_m3_kg_s"] * w
    return o

def processar(dados):
    P = []
    N = {"peca", "concentracao", "faces_externas", "sal", "observacao", "local", "ensaio", "forma", "metodo"}
    def L(nome, cols): return ler(dados, nome, set(cols.split()) - N, P)
    W = pesagem(L("pesagem.csv", "abertura_mm parede_mm comprimento_mm n_canais m_crua_g m_seca_g m_calcinada_g n_impregnacoes"), P)
    D = microscopia(L("microscopia.csv", "espessura_um"), P)
    Q = composicao(L("composicao.csv", "CaO_pct desvio_pct n_pontos"), W, P)
    B = batelada(L("batelada.csv", "T_C razao_molar volume_mL massa_CaO_g tempo_min conversao_pct rotacao_rpm"), P)
    C = L("reator_continuo.csv", "T_C razao_molar vazao_mL_min diametro_mm comprimento_leito_mm n_pecas conversao_pct incerteza_pct tempo_ate_regime_min")
    conc = sorted(set(W) | set(D))
    raz = sorted({b["razao_molar"] for b in B if b["razao_molar"]} | {c["razao_molar"] for c in C if c["razao_molar"]}) or [9.0]
    return {"parametros": {c: parametros(c, W, D, B, P) for c in conc}, "pesagem": W, "microscopia": D, "composicao": Q, "cinetica": B, "arrhenius": arrhenius(B),
            "reator_continuo": C, "fluxos_kg_kmol": fluxos(), "entrada": {str(r): entrada(r) for r in raz},
            "problemas": [{"nivel": n, "texto": t} for n, t in P]}

def relatorio(R):
    f = lambda x: "ausente" if x is None else (f"{x:.4g}" if isinstance(x, float) else str(x)); L = ["# Parâmetros para o STAR-CCM+", ""]
    L += ["## Problemas encontrados nos dados", ""] + ([f"- {p['nivel']}: {p['texto']}" for p in R["problemas"]] or ["- nenhum"]) + [""]
    L += ["## Fluxos de parede, em kg por kmol de TG consumido", "", "| Espécie | Coeficiente |", "|---|---:|"] + [f"| {k} | {v:+.3f} |" for k, v in R["fluxos_kg_kmol"].items()] + [f"| soma | {sum(R['fluxos_kg_kmol'].values()):.1e} |", ""]
    L += ["## Composição de entrada", "", "| Etanol:TG | Y_TG | Y_EtOH |", "|---:|---:|---:|"] + [f"| {k} | {v['Y_TG']:.4f} | {v['Y_EtOH']:.4f} |" for k, v in R["entrada"].items()] + [""]
    for c, o in R["parametros"].items(): L += [f"## Concentração {c}", ""] + [f"- {k}: {f(v)}" for k, v in o.items()] + [""]
    if R["cinetica"]: L += ["## Cinética", "", "| Forma | Conc. | T (°C) | k_cat (m³/kg s) | erro | R² |", "|---|---|---:|---:|---:|---:|"] + [f"| {b['forma']} | {b['concentracao']} | {f(b['T_C'])} | {f(b['k_cat_m3_kg_s'])} | {f(b['ep_k_cat'])} | {f(b['r2_origem'])} |" for b in R["cinetica"]] + [""]
    return "\n".join(L)

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--dados", default=AQUI / "dados"); a.add_argument("--saida", default=AQUI / "saida"); a = a.parse_args()
    R = processar(a.dados); s = pathlib.Path(a.saida); s.mkdir(exist_ok=True)
    (s / "parametros.json").write_text(json.dumps(R, ensure_ascii=False, indent=1)); (s / "parametros.md").write_text(relatorio(R)); print(relatorio(R))
