"""
gera_geometria_mascotte_3D.py
=============================
Domínio fluido 3D do caso ONERA Mascotte A-60 (LOX/GH2, 60 bar) para LES no STAR-CCM+.

Do experimento (ver ../NOTAS_DOCUMENTACAO_STAR.md e ../gera_geometria_mascotte.py):
  câmara QUADRADA de 50 × 50 mm; 478 mm do plano de injeção à garganta; garganta de 9 mm (A-60);
  injetor coaxial único no centro: duto de O2 de 3,6 mm que diverge (10°) até 5 mm na ponta do poste;
  lábio de 0,3 mm; anel de H2 de 5,6/10 mm.
NÃO publicado (hipóteses desta geometria, iguais às do 2D sempre que possível):
  transição da seção quadrada para o convergente redondo (aqui: loft de 25 mm, do quadrado em X_QUAD até o
  círculo de 20 mm de raio, já sobre o cone de 30°); arco de garganta com raio igual ao da garganta; divergente
  de 15° até razão de áreas 4 (saída supersônica); comprimento do injetor de 50 mm.

Unidades: mm. Origem no centro do plano de injeção (ponta do poste); eixo x = eixo do injetor.
Faces nomeadas como no 2D, mais Parede_Transicao.
"""
import math
import sys
from pathlib import Path

import cadquery as cq

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import gera_geometria_mascotte as g2d                                  # noqa: E402

LADO = 50.0
R_TRANS = 20.0                       # raio do círculo onde o loft encontra o cone de 30°
L_LOFT = 25.0
X_TRANS = g2d.P_CONV[0] - (R_TRANS - g2d.P_CONV[1]) / math.tan(math.radians(g2d.ANG_CONV))
X_QUAD = X_TRANS - L_LOFT            # fim da seção quadrada
TOL = 1e-3

# Corte na garganta (dez/2026): o divergente supersônico (ε = 4) gerou estados não físicos com SRK + FGM
# (T -> 60 K, Mach até 14,8) e derrubou o transiente. O domínio termina num trecho reto de L_EXT mm com o
# raio da garganta; a saída fica subsônica (Ma ≈ 0,9, p ≈ 41 bar abs) e o bocal mantém o papel acústico.
ATE_GARGANTA = True
L_EXT = 5.0
X_FIM = g2d.X_GARGANTA + L_EXT if ATE_GARGANTA else g2d.X_SAIDA


def ws_x(x):
    """Plano de trabalho perpendicular ao eixo x, em x dado (normal +x)."""
    return cq.Workplane(cq.Plane(origin=(x, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0)))


def revolve_perfil(pontos, arco=None):
    """Revolve em 360° em torno do eixo x um perfil no plano XY (x, r)."""
    w = cq.Workplane("XY").moveTo(*pontos[0])
    for p in pontos[1:]:
        if arco and p == "ARCO":
            w = w.threePointArc(*arco)
        else:
            w = w.lineTo(*p)
    return w.close().revolve(360, (0, 0, 0), (1, 0, 0))


def monta():
    camara = ws_x(0).rect(LADO, LADO).extrude(X_QUAD)
    transicao = (ws_x(X_QUAD).rect(LADO, LADO).workplane(offset=L_LOFT).circle(R_TRANS).loft(ruled=False))
    if ATE_GARGANTA:
        yc = g2d.YC
        meio = (g2d.X_GARGANTA - g2d.RC_GARG * math.sin(g2d.tc / 2), yc - g2d.RC_GARG * math.cos(g2d.tc / 2))
        bocal = revolve_perfil([(X_TRANS, 0), (X_TRANS, R_TRANS), g2d.P_CONV, "ARCO",
                                (X_FIM, g2d.R_GARG), (X_FIM, 0)],
                               arco=(meio, (g2d.X_GARGANTA, g2d.R_GARG)))
    else:
        bocal = revolve_perfil([(X_TRANS, 0), (X_TRANS, R_TRANS), g2d.P_CONV, "ARCO",
                                (g2d.X_SAIDA, g2d.R_SAIDA), (g2d.X_SAIDA, 0)],
                               arco=((g2d.X_GARGANTA, g2d.R_GARG), g2d.P_DIV))
    duto_o2 = revolve_perfil([(-g2d.L_INJ, 0), (-g2d.L_INJ, g2d.R_O2_IN), (g2d.X_TAPER, g2d.R_O2_IN),
                              (0, g2d.R_O2_OUT), (0, 0)])
    anel_h2 = revolve_perfil([(-g2d.L_INJ, g2d.R_POSTE), (-g2d.L_INJ, g2d.R_H2_EXT),
                              (0, g2d.R_H2_EXT), (0, g2d.R_POSTE)])
    fluido = camara.union(transicao).union(bocal).union(duto_o2).union(anel_h2, clean=True)
    return fluido.val()


def raio_max(f):
    bb = f.BoundingBox()
    return max(abs(bb.ymin), abs(bb.ymax), abs(bb.zmin), abs(bb.zmax))


def nome_da_face(f):
    bb = f.BoundingBox()
    plana_x = (bb.xmax - bb.xmin) < TOL
    x = 0.5 * (bb.xmin + bb.xmax)
    r = raio_max(f)
    if plana_x:
        if abs(x + g2d.L_INJ) < TOL:
            return "Entrada_O2" if r < g2d.R_POSTE else "Entrada_H2"
        if abs(x - X_FIM) < TOL:
            return "Saida"
        if abs(x) < TOL:
            return "Ponta_Poste" if r < g2d.R_POSTE + TOL else "Placa_Injetora"
        return "Parede_Bocal"
    if bb.xmax < TOL:                                   # paredes do injetor (x <= 0)
        if r < g2d.R_O2_OUT + TOL:
            return "Parede_Duto_O2"
        return "Parede_Anel_Interna" if r < g2d.R_POSTE + TOL else "Parede_Anel_Externa"
    if bb.xmax <= X_QUAD + TOL:
        return "Parede_Camara"
    if bb.xmax <= X_TRANS + TOL:
        return "Parede_Transicao"
    return "Parede_Bocal"


def main():
    solido = monta()
    print(f"seção quadrada até x = {X_QUAD:.2f} mm; loft até x = {X_TRANS:.2f} mm (R = {R_TRANS});"
          f" garganta em x = {g2d.X_GARGANTA}; saída em x = {X_FIM:.2f} mm")
    print(f"válido: {solido.isValid()}  volume = {solido.Volume()/1e3:.1f} cm³  faces = {len(solido.Faces())}")
    grupos = {}
    for f in solido.Faces():
        grupos.setdefault(nome_da_face(f), []).append(f)
    assy = cq.Assembly(name="Mascotte_A60_3D")
    assy.add(cq.Workplane().add(solido), name="Fluido")
    for nome, faces in grupos.items():
        for f in faces:
            assy.addSubshape(f, name=nome)
        area = sum(ff.Area() for ff in faces)
        print(f"{nome:22s} {len(faces):2d} face(s)  área = {area:10.2f} mm²")
    out = Path(__file__).parent / ("mascotte_A60_3D_garganta.step" if ATE_GARGANTA else "mascotte_A60_3D.step")
    assy.save(str(out), exportType="STEP")
    print("salvo:", out.name)


if __name__ == "__main__":
    main()
