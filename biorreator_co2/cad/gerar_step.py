"""Gera os STEP do biorreator de 15 kL (unidades: mm; z para cima; origem no ponto mais baixo do fundo)."""
import math, os
import cadquery as cq

OUT = os.path.dirname(os.path.abspath(__file__))

# --- Tanque (volume de líquido) ---
R_esf, C_z = 1816.667, 1816.667          # calota esférica: raio e centro em z
a0 = -math.pi / 2
a1 = math.atan2(300 - C_z, 1000)
am = 0.5 * (a0 + a1)
mid = (R_esf * math.cos(am), C_z + R_esf * math.sin(am))
H = 4124.0
perfil = (cq.Workplane("XZ").moveTo(0, 0).threePointArc(mid, (1000, 300))
          .lineTo(1000, H).lineTo(0, H).close())
tanque = perfil.revolve(360, (0, 0, 0), (0, 1, 0))

# --- Chicanas (4x) ---
ch = cq.Workplane("XY").box(220, 20, H - 300, centered=False).translate((800, -10, 300))
chicanas = ch
for ang in (90, 180, 270):
    chicanas = chicanas.union(ch.rotate((0, 0, 0), (0, 0, 1), ang))

# --- Agitador: eixo + 3 cubos + 9 pás ---
z_imp = (915.0, 1830.0, 2745.0)
agit = cq.Workplane("XY").circle(50).extrude(2800)
pa0 = (cq.Workplane("XY").box(387.5, 300, 20, centered=False).translate((70, -150, -10))
       .rotate((0, 0, 0), (1, 0, 0), 45))          # borda +y fica mais alta
for z in z_imp:
    agit = agit.union(cq.Workplane("XY").circle(100).extrude(240).translate((0, 0, z - 120)))
    for ang in (0, 120, 240):
        agit = agit.union(pa0.rotate((0, 0, 0), (0, 0, 1), ang).translate((0, 0, z)))

# --- Aspersores ---
asp_fundo = cq.Workplane("XY").box(320, 25, 25, centered=False).translate((80, -12.5, 337.5))
asp_lat = cq.Workplane("XY").box(280, 25, 25, centered=False).translate((700, 20, 2122.5))

# --- Rotor (região MRF) ---
rotor = cq.Workplane("XY").circle(600).extrude(2260).translate((0, 0, 700))

pecas = {"Tanque": tanque, "Chicanas": chicanas, "Agitador": agit,
         "Asp_Fundo": asp_fundo, "Asp_Lateral": asp_lat, "Rotor": rotor}
for nome, w in pecas.items():
    cq.exporters.export(w, os.path.join(OUT, f"{nome}.step"))

# --- Alternativa: volumes de fluido já recortados ---
fluido = tanque.cut(chicanas).cut(agit).cut(asp_fundo).cut(asp_lat)
f_est = fluido.cut(rotor)
f_rot = fluido.intersect(rotor)
cq.exporters.export(f_est, os.path.join(OUT, "Fluido_Estat.step"))
cq.exporters.export(f_rot, os.path.join(OUT, "Fluido_Rot.step"))

def vol(w): return w.val().Volume() / 1e9
for nome, w in list(pecas.items()) + [("Fluido_Estat", f_est), ("Fluido_Rot", f_rot)]:
    print(f"{nome:13s} V = {vol(w):.5f} m3  solidos = {len(w.solids().vals())}")
print("Fluido total", vol(f_est) + vol(f_rot))
