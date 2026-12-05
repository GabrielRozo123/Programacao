"""
gera_geometria_mascotte.py
==========================
Geometria 2D axissimétrica do caso ONERA Mascotte RCM-3 / A-60 (LOX/GH2, 60 bar), para o STAR-CCM+.

Dimensões:
  O2   : duto de 3,6 mm de diâmetro que diverge até 5 mm na ponta do poste, com 10° de meio-ângulo
         (Coclite et al., arXiv 1502.05360; tabela de injetor em arXiv 2311.15034)
  H2   : anel coaxial, diâmetros interno 5,6 mm e externo 10 mm (lábio do poste de O2 = 0,3 mm)
  câmara quadrada 50 × 50 mm modelada como cilindro de raio 28,21 mm (mesma área)
  bocal: garganta de 9 mm no caso A-60, a 478 mm do plano de injeção
         (Hannemann et al., EUCASS/Progress in Propulsion Physics, Mascotte A-10/A-60)
  O FORMATO do convergente e do divergente não é dado nas referências: convergente cônico de 30°,
  arco de garganta com raio igual ao raio da garganta e divergente cônico de 15° até razão de áreas 4
  (saída supersônica, Ma ≈ 2,8, que não reflete ondas para a câmara). O comprimento do injetor (L_INJ)
  também é provisório.

Formato: perfil no plano x–y (x = eixo de simetria, y = raio), extrudado 1 mm em −z. No STAR, a face
"Plano_2D" (z = 0) é a usada para a malha 2D (Badge for 2D Meshing), com modelo Axisymmetric.
Unidades: mm. Origem: centro da face de injeção (ponta do poste de O2).
"""
from pathlib import Path

import cadquery as cq

import math

L_INJ = 50.0                                       # mm (provisório)
R_O2_IN, R_O2_OUT, R_POSTE, R_H2_EXT, R_CAM = 1.8, 2.5, 2.8, 5.0, 28.21
ANG_POSTE = 10.0                                   # meio-ângulo da divergência do duto de O2 (graus)
X_GARGANTA, R_GARG = 478.0, 4.5                    # garganta de 9 mm (A-60)
ANG_CONV, ANG_DIV, EPS_SAIDA = 30.0, 15.0, 4.0     # graus, graus, razão de áreas na saída
RC_GARG = R_GARG                                   # raio do arco da garganta
ESP = 1.0                                          # espessura da fatia (mm)

X_TAPER = -(R_O2_OUT - R_O2_IN) / math.tan(math.radians(ANG_POSTE))
YC = R_GARG + RC_GARG                              # centro do arco da garganta: (X_GARGANTA, YC)
tc, td = math.radians(ANG_CONV), math.radians(ANG_DIV)
P_CONV = (X_GARGANTA - RC_GARG * math.sin(tc), YC - RC_GARG * math.cos(tc))   # tangência convergente/arco
P_DIV = (X_GARGANTA + RC_GARG * math.sin(td), YC - RC_GARG * math.cos(td))    # tangência arco/divergente
X_CONV = P_CONV[0] - (R_CAM - P_CONV[1]) / math.tan(tc)                       # início do convergente
R_SAIDA = R_GARG * math.sqrt(EPS_SAIDA)
X_SAIDA = P_DIV[0] + (R_SAIDA - P_DIV[1]) / math.tan(td)


def perfil():
    return (cq.Workplane("XY").moveTo(-L_INJ, 0).lineTo(-L_INJ, R_O2_IN).lineTo(X_TAPER, R_O2_IN)
            .lineTo(0, R_O2_OUT).lineTo(0, R_POSTE).lineTo(-L_INJ, R_POSTE).lineTo(-L_INJ, R_H2_EXT)
            .lineTo(0, R_H2_EXT).lineTo(0, R_CAM).lineTo(X_CONV, R_CAM).lineTo(*P_CONV)
            .threePointArc((X_GARGANTA, R_GARG), P_DIV).lineTo(X_SAIDA, R_SAIDA).lineTo(X_SAIDA, 0)
            .close())


def nome_da_face(f):
    c, n = f.Center(), f.normalAt()
    if abs(n.z) > 0.99:
        return "Plano_2D" if abs(c.z) < 1e-6 else "Plano_Tras"
    x, y = c.x, c.y
    tol = 1e-6
    if abs(y) < tol:
        return "Eixo"
    if abs(x + L_INJ) < tol:
        return "Entrada_O2" if y < R_POSTE else "Entrada_H2"
    if abs(x - X_SAIDA) < tol:
        return "Saida"
    if x > X_CONV - tol and y > tol:
        return "Parede_Bocal"
    if abs(y - R_CAM) < tol:
        return "Parede_Camara"
    if abs(x) < tol and y > R_H2_EXT:
        return "Placa_Injetora"
    if abs(x) < tol:
        return "Ponta_Poste"
    if abs(y - R_H2_EXT) < tol:
        return "Parede_Anel_Externa"
    if abs(y - R_POSTE) < tol:
        return "Parede_Anel_Interna"
    return "Parede_Duto_O2"


def main():
    print(f"poste: divergência de x = {X_TAPER:.2f} a 0 mm; convergente começa em x = {X_CONV:.2f} mm; "
          f"garganta em x = {X_GARGANTA} mm (R = {R_GARG}); saída em x = {X_SAIDA:.2f} mm (R = {R_SAIDA:.2f})")
    solido = perfil().extrude(-ESP).val()
    grupos = {}
    for f in solido.Faces():
        grupos.setdefault(nome_da_face(f), []).append(f)
    assy = cq.Assembly(name="Mascotte_RCM3")
    assy.add(cq.Workplane().add(solido), name="Fluido")
    for nome, faces in grupos.items():
        for f in faces:
            assy.addSubshape(f, name=nome)
        print(f"{nome:22s} {len(faces)} face(s)")
    out = Path(__file__).parent / "mascotte_rcm3_A60_bocal.step"
    assy.save(str(out), exportType="STEP")
    print("salvo:", out.name)


if __name__ == "__main__":
    main()
