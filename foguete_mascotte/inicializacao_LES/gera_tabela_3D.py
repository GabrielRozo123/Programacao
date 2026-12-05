"""
gera_tabela_3D.py
Gira o campo do URANS 2D axissimétrico (t ≈ 6 ms) para o domínio 3D do LES e grava uma tabela XYZ para
as Initial Conditions do STAR-CCM+ (Table(x,y,z)).

- Pontos 3D em grades cartesianas por zona, com o dobro do tamanho de célula da malha 3D (o STAR interpola).
- Cada ponto recebe o valor da célula 2D mais próxima em (x, r). r é limitado ao raio da câmara 2D
  (28,21 mm), o que cobre os cantos da seção quadrada.
- Velocidade: u_x = V_i; V_j é a componente radial, então u_y = V_j·y/r e u_z = V_j·z/r.
- Bocal (x > 400 mm, fora do domínio 2D): T, Z, variância e PV médios da seção 2D em x ≈ 390 mm;
  velocidade axial média e radial nula; pressão gauge 0 (o transiente do LES ajusta o resto).
"""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

AQUI = Path(__file__).parent
d = np.genfromtxt(AQUI / "tabela_2D_URANS_6ms.csv", delimiter=",", skip_header=1)
VI, VJ, P, T, Z, ZV, PV, X2, Y2 = (d[:, k] for k in range(9))
arv = cKDTree(np.c_[X2, Y2])
R_CAM_2D, X_FIM_2D = 0.02821, 0.400

ZONAS = [  # (x0, x1, raio ou None = caixa da câmara, espaçamento) em m
    (-0.050, 0.000, 0.0055, 0.5e-3),
    (-0.003, 0.005, 0.0035, 0.25e-3),
    (0.000, 0.030, 0.008, 0.5e-3),
    (0.030, 0.150, 0.015, 2e-3),
    (0.000, 0.4954, None, 4e-3),
    (0.465, 0.4954, 0.010, 0.8e-3),
]
pts = []
for x0, x1, r, h in ZONAS:
    xs = np.arange(x0, x1 + 1e-9, h)
    m = r if r else 0.025
    ys = np.arange(-m, m + 1e-9, h)
    Xg, Yg, Zg = np.meshgrid(xs, ys, ys, indexing="ij")
    q = np.c_[Xg.ravel(), Yg.ravel(), Zg.ravel()]
    if r:
        q = q[np.hypot(q[:, 1], q[:, 2]) <= r]
    pts.append(q)
q = np.unique(np.round(np.vstack(pts), 6), axis=0)
x, y, z = q.T
r = np.hypot(y, z)

# valores 2D por vizinho mais próximo em (x, r)
_, i = arv.query(np.c_[np.minimum(x, X_FIM_2D), np.minimum(r, R_CAM_2D)])
ux, ur = VI[i].copy(), VJ[i].copy()
out = {"Pressure": P[i].copy(), "Temperature": T[i].copy(), "MixtureFraction": Z[i].copy(),
       "MixtureFractionVariance": ZV[i].copy(), "ProgressVariable": PV[i].copy()}

# bocal: médias (por área) da seção 2D em x ≈ 390 mm
sec = np.abs(X2 - 0.390) < 1.5e-3
w = Y2[sec]
medias = {k: np.average(v[sec], weights=w) for k, v in
          [("Temperature", T), ("MixtureFraction", Z), ("MixtureFractionVariance", ZV), ("ProgressVariable", PV)]}
ux_med = np.average(VI[sec], weights=w)
bocal = x > X_FIM_2D
for k, v in medias.items():
    out[k][bocal] = v
out["Pressure"][bocal] = 0.0
ux[bocal], ur[bocal] = ux_med, 0.0

rr = np.where(r > 1e-9, r, 1.0)
uy, uz = ur * y / rr, ur * z / rr
cols = ["X", "Y", "Z", "VelocityX", "VelocityY", "VelocityZ", "Pressure", "Temperature",
        "MixtureFraction", "MixtureFractionVariance", "ProgressVariable"]
M = np.c_[x, y, z, ux, uy, uz, out["Pressure"], out["Temperature"], out["MixtureFraction"],
          out["MixtureFractionVariance"], out["ProgressVariable"]]
np.savetxt(AQUI / "inicial_LES_3D.csv", M, delimiter=",", header=",".join(cols), comments="", fmt="%.6g")
print(f"{len(q)} pontos; médias do bocal: " + ", ".join(f"{k} {v:.4g}" for k, v in medias.items())
      + f", u {ux_med:.3g} m/s")
print("T: %.0f a %.0f K; Z: %.3f a %.3f" % (M[:, 7].min(), M[:, 7].max(), M[:, 8].min(), M[:, 8].max()))
