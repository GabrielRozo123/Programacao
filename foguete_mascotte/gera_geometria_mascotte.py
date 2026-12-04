"""
gera_geometria_mascotte.py
==========================
Geometria 2D axissimétrica do caso ONERA Mascotte RCM-3 / A-60 (LOX/GH2, 60 bar), para o STAR-CCM+.

Dimensões (Coclite et al., arXiv 1502.05360, seção IV):
  O2   : duto divergente, diâmetro 3,6 mm na entrada e 5 mm na saída
  H2   : anel coaxial, diâmetros interno 5,6 mm e externo 10 mm (lábio do poste de O2 = 0,3 mm)
  injetor com 50 mm de comprimento; câmara quadrada 50 × 50 mm modelada como cilindro de raio 28,21 mm
  (mesma área). A PARTE RETA do duto de O2 (L_RETO) e o COMPRIMENTO DA CÂMARA (L_CAMARA) não estão no texto
  do artigo: valores provisórios, a confirmar na descrição oficial do RCM-3.

Formato: perfil no plano x–y (x = eixo de simetria, y = raio), extrudado 1 mm em −z. No STAR, a face
"Plano_2D" (z = 0) é a usada para a malha 2D (Badge for 2D Meshing), com modelo Axisymmetric.
Unidades: mm. Origem: centro da face de injeção (ponta do poste de O2).
"""
from pathlib import Path

import cadquery as cq

L_INJ, L_RETO, L_CAMARA = 50.0, 20.0, 400.0      # mm (L_RETO e L_CAMARA provisórios)
R_O2_IN, R_O2_OUT, R_POSTE, R_H2_EXT, R_CAM = 1.8, 2.5, 2.8, 5.0, 28.21
ESP = 1.0                                          # espessura da fatia (mm)

PONTOS = [(-L_INJ, 0), (-L_INJ, R_O2_IN), (-L_INJ + L_RETO, R_O2_IN), (0, R_O2_OUT), (0, R_POSTE),
          (-L_INJ, R_POSTE), (-L_INJ, R_H2_EXT), (0, R_H2_EXT), (0, R_CAM), (L_CAMARA, R_CAM), (L_CAMARA, 0)]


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
    if abs(x - L_CAMARA) < tol:
        return "Saida"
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
    perfil = cq.Workplane("XY").polyline(PONTOS).close().extrude(-ESP)
    solido = perfil.val()
    grupos = {}
    for f in solido.Faces():
        grupos.setdefault(nome_da_face(f), []).append(f)
    assy = cq.Assembly(name="Mascotte_RCM3")
    assy.add(cq.Workplane().add(solido), name="Fluido")
    for nome, faces in grupos.items():
        for f in faces:
            assy.addSubshape(f, name=nome)
        print(f"{nome:22s} {len(faces)} face(s)")
    out = Path(__file__).parent / "mascotte_rcm3_axissimetrico.step"
    assy.save(str(out), exportType="STEP")
    print("salvo:", out.name)


if __name__ == "__main__":
    main()
