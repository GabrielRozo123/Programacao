"""Estimativas de ordem de grandeza para o DEM da bomba (areia de quartzo, d = 1 mm).

Para cada módulo de Young: tempo de Rayleigh, subpassos DEM por passo de fluido,
overlap máximo de Hertz num choque contra parede rígida e velocidade crítica
(Eq. 3247 do STAR). Também calcula o coeficiente de Archard a = k·ρ_parede/H.
"""
import math

RHO, D, NU = 2650.0, 1e-3, 0.25          # areia de quartzo
DT_FLUIDO = 1.1494e-4                     # 1 grau por passo a 1450 rpm
FRACAO_RAYLEIGH = 0.2                     # passo DEM = 20% do tempo de Rayleigh

R = D / 2
m = RHO * math.pi / 6 * D**3
print(f"massa da partícula {m:.3e} kg | U2 = {1450 * 2 * math.pi / 60 * 0.09:.1f} m/s")

for E in (7e10, 1e9, 1e8):
    G = E / (2 * (1 + NU))
    t_r = math.pi * R * math.sqrt(RHO / G) / (0.1631 * NU + 0.8766)
    e_eq = E / (1 - NU**2)                # parede muito mais rígida que a partícula
    v_crit = math.sqrt(0.8 * E / (math.pi * RHO * (1 - NU**2)))
    sobre = [(15 * m * v**2 / (16 * e_eq * math.sqrt(R)))**0.4 / D * 100 for v in (5, 10, 14)]
    print(f"E = {E:.0e} Pa: t_R = {t_r:.2e} s, {DT_FLUIDO / (FRACAO_RAYLEIGH * t_r):.0f} subpassos, "
          f"overlap 5/10/14 m/s = {sobre[0]:.1f}/{sobre[1]:.1f}/{sobre[2]:.1f} % de d, "
          f"v_crit = {v_crit:.0f} m/s")

RHO_PAREDE, H_PAREDE = 7200.0, 2e9       # ferro fundido
for k in (1e-4, 1e-3, 1e-2):
    print(f"Archard k = {k:.0e}: a = {k * RHO_PAREDE / H_PAREDE:.1e} kg/J (padrão do STAR: 1e-2)")
