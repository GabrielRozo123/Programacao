"""Bomba centrífuga end-suction (Q = 68,4 m3/h, H = 8,3 m, n = 1450 rpm): domínio de fluido 3D.

Gera um STEP único com 3 corpos (Succao, Rotor, Voluta) e faces nomeadas, um STL de
reserva (um 'solid' por corpo_nome) e um relatório JSON com as conferências.

Unidades: mm. Eixo de rotação: +z. Sucção vem de +z (escoamento em -z no olho).
Rotação anti-horária vista de +z (omega = +1450 rpm em torno de +z). Pás curvadas
para trás. Voluta anti-horária, lingueta em +x, descarga em +y.

Geometria (v2, "bomba real"):
- rotor fechado com 6 pás 3D de dupla curvatura (tipo Francis): bordo de ataque
  inclinado dentro do olho, beta1 variando do cubo ao disco, pá torcida;
- voluta espiral com seção trapezoidal (flancos de 15 graus) e topo elíptico tangente,
  área pela lei de Stepanoff (velocidade constante), lingueta com 4 mm na ponta,
  bocal difusor da garganta até Ø100 e tubo reto;
- câmaras laterais (side rooms) na frente do disco e atrás do cubo, com as paredes
  girantes nomeadas à parte (disco_ext, cubo_ext, aro, eixo).
Simplificação: anel de desgaste fechado (sem vazamento pela folga de ~0,3 mm, que não
comporta partícula de 1 mm no DEM não resolvido).
"""
import os, math, re, json, time
import numpy as np
import cadquery as cq
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDataStd import TDataStd_Name
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader
from OCP.Interface import Interface_Static
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRep import BRep_Tool
from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf, GeomAPI_ProjectPointOnCurve
from OCP.gp import gp_Pnt, gp_Ax1, gp_Dir
from OCP.BRepPrimAPI import BRepPrimAPI_MakeRevol
from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid, BRepBuilderAPI_MakeEdge
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.ShapeFix import ShapeFix_Solid
from OCP.TopoDS import TopoDS
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp

T0 = time.time()
D = os.path.dirname(os.path.abspath(__file__))
V = cq.Vector

def volume(s):
    """Volume com integração precisa (o Volume() padrão erra em B-splines)."""
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(s.wrapped, g, 1e-7)
    return g.Mass()

# ----------------------------------------------------------------------------
# 1. Parâmetros de projeto
# ----------------------------------------------------------------------------
P = dict(
    Q_m3h=68.4, H_m=8.3, n_rpm=1450.0,
    z=6,            # número de pás
    r2=90.0,        # raio do bordo de fuga (D2 = 180)
    b2=21.0,        # largura de saída
    beta2B=25.0,    # ângulo de saída da pá (graus, a partir da tangencial)
    inc=3.0,        # incidência no bordo de ataque (graus)
    c1m=2.3,        # velocidade meridional no bordo de ataque (m/s, com bloqueio)
    e=4.0,          # espessura da pá
    L_nariz=6.0,    # comprimento meridional do arredondamento do bordo de ataque
    phi_cubo=240.0, phi_disco=200.0,   # posição do bordo de ataque nos arcos (graus)
    r_olho=47.5,    # raio do olho (D0 = 95)
    r_cubo=15.0,    # raio do cubo/porca no olho
    R_cubo=20.0,    # raio do arredondamento cubo -> disco traseiro
    R_disco=25.0,   # raio do arredondamento do disco frontal (shroud)
    z_olho=60.0,    # plano do olho (interface sucção/rotor)
    r_if=90.5,      # interface rotor/voluta = aro dos discos
    t_disco=5.0,    # espessura dos discos (frontal e traseiro)
    folga=5.0,      # folga axial das câmaras laterais
    r_eixo=20.0,    # raio da luva do eixo na câmara traseira
    z_anel=56.0,    # face do anel de desgaste (fechado)
    r3=94.5,        # círculo de base da voluta (1,05 r2)
    b3=41.0,        # largura da voluta no círculo de base
    flanco=15.0,    # ângulo dos flancos da seção (graus)
    t_ling=4.0,     # espessura da ponta da lingueta
    phi_cunha=5.0,  # setor de seção constante logo após a lingueta (graus)
    K3=0.43,        # coeficiente de velocidade da voluta (Stepanoff)
    L_bocal=190.0,  # comprimento do bocal difusor (garganta -> Ø100)
    x_bocal=145.0,  # eixo do tubo de descarga (x)
    D_saida=100.0, L_saida=200.0,
    D_succ=115.0, L_cone=60.0, L_succ=230.0,
    h_porca=25.0,   # comprimento do cone da porca na sucção
)
g = 9.81
Q = P["Q_m3h"] / 3600
w_rad = 2 * math.pi * P["n_rpm"] / 60
c3 = P["K3"] * math.sqrt(2 * g * P["H_m"])
A_th = Q / c3 * 1e6                               # área da garganta (mm2), além da lingueta
rc, Rc, ro, Rd, zo, rif, b2 = (P[k] for k in ("r_cubo", "R_cubo", "r_olho", "R_disco", "z_olho", "r_if", "b2"))
r2, e, Zp = P["r2"], P["e"], P["z"]
td, fg = P["t_disco"], P["folga"]
cub_c = (rc + Rc, Rc)            # centro do arco cubo (r, z)
dis_c = (ro + Rd, b2 + Rd)       # centro do arco disco
r3, z_c = P["r3"], b2 / 2
B = P["b3"] / 2
z_v0, z_v1 = z_c - B, z_c + B    # faces laterais da voluta (= fundo/topo das câmaras)
assert abs(z_v0 - (-td - fg)) < 1e-9 and abs(z_v1 - (b2 + td + fg)) < 1e-9, "câmaras x voluta"
y_tubo = P["L_bocal"]; y_saida = y_tubo + P["L_saida"]
z_topo_succ = zo + P["L_cone"] + P["L_succ"]
s2 = math.sqrt(0.5)

# ----------------------------------------------------------------------------
# 2. Rotor: canal meridional revolucionado menos 6 pás 3D
# ----------------------------------------------------------------------------
canal = (cq.Workplane("XZ")
         .moveTo(rc, zo).lineTo(ro, zo).lineTo(ro, dis_c[1])
         .threePointArc((dis_c[0] - Rd * s2, dis_c[1] - Rd * s2), (dis_c[0], b2))
         .lineTo(rif, b2).lineTo(rif, 0).lineTo(cub_c[0], 0)
         .threePointArc((cub_c[0] - Rc * s2, cub_c[1] - Rc * s2), (rc, cub_c[1]))
         .close().revolve(360, (0, 0, 0), (0, 1, 0))).val()

def linha_corrente(c, R, a0, fim, n=400):
    """Arco (centro c, raio R) de a0 até 270 graus e depois reta até 'fim'; abscissa normalizada."""
    a = np.radians(np.linspace(a0, 270.0, n))
    arc = np.c_[c[0] + R * np.cos(a), c[1] + R * np.sin(a)]
    p = np.vstack([arc, np.linspace(arc[-1], fim, n)[1:]])
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    return p, L / L[-1]

Hp, uH = linha_corrente(cub_c, Rc, P["phi_cubo"], (r2, 0.0))
Sp, uS = linha_corrente(dis_c, Rd, P["phi_disco"], (r2, b2))
NU = 61
uu = 0.5 * (1 - np.cos(np.linspace(0, math.pi, NU)))     # refina bordo de ataque e de fuga
Hu = np.c_[np.interp(uu, uH, Hp[:, 0]), np.interp(uu, uH, Hp[:, 1])]
Su = np.c_[np.interp(uu, uS, Sp[:, 0]), np.interp(uu, uS, Sp[:, 1])]

def secao_pa(s):
    """Seção da pá na linha de corrente s (0 = cubo, 1 = disco; fora de [0,1] fica dentro do metal)."""
    rz = (1 - s) * Hu + s * Su
    m = np.r_[0, np.cumsum(np.hypot(*np.diff(rz, axis=0).T))]
    r, z = rz[:, 0], rz[:, 1]
    b1 = math.atan(P["c1m"] / (w_rad * r[0] / 1000)) + math.radians(P["inc"])
    beta = b1 + (math.radians(P["beta2B"]) - b1) * m / m[-1]
    f = 1 / (r * np.tan(beta))                              # dtheta/dm
    th = np.r_[0, np.cumsum(0.5 * (f[1:] + f[:-1]) * np.diff(m))]
    th = th[-1] - th                                        # theta = 0 no bordo de fuga
    esp = e * np.sqrt(np.minimum(1, m / P["L_nariz"]))      # nariz arredondado
    dth = esp / (2 * r * np.sin(beta))
    pts = lambda t: [V(ri * math.cos(ti), ri * math.sin(ti), zi) for ri, ti, zi in zip(r, t, z)]
    lado = pts(th - dth)[::-1] + pts(th + dth)[1:]          # fuga -> ataque -> fuga
    wr = cq.Wire.assembleEdges([cq.Edge.makeSpline(lado), cq.Edge.makeLine(lado[-1], lado[0])])
    return wr, dict(s=s, beta1=math.degrees(b1), envolvimento=math.degrees(th[0]),
                    r_ataque=r[0], z_ataque=z[0], comprimento_m=m[-1])

spans = (-0.08, 0.25, 0.5, 0.75, 1.08)
secs = [secao_pa(s) for s in spans]
ws_pa = [x[0] for x in secs]
lat = cq.Solid.makeLoft(ws_pa, False)                       # só faces laterais (seções não planas)
tampas = [cq.Face.makeNSidedSurface(w_.Edges(), []) for w_ in (ws_pa[0], ws_pa[-1])]
sew = BRepBuilderAPI_Sewing(1e-3)
for f in lat.Faces() + tampas: sew.Add(f.wrapped)
sew.Perform()
fx = ShapeFix_Solid(BRepBuilderAPI_MakeSolid(TopoDS.Shell_s(sew.SewedShape())).Solid()); fx.Perform()
pa = cq.Solid(fx.Solid())
pas = [pa.rotate(V(0, 0, 0), V(0, 0, 1), k * 360.0 / Zp) for k in range(Zp)]
rotor = canal.cut(*pas)
rotor = rotor.Solids()[0] if len(rotor.Solids()) == 1 else rotor
print(f"rotor ok ({time.time() - T0:.1f} s)")

# ----------------------------------------------------------------------------
# 3. Sucção: tubo reto + cone redutor até o olho, com a porca (cone) no eixo
# ----------------------------------------------------------------------------
rsu = P["D_succ"] / 2
succao = (cq.Workplane("XZ")
          .moveTo(rc, zo).lineTo(ro, zo).lineTo(rsu, zo + P["L_cone"])
          .lineTo(rsu, z_topo_succ).lineTo(0, z_topo_succ).lineTo(0, zo + P["h_porca"])
          .close().revolve(360, (0, 0, 0), (0, 1, 0))).val()

# ----------------------------------------------------------------------------
# 4. Voluta espiral (Stepanoff) + bocal difusor + tubo + câmaras laterais
# ----------------------------------------------------------------------------
tg = math.tan(math.radians(P["flanco"]))
t_l = P["t_ling"]
rho_b = rif - r3 - 1.0          # fundo da seção 1 mm abaixo da interface (cortado depois)

def forma(rt):
    """Seção com topo em rho = rt (rho = r - r3, zeta = z - z_c).

    Lados retos zeta = +-B até rho = 0, flancos zeta = +-(B + tg*rho) até rho = h e topo
    elíptico tangente aos flancos (círculo nas seções grandes, achatado nas pequenas).
    Devolve h, rk (divisão do flanco) e os pontos do topo."""
    def geo(lam):
        b = (B + tg * rt) / (math.sqrt(1 + tg ** 2 * lam ** 2) + tg * lam)
        a = lam * b; K = b * math.sqrt(1 + tg ** 2 * lam ** 2); rcen = rt - a
        return a, b, rcen, rcen - tg * a * a / K
    hmin = max(0.4 * rt, min(0.8 * rt, 1.1))   # flanco >= ~1,1 mm nas seções pequenas (sem aresta minúscula)
    if geo(1.0)[3] >= hmin: lam = 1.0
    else:
        lo, hi = 1e-6, 1.0
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if geo(mid)[3] > hmin else (lo, mid)
        lam = lo
    a, b, rcen, h = geo(lam)
    wh = B + tg * h
    al = math.atan2(wh / b, (h - rcen) / a)
    als = al * np.cos(np.linspace(0, math.pi, 41))    # mais pontos nas pontas (curvatura alta)
    cap = np.c_[rcen + a * np.cos(als), b * np.sin(als)]
    cap[0] = (h, wh); cap[-1] = (h, -wh)
    return h, min(t_l, 0.5 * h), cap

def area_acima(rt, a0):
    """Área da seção com rho >= a0 (polígono convexo cortado por semiplano)."""
    h, _, cap = forma(rt)
    Pq = np.array([(rho_b, -B), (rho_b, B), (0, B)] + list(cap) + [(0, -B)])
    out = []
    for i in range(len(Pq)):
        p, q = Pq[i], Pq[(i + 1) % len(Pq)]
        if p[0] >= a0: out.append(p)
        if (p[0] >= a0) != (q[0] >= a0):
            out.append(p + (a0 - p[0]) / (q[0] - p[0]) * (q - p))
    if len(out) < 3: return 0.0
    X = np.array(out)
    return 0.5 * abs(np.dot(X[:, 0], np.roll(X[:, 1], -1)) - np.dot(X[:, 1], np.roll(X[:, 0], -1)))

def resolve(f, alvo):
    lo, hi = 1e-3, 300.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if f(mid) < alvo else (lo, mid)
    return 0.5 * (lo + hi)

# garganta (phi = 360): área além da lingueta (rho >= t) = A_th; nas demais seções,
# área além do círculo de base (rho >= 0) cresce linear com phi (velocidade constante)
rt360 = resolve(lambda x: area_acima(x, t_l), A_th)
A360 = area_acima(rt360, 0.0)
phis = [P["phi_cunha"], 10, 20, 30, 45, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330, 360]
rts = [resolve(lambda x: area_acima(x, 0.0), A360 * f / 360) for f in phis[:-1]] + [rt360]

def secao_vol(rt, phi_deg, fim=False):
    """Seção com 6 arestas: fundo, lado, flanco, topo (spline tangente aos flancos), flanco, lado.
    Lados e flancos são retas exatas: as faces que se tocam na lingueta coincidem sem erro."""
    h, _, cap = forma(rt)
    c, s = (1.0, 0.0) if fim else (math.cos(math.radians(phi_deg)), math.sin(math.radians(phi_deg)))
    Pt = lambda rho, ze: V((r3 + rho) * c, (r3 + rho) * s, z_c + ze)
    wh = B + tg * h
    ed = [cq.Edge.makeLine(Pt(rho_b, -B), Pt(rho_b, B)),
          cq.Edge.makeLine(Pt(rho_b, B), Pt(0, B)),
          cq.Edge.makeLine(Pt(0, B), Pt(h, wh)),
          cq.Edge.makeSpline([Pt(*q) for q in cap]),   # pontos da elipse tangente: sem forçar tangente
          cq.Edge.makeLine(Pt(h, -wh), Pt(0, -B)),
          cq.Edge.makeLine(Pt(0, -B), Pt(rho_b, -B))]
    return cq.Wire.assembleEdges(ed), ed, (h, wh)

eixo_z = gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))
ws_v = [secao_vol(r_, f)[0] for r_, f in zip(rts[:-1], phis[:-1])]
w_fim, ed_fim, (h_g, wh_g) = secao_vol(rt360, 360, fim=True)
ws_v.append(w_fim)
espiral = cq.Solid.makeLoft(ws_v, False)
# cunha de seção constante entre a lingueta (phi = 0) e o início do loft (phi_cunha)
cunha = cq.Solid(BRepPrimAPI_MakeRevol(cq.Face.makeFromWires(ws_v[0].rotate(V(0, 0, 0), V(0, 0, 1), -phis[0])).wrapped,
                                       eixo_z, math.radians(phis[0])).Shape())
vol = cunha.fuse(espiral, glue=True)

# bocal difusor: garganta (rho >= t, plano y = 0) -> círculo Ø100 em y = L_bocal (loft regrado).
# Usa o topo da face final do próprio loft e os flancos aparados na lingueta (retas colineares).
face_fim = min([f for f in espiral.Faces() if f.geomType() == "PLANE"], key=lambda f: abs(f.Center().y))
topo_g = max(face_fim.Edges(), key=lambda e_: e_.Length())   # o loft grava tudo como B-spline
wk_g = B + tg * t_l
Pg = lambda rho, ze: V(r3 + rho, 0, z_c + ze)
pts_t = [Pg(t_l, wk_g), Pg(t_l, -wk_g)]                      # [0] = lado +zeta, [1] = lado -zeta
w_g = cq.Wire.assembleEdges([cq.Edge.makeLine(pts_t[1], pts_t[0]), cq.Edge.makeLine(pts_t[0], Pg(h_g, wh_g)),
                             topo_g, cq.Edge.makeLine(Pg(h_g, -wh_g), pts_t[1])])
cantos = [pts_t[1], pts_t[0], Pg(h_g, wh_g), Pg(h_g, -wh_g)]
x_c, R_s = P["x_bocal"], P["D_saida"] / 2
ang = [math.atan2(p_.z - z_c, p_.x - x_c) for p_ in cantos]
def wire_circ(y):
    eds = []
    pt = lambda a: V(x_c + R_s * math.cos(a), y, z_c + R_s * math.sin(a))
    for i in range(4):
        d = (ang[(i + 1) % 4] - ang[i]) % (2 * math.pi) - 2 * math.pi   # sempre no mesmo sentido
        eds.append(cq.Edge.makeThreePointArc(pt(ang[i]), pt(ang[i] + d / 2), pt(ang[i] + d)))
    return cq.Wire.assembleEdges(eds)
bocal = cq.Solid.makeLoft([w_g, wire_circ(y_tubo)], True)
tubo = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire_circ(y_tubo)), V(0, P["L_saida"], 0))
vol = vol.fuse(bocal, glue=True).fuse(tubo, glue=True)

# corte pela interface r = r_if, com o cilindro em fatias para dividir a face nos z do aro
cortes_z = [z_v0 - 2, -td, 0.0, b2, b2 + td, z_v1 + 2]
ferr = cq.Solid.makeCylinder(rif, cortes_z[1] - cortes_z[0], V(0, 0, cortes_z[0]))
for z0_, z1_ in zip(cortes_z[1:-1], cortes_z[2:]):
    ferr = ferr.fuse(cq.Solid.makeCylinder(rif, z1_ - z0_, V(0, 0, z0_)), glue=False)
vol = vol.cut(ferr)

# câmaras laterais: frente (entre o disco e a carcaça, até o anel) e trás (atrás do cubo)
Ro, Ri = Rd - td, Rd - td - fg          # raios dos arcos externos do disco e da carcaça
r_ext, r_car = ro + td, ro + td + fg    # pescoço do disco e da carcaça
za = P["z_anel"]
frente = (cq.Workplane("XZ")
          .moveTo(r_ext, za).lineTo(r_car, za).lineTo(r_car, dis_c[1])
          .threePointArc((dis_c[0] - Ri * s2, dis_c[1] - Ri * s2), (dis_c[0], z_v1))
          .lineTo(rif, z_v1).lineTo(rif, b2 + td).lineTo(dis_c[0], b2 + td)
          .threePointArc((dis_c[0] - Ro * s2, dis_c[1] - Ro * s2), (r_ext, dis_c[1]))
          .close().revolve(360, (0, 0, 0), (0, 1, 0))).val()
tras = (cq.Workplane("XZ").moveTo(P["r_eixo"], z_v0).lineTo(rif, z_v0).lineTo(rif, -td)
        .lineTo(P["r_eixo"], -td).close().revolve(360, (0, 0, 0), (0, 1, 0))).val()
voluta = vol.fuse(frente, glue=True).fuse(tras, glue=True)
voluta = voluta.Solids()[0] if len(voluta.Solids()) == 1 else voluta
print(f"voluta ok ({time.time() - T0:.1f} s)")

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
    vs, _ = face.tessellate(0.3, 0.5)    # vértices de contorno são exatos; basta grosseira
    b = _Caixa()
    for k in "xyz":
        vals = [getattr(v, k) for v in vs]
        setattr(b, k + "min", min(vals)); setattr(b, k + "max", max(vals))
    b.rmax = max(math.hypot(v.x, v.y) for v in vs)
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
    # Voluta (inclui as câmaras laterais)
    if abs(r - rif) < TOL:
        return "if_voluta" if -TOL < p.z < b2 + TOL else "aro"
    bb = caixa(face)
    if bb.rmax < rif + TOL:                                   # câmaras laterais
        if abs(p.z - za) < TOL: return "anel"
        if abs(r - P["r_eixo"]) < TOL: return "eixo"
        if abs(p.z + td) < TOL: return "cubo_ext"
        if abs(r - r_ext) < TOL or abs(p.z - b2 - td) < TOL or em_arco(r, p.z, dis_c, Ro): return "disco_ext"
        return "carcaca"
    if abs(bb.ymax) < TOL and abs(bb.ymin) < TOL and bb.xmin > r3 - TOL and bb.xmax < r3 + t_l + TOL:
        return "lingueta"
    if bb.ymin > y_saida - TOL: return "saida"
    if bb.ymin > y_tubo - TOL: return "tubo_saida"
    if bb.ymin > -TOL and bb.ymax > y_tubo - TOL: return "bocal"
    return "voluta"

corpos = {"Succao": succao, "Rotor": rotor, "Voluta": voluta}
grupos = {}
for cn, s in corpos.items():
    for f in s.Faces():
        grupos.setdefault((cn, nome(f, cn)), []).append(f)

# ----------------------------------------------------------------------------
# 6. Conferências (revisão automática)
# ----------------------------------------------------------------------------
rel = {"parametros": P, "derivados": {}, "pas_por_linha_de_corrente": [x[1] for x in secs],
       "voluta_secoes": [], "corpos": {}, "faces": {}, "checagens": {}}
dv = rel["derivados"]
dv.update(nq=P["n_rpm"] * math.sqrt(Q) / P["H_m"] ** 0.75, c3=c3, A_garganta_mm2=A_th,
          garganta_rho_topo=rt360, garganta_r_externo=r3 + rt360,
          garganta_area_alem_lingueta=area_acima(rt360, t_l), x_eixo_descarga=x_c)
for f, r_ in zip(phis, rts):
    rel["voluta_secoes"].append(dict(phi=f, rho_topo=round(r_, 2), r_externo=round(r3 + r_, 2),
                                     area_alem_r3=round(area_acima(r_, 0.0), 1)))
# folga mínima entre pás vizinhas e passagem na entrada (bloqueio p/ partículas)
dd = BRepExtrema_DistShapeShape(pas[0].wrapped, pas[1].wrapped); dd.Perform()
dv["folga_min_entre_pas_mm"] = dd.Value()
# folga mínima lingueta x rotor (raio) e espessura mínima de metal entre bocal e espiral
dv["folga_lingueta_mm"] = r3 - r2
ok = True
for cn, s in corpos.items():
    val = BRepCheck_Analyzer(s.wrapped).IsValid()
    ns = len(s.Solids()); nsh = len(s.Shells())
    rel["corpos"][cn] = dict(valido=bool(val), solidos=ns, cascas=nsh,
                             volume_L=volume(s) / 1e6, faces=len(s.Faces()),
                             menor_face_mm2=round(min(f.Area() for f in s.Faces()), 2),
                             menor_aresta_mm=round(min(e_.Length() for e_ in s.Edges()), 3))
    ok &= rel["corpos"][cn]["menor_face_mm2"] > 5 and rel["corpos"][cn]["menor_aresta_mm"] > 1
    ok &= bool(val) and ns == 1 and nsh == 1
for (cn, n), fs in sorted(grupos.items()):
    rel["faces"][f"{cn}:{n}"] = dict(n=len(fs), area_mm2=round(sum(f.Area() for f in fs), 2))
A = lambda k: rel["faces"].get(k, {}).get("area_mm2", -1)
ck = rel["checagens"]
ck["if_succao_areas"] = (A("Rotor:if_succao"), A("Succao:if_succao"), math.pi * (ro ** 2 - rc ** 2))
ck["if_voluta_areas"] = (A("Rotor:if_voluta"), A("Voluta:if_voluta"), 2 * math.pi * rif * b2)
ck["aro_area"] = (A("Voluta:aro"), 2 * math.pi * rif * 2 * td)
ck["sem_OUTRO"] = not any(n == "OUTRO" for (_, n) in grupos)
rel_ = lambda a, b: abs(a - b) < 1e-3 * b
ck["interfaces_batem"] = (rel_(ck["if_succao_areas"][0], ck["if_succao_areas"][2])
                          and rel_(ck["if_succao_areas"][1], ck["if_succao_areas"][2])
                          and rel_(ck["if_voluta_areas"][0], ck["if_voluta_areas"][2])
                          and rel_(ck["if_voluta_areas"][1], ck["if_voluta_areas"][2])
                          and rel_(ck["aro_area"][0], ck["aro_area"][1]))
nomes_esperados = {"Succao": {"if_succao", "entrada", "porca", "tubo_succao"},
                   "Rotor": {"if_succao", "if_voluta", "cubo", "disco", "pas"},
                   "Voluta": {"if_voluta", "aro", "disco_ext", "cubo_ext", "eixo", "anel", "carcaca",
                              "lingueta", "voluta", "bocal", "tubo_saida", "saida"}}
ck["nomes_completos"] = all({n for (c_, n) in grupos if c_ == cn} == v for cn, v in nomes_esperados.items())
ck["lingueta_faces"] = rel["faces"].get("Voluta:lingueta", {}).get("n")
ck["n_pas_faces"] = rel["faces"].get("Rotor:pas", {}).get("n")
for a_, b_ in (("Succao", "Rotor"), ("Rotor", "Voluta"), ("Succao", "Voluta")):
    vi = volume(corpos[a_].intersect(corpos[b_]))
    ck[f"sobreposicao_{a_}_{b_}_mm3"] = round(vi, 3)
    ok &= vi < 1.0
ok &= ck["sem_OUTRO"] and ck["interfaces_batem"] and ck["nomes_completos"] and ck["lingueta_faces"] == 1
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
ent = dict(re.findall(r"#(\d+)\s*=\s*\(?\s*([A-Z_]+)\(", txt))   # '(' = entidade complexa (B-spline)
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
rd = STEPControl_Reader(); rd.ReadFile(arq); rd.TransferRoots()
sh = cq.Shape.cast(rd.OneShape())
ck["step_releitura_solidos"] = len(sh.Solids())
ck["step_releitura_validos"] = all(BRepCheck_Analyzer(x.wrapped).IsValid() for x in sh.Solids())
ck["step_releitura_volume_L"] = round(volume(sh) / 1e6, 4)
ck["TUDO_OK"] = bool(ck["TUDO_OK"] and ck["step_releitura_validos"] and ck["step_releitura_solidos"] == 3)

# STL ASCII de reserva: um 'solid' por corpo_nome
with open(os.path.join(D, "Bomba_nomeada.stl"), "w") as fo:
    for (cn, n), fs in sorted(grupos.items()):
        fo.write(f"solid {cn}_{n}\n")
        for f in fs:
            vs, tris = f.tessellate(0.1, 0.3)
            for a, b, c in tris:
                A_, B_, C_ = vs[a], vs[b], vs[c]
                nv = (B_ - A_).cross(C_ - A_); L = nv.Length or 1.0
                fo.write(f" facet normal {nv.x/L:e} {nv.y/L:e} {nv.z/L:e}\n  outer loop\n")
                for Vv in (A_, B_, C_): fo.write(f"   vertex {Vv.x:.5f} {Vv.y:.5f} {Vv.z:.5f}\n")
                fo.write("  endloop\n endfacet\n")
        fo.write(f"endsolid {cn}_{n}\n")

json.dump(rel, open(os.path.join(D, "relatorio_cad.json"), "w"), indent=1, default=float)
print(json.dumps(rel["derivados"], indent=1, default=float))
for x in rel["pas_por_linha_de_corrente"]: print({k: round(v, 2) for k, v in x.items()})
for x in rel["voluta_secoes"]: print(x)
print(json.dumps(rel["corpos"], indent=1))
for k, v in rel["faces"].items(): print(f"{k:24s} {v}")
print(json.dumps(ck, indent=1, default=float))
print(f"tempo total {time.time() - T0:.1f} s")
