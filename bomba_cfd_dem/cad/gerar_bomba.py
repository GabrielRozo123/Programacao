"""Bomba centrífuga end-suction (Q = 68,4 m3/h, H = 8,3 m, n = 1450 rpm): domínio de fluido.

Gera um STEP único com 3 corpos (Succao, Rotor, Voluta) e faces nomeadas, um STL de
reserva (um 'solid' por corpo_nome) e figuras de conferência.

Unidades: mm. Eixo de rotação: +z. Sucção vem de +z (escoamento em -z no olho).
Rotação anti-horária vista de +z (omega = +1450 rpm em torno de +z). Pás curvadas
para trás. Voluta anti-horária, lingueta em +x, descarga tangencial em +y.

Simplificações (documentadas em PROJETO_BOMBA.md): sem câmaras laterais (side rooms),
sem folga de anel de desgaste e sem recirculação de vazamento; pás 2D (cilíndricas).
"""
import os, math, re, json
import numpy as np
import cadquery as cq
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDataStd import TDataStd_Name
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.Interface import Interface_Static
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRep import BRep_Tool
from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
from OCP.gp import gp_Pnt

D = os.path.dirname(os.path.abspath(__file__))
V = cq.Vector

# ----------------------------------------------------------------------------
# 1. Parâmetros de projeto
# ----------------------------------------------------------------------------
P = dict(
    Q_m3h=68.4, H_m=8.3, n_rpm=1450.0,
    z=6,            # número de pás
    r2=90.0,        # raio de saída do rotor (D2 = 180)
    b2=21.0,        # largura de saída
    beta1B=20.0,    # ângulo de entrada da pá (graus, a partir da direção tangencial)
    beta2B=25.0,    # ângulo de saída da pá
    e=4.0,          # espessura da pá
    r1=52.0,        # raio do bordo de ataque
    r_olho=47.5,    # raio do olho (D0 = 95)
    r_cubo=15.0,    # raio do cubo/porca no olho
    R_cubo=20.0,    # raio do arredondamento cubo -> disco traseiro
    R_disco=25.0,   # raio do arredondamento do disco frontal (shroud)
    z_olho=60.0,    # plano do olho (interface sucção/rotor)
    r_if=92.0,      # interface rotor/voluta (anel sem pás r2..r_if no rotor)
    r3=94.5,        # círculo de base da voluta (1,05 r2)
    b3=45.0,        # largura (axial) da voluta retangular
    t_ling=3.0,     # espessura da ponta da lingueta
    K3=0.43,        # coeficiente de velocidade da voluta (Stepanoff)
    L_dif=40.0,     # trecho reto do bocal após a garganta
    L_trans=150.0,  # transição retângulo -> círculo
    D_saida=100.0, L_saida=200.0,
    D_succ=115.0, L_cone=60.0, L_succ=230.0,
    h_porca=25.0,   # comprimento do cone da porca na sucção
)
g = 9.81
Q = P["Q_m3h"] / 3600
c3 = P["K3"] * math.sqrt(2 * g * P["H_m"])
A_th = Q / c3 * 1e6                               # mm2
x_t = P["r3"] + P["t_ling"]                        # face interna do bocal (lingueta)
R_th = x_t + A_th / P["b3"]                        # parede externa na garganta
z_c = P["b2"] / 2                                  # plano médio da saída do rotor
z_v0, z_v1 = z_c - P["b3"] / 2, z_c + P["b3"] / 2  # faces laterais da voluta
x_c = (x_t + R_th) / 2                             # eixo do bocal de descarga
y_trans = P["L_dif"]; y_tubo = y_trans + P["L_trans"]; y_saida = y_tubo + P["L_saida"]
z_topo_succ = P["z_olho"] + P["L_cone"] + P["L_succ"]

# ----------------------------------------------------------------------------
# 2. Rotor: canal meridional revolucionado menos as pás
# ----------------------------------------------------------------------------
rc, Rc, ro, Rd, zo, rif, b2 = (P[k] for k in ("r_cubo", "R_cubo", "r_olho", "R_disco", "z_olho", "r_if", "b2"))
cub_c = (rc + Rc, Rc)            # centro do arco cubo (r, z)
dis_c = (ro + Rd, b2 + Rd)       # centro do arco disco
s2 = math.sqrt(0.5)
canal = (cq.Workplane("XZ")
         .moveTo(rc, zo).lineTo(ro, zo).lineTo(ro, dis_c[1])
         .threePointArc((dis_c[0] - Rd * s2, dis_c[1] - Rd * s2), (dis_c[0], b2))
         .lineTo(rif, b2).lineTo(rif, 0).lineTo(cub_c[0], 0)
         .threePointArc((cub_c[0] - Rc * s2, cub_c[1] - Rc * s2), (rc, cub_c[1]))
         .close().revolve(360, (0, 0, 0), (0, 1, 0))).val()

def z_disco(r):
    """Altura do disco frontal (shroud) no raio r."""
    if r <= ro: return zo
    if r >= dis_c[0]: return b2
    return dis_c[1] - math.sqrt(Rd ** 2 - (r - dis_c[0]) ** 2)

# linha média da pá: dtheta/dr = -1/(r tan beta), beta linear em r
r1, r2, e = P["r1"], P["r2"], P["e"]
rs = np.linspace(r1, r2 + 4.0, 60)
beta = np.radians(np.interp(rs, [r1, r2], [P["beta1B"], P["beta2B"]]))
dth = -1.0 / (rs * np.tan(beta))
th = np.concatenate([[0.0], np.cumsum(0.5 * (dth[1:] + dth[:-1]) * np.diff(rs))])
wrap = -math.degrees(np.interp(r2, rs, th))
cx, cy = rs * np.cos(th), rs * np.sin(th)
tx = np.cos(th) - rs * np.sin(th) * dth; ty = np.sin(th) + rs * np.cos(th) * dth
tn = np.hypot(tx, ty); tx, ty = tx / tn, ty / tn
nx, ny = -ty, tx
lado1 = [V(x + e / 2 * a, y + e / 2 * b, 0) for x, y, a, b in zip(cx, cy, nx, ny)]
lado2 = [V(x - e / 2 * a, y - e / 2 * b, 0) for x, y, a, b in zip(cx, cy, nx, ny)]
frente = V(cx[0] - e / 2 * tx[0], cy[0] - e / 2 * ty[0], 0)
wire_pa = cq.Wire.assembleEdges([
    cq.Edge.makeSpline(lado1),
    cq.Edge.makeLine(lado1[-1], lado2[-1]),
    cq.Edge.makeSpline(lado2[::-1]),
    cq.Edge.makeThreePointArc(lado2[0], frente, lado1[0]),
])
face_pa = cq.Face.makeFromWires(wire_pa).translate(V(0, 0, -5))
pa = cq.Solid.extrudeLinear(face_pa, V(0, 0, zo + 15))
pa = pa.intersect(cq.Solid.makeCylinder(r2, zo + 30, V(0, 0, -10)))
pas = [pa.rotate(V(0, 0, 0), V(0, 0, 1), k * 360.0 / P["z"]) for k in range(P["z"])]
rotor = canal
for p_ in pas:
    rotor = rotor.cut(p_)
rotor = rotor.Solids()[0] if hasattr(rotor, "Solids") and len(rotor.Solids()) == 1 else rotor

# ----------------------------------------------------------------------------
# 3. Sucção: tubo reto + cone redutor até o olho, com a porca (cone) no eixo
# ----------------------------------------------------------------------------
rsu = P["D_succ"] / 2
succao = (cq.Workplane("XZ")
          .moveTo(rc, zo).lineTo(ro, zo).lineTo(rsu, zo + P["L_cone"])
          .lineTo(rsu, z_topo_succ).lineTo(0, z_topo_succ).lineTo(0, zo + P["h_porca"])
          .close().revolve(360, (0, 0, 0), (0, 1, 0))).val()

# ----------------------------------------------------------------------------
# 4. Voluta retangular (velocidade constante, Stepanoff) + bocal de descarga
# ----------------------------------------------------------------------------
r3 = P["r3"]
phis = np.linspace(0, 2 * math.pi, 121)
Rphi = r3 + (R_th - r3) * phis / (2 * math.pi)
esp = [V(R * math.cos(f), R * math.sin(f), 0) for R, f in zip(Rphi, phis)]
wire_vol = cq.Wire.assembleEdges([cq.Edge.makeSpline(esp), cq.Edge.makeLine(esp[-1], esp[0])])
face_vol = cq.Face.makeFromWires(wire_vol)

def fatia(z0, z1):
    s = cq.Solid.extrudeLinear(face_vol.translate(V(0, 0, z0)), V(0, 0, z1 - z0))
    return s.cut(cq.Solid.makeCylinder(rif, z1 - z0 + 2, V(0, 0, z0 - 1)))

# três fatias em z para separar a faixa da interface (0..b2) do aro (rotor)
vol = fatia(z_v0, 0).fuse(fatia(0, b2), glue=False).fuse(fatia(b2, z_v1), glue=False)
bocal = cq.Solid.makeBox(R_th - x_t, y_trans, P["b3"], V(x_t, 0, z_v0))

# transição retângulo -> círculo com 4 arcos alinhados aos cantos (loft regrado)
cantos = [(x_t, z_v0), (R_th, z_v0), (R_th, z_v1), (x_t, z_v1)]
rs_ = P["D_saida"] / 2
ang = [math.atan2(zz - z_c, xx - x_c) for xx, zz in cantos]
def arco_circ(a0, a1, y):
    if a1 < a0: a1 += 2 * math.pi
    pt = lambda a: V(x_c + rs_ * math.cos(a), y, z_c + rs_ * math.sin(a))
    return cq.Edge.makeThreePointArc(pt(a0), pt(0.5 * (a0 + a1)), pt(a1))
def wire_circ(y):
    return cq.Wire.assembleEdges([arco_circ(ang[i], ang[(i + 1) % 4], y) for i in range(4)])
w_ret = cq.Wire.assembleEdges([cq.Edge.makeLine(V(cantos[i][0], y_trans, cantos[i][1]),
                                                V(cantos[(i + 1) % 4][0], y_trans, cantos[(i + 1) % 4][1]))
                               for i in range(4)])
trans = cq.Solid.makeLoft([w_ret, wire_circ(y_tubo)], True)
tubo = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire_circ(y_tubo)), V(0, P["L_saida"], 0))
voluta = vol.fuse(bocal, glue=False).fuse(trans, glue=False).fuse(tubo, glue=False)
voluta = voluta.Solids()[0] if len(voluta.Solids()) == 1 else voluta

# ----------------------------------------------------------------------------
# 5. Nomes das faces
# ----------------------------------------------------------------------------
TOL = 0.05
def ponto(face):
    vs, tris = face.tessellate(0.2, 0.2)
    i, j, k = tris[len(tris) // 2]
    c = (vs[i] + vs[j] + vs[k]) * (1 / 3)
    pr = GeomAPI_ProjectPointOnSurf(gp_Pnt(c.x, c.y, c.z), BRep_Tool.Surface_s(face.wrapped))
    q = pr.NearestPoint()
    return V(q.X(), q.Y(), q.Z())

class _Caixa:
    pass

def caixa(face):
    """Limites da face pelos vértices da tesselação (a BoundingBox do OCC é folgada em B-splines)."""
    vs, _ = face.tessellate(0.05, 0.1)
    b = _Caixa()
    for k in "xyz":
        vals = [getattr(v, k) for v in vs]
        setattr(b, k + "min", min(vals)); setattr(b, k + "max", max(vals))
    return b

def em_arco(r, z, c, R):
    return abs(math.hypot(r - c[0], z - c[1]) - R) < TOL

def nome(face, corpo):
    p = ponto(face); r = math.hypot(p.x, p.y)
    if corpo == "Rotor":
        if abs(p.z - zo) < TOL: return "if_succao"
        if abs(r - rif) < TOL: return "if_voluta"
        if abs(p.z) < TOL or abs(r - rc) < TOL or em_arco(r, p.z, cub_c, Rc): return "cubo"
        if abs(p.z - b2) < TOL or (abs(r - ro) < TOL and p.z > b2) or em_arco(r, p.z, dis_c, Rd): return "disco"
        return "pas"
    if corpo == "Succao":
        if abs(p.z - zo) < TOL and r > rc - TOL: return "if_succao"
        if abs(p.z - z_topo_succ) < TOL: return "entrada"
        if r < rc + TOL and p.z < zo + P["h_porca"] + TOL: return "porca"
        return "tubo_succao"
    # Voluta
    if abs(r - rif) < TOL:
        return "if_voluta" if -TOL < p.z < b2 + TOL else "aro"
    bb = caixa(face)          # caixa envolvente justa: não depende do ponto de amostra
    if bb.ymax < TOL and bb.ymin > -TOL and r3 - TOL < bb.xmin and bb.xmax < x_t + TOL: return "lingueta"
    if bb.ymin > y_saida - TOL: return "saida"
    if bb.ymin > y_tubo - TOL: return "tubo_saida"
    if bb.ymin > y_trans - TOL: return "bocal"                            # transição
    if bb.ymin > -TOL and bb.xmin > x_t - TOL: return "bocal"             # trecho reto
    return "voluta"

corpos = {"Succao": succao, "Rotor": rotor, "Voluta": voluta}
grupos = {}
for cn, s in corpos.items():
    for f in s.Faces():
        grupos.setdefault((cn, nome(f, cn)), []).append(f)

# ----------------------------------------------------------------------------
# 6. Conferências (revisão automática)
# ----------------------------------------------------------------------------
rel = {"parametros": P, "derivados": {}, "corpos": {}, "faces": {}, "checagens": {}}
dv = rel["derivados"]
w = 2 * math.pi * P["n_rpm"] / 60
dv.update(nq=P["n_rpm"] * math.sqrt(Q) / P["H_m"] ** 0.75, wrap_graus=wrap, c3=c3,
          A_garganta_mm2=A_th, R_garganta=R_th, x_lingueta=x_t, x_eixo_descarga=x_c,
          z_volu=[z_v0, z_v1], b1_bordo_ataque=z_disco(r1))
# canais entre pás (largura mínima ~ passo*sen(beta) - e)
dv["garganta_entrada_pa_mm"] = 2 * math.pi * r1 / P["z"] * math.sin(math.radians(P["beta1B"])) - e
dv["garganta_saida_pa_mm"] = 2 * math.pi * r2 / P["z"] * math.sin(math.radians(P["beta2B"])) - e
ok = True
for cn, s in corpos.items():
    val = BRepCheck_Analyzer(s.wrapped).IsValid()
    ns = len(s.Solids()); nsh = len(s.Shells())
    rel["corpos"][cn] = dict(valido=bool(val), solidos=ns, cascas=nsh,
                             volume_L=s.Volume() / 1e6, faces=len(s.Faces()))
    ok &= bool(val) and ns == 1 and nsh == 1
for (cn, n), fs in sorted(grupos.items()):
    rel["faces"][f"{cn}:{n}"] = dict(n=len(fs), area_mm2=round(sum(f.Area() for f in fs), 2))
A = lambda k: rel["faces"].get(k, {}).get("area_mm2", -1)
ck = rel["checagens"]
ck["if_succao_areas"] = (A("Rotor:if_succao"), A("Succao:if_succao"), math.pi * (ro ** 2 - rc ** 2))
ck["if_voluta_areas"] = (A("Rotor:if_voluta"), A("Voluta:if_voluta"), 2 * math.pi * rif * b2)
ck["sem_OUTRO"] = not any(n == "OUTRO" for (_, n) in grupos)
ck["interfaces_batem"] = (abs(ck["if_succao_areas"][0] - ck["if_succao_areas"][1]) < 1e-3 * ck["if_succao_areas"][2]
                          and abs(ck["if_voluta_areas"][0] - ck["if_voluta_areas"][1]) < 1e-3 * ck["if_voluta_areas"][2]
                          and abs(ck["if_voluta_areas"][0] - ck["if_voluta_areas"][2]) < 1e-3 * ck["if_voluta_areas"][2])
ck["n_pas_faces"] = rel["faces"].get("Rotor:pas", {}).get("n")
# corpos não se sobrepõem (interseções devem ter volume ~0)
for a_, b_ in (("Succao", "Rotor"), ("Rotor", "Voluta"), ("Succao", "Voluta")):
    vi = corpos[a_].intersect(corpos[b_]).Volume()
    ck[f"sobreposicao_{a_}_{b_}_mm3"] = round(vi, 3)
    ok &= vi < 1.0
ok &= ck["sem_OUTRO"] and ck["interfaces_batem"]
ck["TUDO_OK"] = bool(ok)

# ----------------------------------------------------------------------------
# 7. STEP com nomes (corpos + faces) e pós-processo dos ADVANCED_FACE
# ----------------------------------------------------------------------------
arq = os.path.join(D, "Bomba_nomeada.step")
doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
for cn, s in corpos.items():
    lab = st.AddShape(s.wrapped, False)
    TDataStd_Name.Set_s(lab, TCollection_ExtendedString(cn))
Interface_Static.SetCVal_s("write.step.unit", "MM")
wr = STEPCAFControl_Writer(); wr.SetNameMode(True)
wr.Transfer(doc, STEPControl_AsIs); wr.Write(arq)

txt = open(arq).read()
ent = dict(re.findall(r"#(\d+)\s*=\s*([A-Z_]+)\(", txt))
shells = [re.findall(r"#(\d+)", m.group(1))
          for m in re.finditer(r"CLOSED_SHELL\('[^']*',\(([^)]*)\)\)", txt)]
assert [len(s) for s in shells] == [len(s.Faces()) for s in corpos.values()], "ordem/contagem de cascas"
esperado = {"PLANE": "PLANE", "CYLINDER": "CYLINDRICAL_SURFACE", "CONE": "CONICAL_SURFACE",
            "TORUS": "TOROIDAL_SURFACE"}
erros = 0; mapa = {}
for ids, (cn, s) in zip(shells, corpos.items()):
    for fid, f in zip(ids, s.Faces()):
        m = re.search(r"#%s\s*=\s*ADVANCED_FACE\('[^']*',\([^)]*\),#(\d+)" % fid, txt)
        ts = ent[m.group(1)]
        if f.geomType() in esperado and ts != esperado[f.geomType()]: erros += 1
        mapa[fid] = nome(f, cn)
ck["step_inconsistencias_tipo"] = erros
for fid, n in mapa.items():
    txt = re.sub(r"(#%s\s*=\s*ADVANCED_FACE\()'[^']*'" % fid, r"\1'%s'" % n, txt)
# nome dos sólidos: cada MANIFOLD_SOLID_BREP aponta para a sua CLOSED_SHELL
ordem_cascas = [m.group(1) for m in re.finditer(r"#(\d+)\s*=\s*CLOSED_SHELL\(", txt)]
for m in list(re.finditer(r"#(\d+)\s*=\s*MANIFOLD_SOLID_BREP\('[^']*',#(\d+)\)", txt)):
    cn = list(corpos)[ordem_cascas.index(m.group(2))]
    txt = txt.replace(m.group(0), "#%s=MANIFOLD_SOLID_BREP('%s',#%s)" % (m.group(1), cn, m.group(2)))
open(arq, "w").write(txt)

# releitura do STEP gravado: corpos, nomes por casca e contagem por nome
txt2 = open(arq).read()
nomes_corpo = re.findall(r"MANIFOLD_SOLID_BREP\('([^']*)'", txt2)
rel_step = {}
for ids, cn in zip(re.findall(r"CLOSED_SHELL\('[^']*',\(([^)]*)\)\)", txt2), corpos):
    for fid in re.findall(r"#(\d+)", ids):
        nm = re.search(r"#%s\s*=\s*ADVANCED_FACE\('([^']*)'" % fid, txt2).group(1)
        rel_step[f"{cn}:{nm}"] = rel_step.get(f"{cn}:{nm}", 0) + 1
ck["step_corpos"] = nomes_corpo
ck["step_nomes_batem"] = rel_step == {k: v["n"] for k, v in rel["faces"].items()}
ck["TUDO_OK"] = bool(ck["TUDO_OK"] and ck["step_nomes_batem"] and erros == 0)
from OCP.STEPControl import STEPControl_Reader
rd = STEPControl_Reader(); rd.ReadFile(arq); rd.TransferRoots()
sh = cq.Shape.cast(rd.OneShape())
ck["step_releitura_solidos"] = len(sh.Solids())
ck["step_releitura_volume_L"] = round(sh.Volume() / 1e6, 4)

# STL ASCII de reserva: um 'solid' por corpo_nome
with open(os.path.join(D, "Bomba_nomeada.stl"), "w") as fo:
    for (cn, n), fs in sorted(grupos.items()):
        fo.write(f"solid {cn}_{n}\n")
        for f in fs:
            vs, tris = f.tessellate(0.05, 0.1)
            for a, b, c in tris:
                A_, B_, C_ = vs[a], vs[b], vs[c]
                nv = (B_ - A_).cross(C_ - A_); L = nv.Length or 1.0
                fo.write(f" facet normal {nv.x/L:e} {nv.y/L:e} {nv.z/L:e}\n  outer loop\n")
                for Vv in (A_, B_, C_): fo.write(f"   vertex {Vv.x:.5f} {Vv.y:.5f} {Vv.z:.5f}\n")
                fo.write("  endloop\n endfacet\n")
        fo.write(f"endsolid {cn}_{n}\n")

json.dump(rel, open(os.path.join(D, "relatorio_cad.json"), "w"), indent=1, default=float)
print(json.dumps(rel["derivados"], indent=1, default=float))
print(json.dumps(rel["corpos"], indent=1))
for k, v in rel["faces"].items(): print(f"{k:24s} {v}")
print(json.dumps(ck, indent=1, default=float))

