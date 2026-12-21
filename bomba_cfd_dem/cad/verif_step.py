"""Verificação independente do Bomba_nomeada.step (lê só o texto do STEP, sem CadQuery).

Para cada face nomeada, confere tipo e posição da superfície de base:
planos (z ou y), cilindros (raio e eixo) e cones.
"""
import re, sys, os, math
from collections import defaultdict

arq = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "Bomba_nomeada.step")
txt = open(arq).read().replace("\n", "")
E = {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(r"#(\d+)\s*=\s*([A-Z_0-9]+)\((.*?)\);", txt)}
# entidades complexas ("#n = ( BOUNDED_SURFACE() B_SPLINE_SURFACE(...) ... );") = superfícies B-spline
for m in re.finditer(r"#(\d+)\s*=\s*\(\s*([A-Z_0-9]+)\(", txt):
    E.setdefault(m.group(1), ("B_SPLINE_COMPLEXA", ""))

def num(s):
    return float(s.replace("E", "e"))
def ponto(i):
    return tuple(num(v) for v in re.search(r"\(([^()]*)\)\s*$", E[i][1]).group(1).split(","))
def eixo(i):  # AXIS2_PLACEMENT_3D('',#p,#d,#r)
    ids = re.findall(r"#(\d+)", E[i][1])
    return ponto(ids[0]), ponto(ids[1])

faces = defaultdict(list)
for i, (t, a) in E.items():
    if t != "ADVANCED_FACE": continue
    nm = re.match(r"'([^']*)'", a).group(1)
    surf = re.findall(r"#(\d+)", a)[-1]
    st, sa = E[surf]
    info = {"tipo": st}
    if st in ("PLANE", "CYLINDRICAL_SURFACE", "CONICAL_SURFACE", "TOROIDAL_SURFACE"):
        ax = re.findall(r"#(\d+)", sa)[0]
        info["orig"], info["dir"] = eixo(ax)
        nums = re.findall(r",\s*([-0-9.E+]+)", sa)
        if st == "CYLINDRICAL_SURFACE": info["R"] = num(nums[0])
    faces[nm].append(info)

falhas = []
def checa(cond, msg):
    if not cond: falhas.append(msg)

for nm, lst in sorted(faces.items()):
    tipos = sorted({f["tipo"] for f in lst})
    print(f"{nm:12s} {len(lst):3d} faces  {tipos}")

ok_z = lambda f, z: f["tipo"] == "PLANE" and abs(abs(f["dir"][2]) - 1) < 1e-9 and abs(f["orig"][2] - z) < 1e-6
for f in faces["if_succao"]: checa(ok_z(f, 60.0), "if_succao fora de z=60")
for f in faces["entrada"]: checa(ok_z(f, 350.0), "entrada fora de z=350")
RIF = 90.5
cil = lambda f, R: (f["tipo"] == "CYLINDRICAL_SURFACE" and abs(f["R"] - R) < 1e-6
                    and abs(f["dir"][2]) > 0.999999 and math.hypot(*f["orig"][:2]) < 1e-6)
for f in faces["if_voluta"]: checa(cil(f, RIF), "if_voluta não é cilindro r=90,5 no eixo z")
for f in faces["aro"]: checa(cil(f, RIF), "aro não é cilindro r=90,5")
for f in faces["eixo"]: checa(cil(f, 20.0), "eixo não é cilindro r=20")
for f in faces["anel"]: checa(ok_z(f, 56.0), "anel fora de z=56")
for f in faces["cubo_ext"]: checa(ok_z(f, -5.0), "cubo_ext fora de z=-5")
de = faces["disco_ext"]
checa(sorted(f["tipo"] for f in de) == ["CYLINDRICAL_SURFACE", "PLANE", "TOROIDAL_SURFACE"], "disco_ext: tipos")
for f in de:
    if f["tipo"] == "PLANE": checa(ok_z(f, 26.0), "disco_ext plano fora de z=26")
    if f["tipo"] == "CYLINDRICAL_SURFACE": checa(cil(f, 52.5), "disco_ext cilindro fora de r=52,5")
for f in faces["saida"]:
    checa(f["tipo"] == "PLANE" and abs(abs(f["dir"][1]) - 1) < 1e-9 and abs(f["orig"][1] - 390.0) < 1e-6, "saida fora de y=390")
for f in faces["porca"]: checa(f["tipo"] == "CONICAL_SURFACE", "porca não é cone")
checa(len(faces["lingueta"]) == 1, "lingueta deveria ser 1 face")
for f in faces["lingueta"]:
    checa(f["tipo"] == "PLANE" and abs(abs(f["dir"][1]) - 1) < 1e-9 and abs(f["orig"][1]) < 1e-6, "lingueta fora de y=0")
for f in faces["tubo_saida"]:
    checa(f["tipo"] == "CYLINDRICAL_SURFACE" and abs(f["R"] - 50.0) < 1e-6, "tubo_saida não tem R=50")
cil_succ = [f for f in faces["tubo_succao"] if f["tipo"] == "CYLINDRICAL_SURFACE"]
checa(len(cil_succ) == 1 and abs(cil_succ[0]["R"] - 57.5) < 1e-6, "tubo_succao sem cilindro R=57,5")
checa(len(faces["pas"]) > 0 and len(faces["pas"]) % 6 == 0, "pas: número de faces não é múltiplo de 6 pás")
esperados = {"if_succao", "entrada", "porca", "tubo_succao", "if_voluta", "cubo", "disco", "pas", "aro",
             "disco_ext", "cubo_ext", "eixo", "anel", "carcaca", "lingueta", "voluta", "bocal", "tubo_saida", "saida"}
checa(set(faces) == esperados, f"nomes: faltam {esperados - set(faces)}, sobram {set(faces) - esperados}")
corpos = re.findall(r"MANIFOLD_SOLID_BREP\('([^']*)'", txt)
checa(corpos == ["Succao", "Rotor", "Voluta"], f"corpos: {corpos}")

print("corpos:", corpos)
print("FALHAS:", falhas if falhas else "nenhuma")
sys.exit(1 if falhas else 0)
