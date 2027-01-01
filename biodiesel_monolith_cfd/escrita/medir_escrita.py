#!/usr/bin/env python3
"""Mede marcas de texto artificial em português acadêmico e compara com dissertações humanas.

Uso:
  python3 medir_escrita.py arquivo.tex [outro.tex ...]     relatório com linhas e comparação
  python3 medir_escrita.py --so-numeros arquivo.tex        apenas a tabela
  python3 medir_escrita.py --gerar-referencia pasta_txt    recalcula referencia_humana.json

Só usa a biblioteca padrão. A referência guarda estatísticas, nunca trechos das obras.
"""
import json, pathlib, re, statistics as st, sys

AQUI = pathlib.Path(__file__).resolve().parent
REF = AQUI / "referencia_humana.json"
V = r"(?:destacar|ressaltar|registrar|notar|observar|mencionar|salientar|lembrar|dizer|explicitar|frisar|enfatizar|comentar|separar|distinguir|dimensionar|delimitar|detalhar|apontar|deduzir|contrastar|fix[áa]-l[ao]s?|faz[êe]-lo|diz[êe]-lo|declar[áa]-lo)"

# nome: (regex, orientação). Taxas em ocorrências por mil palavras.
MARCAS = {
 "anúncio vazio": (rf"\b(?:conv[ée]m|cabe|vale|importa|resta)\b,?(?:\s+\w+,?){{0,3}}?\s+{V}\b|\bmerec(?:e|em)\b|\b(?:registre|note|ressalte|frise|destaque|observe|saliente)-se\b|\bé (?:importante|interessante|preciso|necessário|fundamental) {V}\b",
   "corte o anúncio e comece pela informação"),
 "não X, e sim Y": (r"\bnão\b[^.;:]{1,90}?(?:,\s*e sim\b|,?\s*mas sim\b|,?\s*mas também\b)|\bnão (?:apenas|só|somente)\b|\bem (?:lugar|vez) de\b",
   "afirme direto o que é, sem negar antes o que não é"),
 "dois-pontos na frase": (r"(?<![\d])[a-zà-ú\)]:\s+[a-zà-ú]", "transforme em oração com sujeito e verbo"),
 "ponto e vírgula": (r";", "prefira ponto final"),
 "travessão": (r"—|\s–\s|---", "use vírgula, parênteses ou ponto"),
 "tríade": (r"\b[\wÀ-ú-]{4,}, [\wÀ-ú-]{4,} e [\wÀ-ú-]{4,}\b", "confira se os três itens são mesmo necessários"),
 "termo inflado": (r"\b(?:crucia(?:l|is)|robust[ao]s?|abrangentes?|notáve(?:l|is)|imprescindíve(?:l|is)|intrincad[ao]s?|inovador(?:a|as|es)?|multifacetad[ao]s?|sinergia|holístic[ao]s?|papel (?:crucial|fundamental|central|essencial|importante)|lança(?:r|m)? luz|abre(?:m)? caminho|desempenha(?:m)? um papel)\b",
   "troque por dado, medida ou consequência"),
 "metáfora ou coloquial": (r"\b(?:enxerga(?:m)?|cravad[ao]s?|derrub(?:a|ou|ar)|gratuit[ao]s?|remédio|felizmente|infelizmente|a rigor|sem rodeios|honestidade|tentador(?:a)?|de uma só vez|o preço (?:dess|dest|d)\w*|por assim dizer|não por acaso|joelho)\b",
   "use o termo técnico"),
 "isso sem substantivo": (r"(?:(?<=[.!?] )|^)(?:Isso|Isto)\s+(?!posto|é, )\w+|(?:(?<=[.!?] )|^)(?:Esse|Essa|Esses|Essas|Este|Esta)\s+(?:é|foi|são|significa|mostra|indica|permite|implica)\b",
   "diga o nome do que 'isso' retoma"),
}
CONECTIVOS = r"(?:Portanto|Assim|Dessa forma|Desse modo|Além disso|Ademais|Contudo|Entretanto|No entanto|Porém|Todavia|Por outro lado|Por sua vez|Nesse sentido|Nesse contexto|Por fim|Em suma|Ou seja|Logo|Consequentemente|Em contrapartida|Embora|Diante d\w+)\b"

def prosa_tex(t):
    """Devolve [(linha, parágrafo limpo)] a partir de LaTeX."""
    fora = re.compile(r"\\begin\{(equation|align|table|figure|tabular|longtable|tikzpicture|displaymath)\*?\}.*?\\end\{\1\*?\}", re.S)
    t = re.sub(r"(?<!\\)%[^\n]*", "", t)
    t = fora.sub(lambda m: "\n" * m.group(0).count("\n"), t)
    t = re.sub(r"\\\[.*?\\\]", lambda m: "\n" * m.group(0).count("\n"), t, flags=re.S)
    pars, ini, buf = [], 1, []
    for n, l in enumerate(t.split("\n"), 1):
        if l.strip() and not re.match(r"\s*\\(?:chapter|section|subsection|label|input|addcontentsline|markboth|begin|end|noindent|vspace|centering|itemsep|newpage|cleardoublepage)\b(?!.*[a-zà-ú]{3,} [a-zà-ú]{2,} )", l):
            if not buf: ini = n
            buf.append(l)
        elif buf: pars.append((ini, " ".join(buf))); buf = []
    if buf: pars.append((ini, " ".join(buf)))
    out = []
    for n, p in pars:
        p = re.sub(r"\$[^$]*\$", "X", p)
        p = re.sub(r"\\(?:SI|num|si|SIrange|qty)\*?(?:\[[^\]]*\])?\{[^}]*\}(?:\{[^}]*\}){0,2}", "9", p)
        p = re.sub(r"\\(?:eqref|ref|label|parencite|cite)\*?(?:\[[^\]]*\])*\{[^}]*\}", "", p)
        p = re.sub(r"\\textcite(?:\[[^\]]*\])*\{([A-Za-z]+)\d*\w?\}", r"\1", p)
        for _ in range(3): p = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?\{([^{}]*)\}", r"\1", p)
        p = re.sub(r"\\[a-zA-Z]+\*?|[{}~]", " ", p).replace("\\,", " ").replace("\\", " ")
        p = re.sub(r"\s+", " ", p).strip()
        if len(p.split()) >= 6: out.append((n, p))
    return out

def prosa_txt(t):
    """Parágrafos corridos em português de um texto extraído de PDF."""
    t = re.sub(r"(\w)-\n(\w)", r"\1\2", t)
    corte = [m.start() for m in re.finditer(r"\n\s*(?:\d+\.?\s*)?REFER[ÊE]NCIAS(?: BIBLIOGR[ÁA]FICAS)?\s*\n", t)]
    if corte and corte[-1] > 0.5 * len(t): t = t[:corte[-1]]
    out = []
    for b in re.split(r"\n\s*\n", t):
        p = re.sub(r"\s+", " ", b).strip(); w = p.split()
        if len(w) < 30 or not re.search(r"[.;:]$", p): continue
        pt = sum(x.lower() in {"que","de","não","uma","são","foi","para","com","da","do","os","as","em","um"} for x in w) / len(w)
        letras = sum(c.isalpha() for c in p) / len(p)
        if pt > 0.17 and letras > 0.72 and not re.search(r"\.{5,}", p): out.append((0, p))
    return out

def frases(p): return [f for f in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý])", p) if len(f.split()) > 2]

def medir(pars):
    tx = [p for _, p in pars]; n = sum(len(p.split()) for p in tx) or 1
    fr = [f for p in tx for f in frases(p)]; L = [len(f.split()) for f in fr] or [0]
    r = {k: 1000 * sum(len(re.findall(rx, p, re.I if k != "isso sem substantivo" else 0)) for p in tx) / n for k, (rx, _) in MARCAS.items()}
    r["frase média (palavras)"] = st.mean(L)
    r["variação do tamanho"] = (st.pstdev(L) / st.mean(L)) if st.mean(L) else 0
    r["frases abertas por conectivo (%)"] = 100 * sum(bool(re.match(CONECTIVOS, f)) for f in fr) / max(1, len(fr))
    return n, r

def quantil(v, q): v = sorted(v); i = q * (len(v) - 1); a = int(i); return v[a] + (v[min(a + 1, len(v) - 1)] - v[a]) * (i - a)

def gerar(pasta):
    M = []
    for f in sorted(pathlib.Path(pasta).glob("*.txt")):
        n, r = medir(prosa_txt(f.read_text(errors="ignore")))
        if n >= 4000: M.append((f.stem, n, r))
    ref = {"obras": len(M), "palavras": sum(n for _, n, _ in M),
           "faixa": {k: {"p10": round(quantil([r[k] for *_, r in M], .10), 3), "mediana": round(quantil([r[k] for *_, r in M], .5), 3), "p90": round(quantil([r[k] for *_, r in M], .90), 3)} for k in M[0][2]}}
    REF.write_text(json.dumps(ref, ensure_ascii=False, indent=1)); print(f"referência: {ref['obras']} obras, {ref['palavras']} palavras"); return ref

def main(a):
    if a and a[0] == "--gerar-referencia": gerar(a[1]); return 0
    so = "--so-numeros" in a; arq = [x for x in a if not x.startswith("--")]
    if not arq: print(__doc__); return 2
    pars = {f: prosa_tex(pathlib.Path(f).read_text()) for f in arq}
    n, r = medir([p for v in pars.values() for p in v]); ref = json.loads(REF.read_text())["faixa"] if REF.exists() else {}
    print(f"{n} palavras de prosa\n{'marca':34s}{'seu texto':>10s}{'humano p10':>12s}{'mediana':>9s}{'p90':>8s}")
    alerta = []
    for k, x in r.items():
        f = ref.get(k); fora = f and (x > f["p90"] * 1.0001 or (k not in MARCAS and x < f["p10"]))
        if fora: alerta.append(k)
        print(f"{k:34s}{x:10.2f}" + (f"{f['p10']:12.2f}{f['mediana']:9.2f}{f['p90']:8.2f}" if f else "") + ("   FORA DA FAIXA" if fora else ""))
    if not so:
        for k in MARCAS:
            rx, dica = MARCAS[k]; oc = [(f, l, "..." + p[max(0, m.start() - 35):m.end() + 35] + "...") for f, v in pars.items() for l, p in v for m in re.finditer(rx, p, re.I if k != "isso sem substantivo" else 0)]
            if oc and (k in alerta or k in ("anúncio vazio", "metáfora ou coloquial", "termo inflado", "travessão")):
                print(f"\n{k}: {len(oc)}. {dica}.")
                for f, l, s in oc[:25]: print(f"  {pathlib.Path(f).name}:{l}  {s[:150]}")
    return 1 if alerta else 0

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
