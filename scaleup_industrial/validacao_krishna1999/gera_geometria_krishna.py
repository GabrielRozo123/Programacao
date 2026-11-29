"""
gera_geometria_krishna.py
=========================
Coluna cilíndrica de Krishna et al. (1999), ar–água, D = 0,38 m, para o STAR-CCM+ (STEP, mm).

Domínio = região de dispersão com topo de degassing: H = 2,4 m, que é a altura de dispersão esperada
para 1,8 m de líquido em repouso a U = 0,23 m/s (ε ≈ 0,25). Medições na altura de 1,6 m, como no artigo.
Coordenadas: origem no centro da base, y vertical  ⇒ gravidade [0, −9,81, 0].

Faces: Aspersor_Centro (disco r ≤ 95 mm: bolhas grandes + pequenas), Aspersor_Anel (95 < r ≤ 190 mm:
só pequenas), Topo (degassing), Parede.
"""
from pathlib import Path

import cadquery as cq

D, H, RC = 380.0, 2400.0, 95.0


def main():
    cil = cq.Solid.makeCylinder(D / 2, H, cq.Vector(0, 0, 0), cq.Vector(0, 1, 0))
    disco = cq.Face.makeFromWires(cq.Wire.makeCircle(RC, cq.Vector(0, 0, 0), cq.Vector(0, 1, 0)))
    corpo = cil.split(disco)
    corpo = corpo.Solids()[0] if hasattr(corpo, "Solids") and corpo.Solids() else corpo
    faces = corpo.Faces()

    def sel(cond):
        return [f for f in faces if cond(f)]

    nomes = {
        "Aspersor_Centro": sel(lambda f: abs(f.Center().y) < 1e-6 and f.Area() < 3.2e4),
        "Aspersor_Anel": sel(lambda f: abs(f.Center().y) < 1e-6 and f.Area() > 3.2e4),
        "Topo": sel(lambda f: abs(f.Center().y - H) < 1e-6),
        "Parede": sel(lambda f: f.geomType() == "CYLINDER"),
    }
    for k, v in nomes.items():
        assert len(v) == 1, (k, len(v))
        print(f"{k:16s} área = {v[0].Area() / 1e6:.5f} m²")
    assy = cq.Assembly(name="Coluna_Krishna")
    assy.add(cq.Workplane().add(corpo), name="Dispersao")
    for k, v in nomes.items():
        assy.addSubshape(v[0], name=k)
    out = Path(__file__).parent / "coluna_krishna_D380_H2400.step"
    assy.save(str(out), exportType="STEP")
    print("salvo:", out.name, "| volume =", round(corpo.Volume() / 1e9, 4), "m³")


if __name__ == "__main__":
    main()
