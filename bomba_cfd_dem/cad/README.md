# CAD da bomba: domínio de fluido com faces nomeadas

Arquivos (gerados por `gerar_bomba.py`; rodar `verif_step.py` e `figuras_bomba.py` depois):

| Arquivo | Conteúdo |
|---|---|
| `Bomba_nomeada.step` | **Entregável.** 3 corpos (Succao, Rotor, Voluta), 62 faces nomeadas, em mm |
| `Bomba_nomeada.stl` | Reserva: um `solid` por corpo_nome |
| `relatorio_cad.json` | Parâmetros, valores derivados, áreas por nome e checagens |
| `bomba_cortes.png` / `bomba_3d.png` | Figuras de conferência |

## Dimensionamento (1D)

Ponto de projeto: **Q = 68,4 m³/h, H = 8,3 m, n = 1450 rpm**, o mesmo de Tang et al.
(2021), um estudo CFD-DEM no STAR-CCM+. Rotor por Gülich; voluta por Stepanoff
(velocidade constante).

| Grandeza | Valor | Origem |
|---|---|---|
| nq | 40,9 | n·√Q / H^0,75 |
| ψ ótimo | 0,883 | Gülich: 1,21·exp(−0,77·nq/100) |
| **D2** | **180 mm** | u2 = √(2gH/ψ) = 13,6 m/s |
| **b2** | **21 mm** | Kb2·(Q/n)^(1/3), Kb2 = 0,64·(ns/100)^(5/6) |
| Olho D0 | 95 mm | K0 = 4,0 |
| Pás | 6, e = 4 mm, cilíndricas (2D) | |
| β1B / β2B | 20° / 25° | β1 do escoamento = 17,3° + incidência |
| Envolvimento da pá | 77° | dθ/dr = −1/(r·tan β), β linear em r |
| Bordo de ataque | r1 = 52 mm, altura 31,7 mm | |
| Escorregamento (Wiesner) | 0,815 | |
| Hth / H (ηh = 0,85) | 9,9 m / **8,4 m** | contra 8,3 m de projeto |
| Garganta entre pás | 14,6 mm (entrada), 35,8 mm (saída) | passa partícula de até ~10 mm |
| Voluta | retangular, b3 = 45 mm, r3 = 94,5 mm (1,05 r2) | |
| Velocidade na voluta c3 | 5,49 m/s (K3 = 0,43) | |
| Garganta da voluta | 3463 mm² (74 × 45 mm) | |
| Folga da lingueta | 4,5 mm (5% de r2), ponta com 3 mm | |
| Sucção | Ø115 × 230 mm + cone de 60 mm até o olho | igual a Tang et al. |
| Descarga | bocal reto de 40 mm + transição de 150 mm + tubo Ø100 × 200 mm | |
| Volumes | Sucção 2,90 L, Rotor 0,77 L, Voluta 3,98 L (total 7,65 L) | |

## Sistema de coordenadas

- Unidades: **mm**.
- Eixo de rotação: **+z**. A sucção vem de +z, com o escoamento em −z no olho.
- Rotação **anti-horária vista de +z**: ω = **+1450 rpm em torno de +z**.
- Lingueta em +x (y = 0). Descarga tangencial em **+y**, com o eixo do tubo em x = 136 mm, z = 10,5 mm.
- Plano médio da saída do rotor: z = 10,5 mm.

## Nomes das faces e condições de contorno sugeridas

| Corpo (região) | Face | Condição sugerida no STAR |
|---|---|---|
| Succao (estática) | `entrada` | Mass Flow Inlet (água) + superfície de injeção das partículas |
| | `tubo_succao` | Parede estática |
| | `porca` | Parede **girando** a 1450 rpm (Local Rotation Rate, eixo z) |
| | `if_succao` | Interface com o Rotor |
| Rotor (RBM 1450 rpm) | `pas`, `cubo`, `disco` | Paredes (giram com a região) |
| | `if_succao`, `if_voluta` | Interfaces |
| Voluta (estática) | `if_voluta` | Interface com o Rotor |
| | `aro` | Parede **girando** a 1450 rpm (borda dos discos do rotor) |
| | `voluta`, `lingueta`, `bocal`, `tubo_saida` | Paredes estáticas |
| | `saida` | Pressure Outlet |

A `lingueta`, as `pas` e o `disco` ficam separados para dar relatórios de desgaste
por superfície.

## Importar no STAR-CCM+

1. *File > Import > Import CAD Model*, com o modo de nomes **One per face name**
   (o mesmo do biorreator) e unidades em mm.
2. Devem aparecer **3 partes** (Succao, Rotor, Voluta) e **2 contatos** entre partes
   (`if_succao` e `if_voluta`, com faces coincidentes).
3. *Assign Parts to Regions*: uma região por parte, com **interface a partir dos contatos**.
4. No Surface Repair, a diagnose *Part to part* vai acusar **faces duplicadas**
   nas duas interfaces. **Isso é esperado**: são as faces coincidentes das
   interfaces. Não apague.

## Simplificações (declarar no relatório)

- **Sem câmaras laterais** (side rooms) entre os discos do rotor e a carcaça, e sem
  folga do anel de desgaste. Sem vazamento interno nem atrito de disco no CFD: somar
  pelas correlações de Gülich no cálculo da eficiência.
- **Pás cilíndricas (2D)**, bordo de ataque reto e axial. Aceitável para nq ≈ 41.
- **Voluta retangular** com largura constante de 45 mm. A diferença de largura entre
  a saída do rotor (21 mm) e a voluta é fechada pelo `aro` (parede girando).
- Interface rotor/voluta em r = 92 mm: o rotor inclui um anel sem pás de 2 mm
  além de r2 = 90 mm.

## Revisão automática (estado atual: tudo OK)

`gerar_bomba.py` confere:
- 3 sólidos válidos (BRepCheck), cada um com 1 casca fechada;
- volumes sem sobreposição entre corpos;
- nenhuma face sem nome;
- áreas das interfaces iguais dos dois lados e iguais ao valor analítico
  (if_succao 6381,36 mm²; if_voluta 12139,11 mm²);
- tipo de superfície no STEP igual ao da face de origem;
- releitura do STEP com 3 sólidos, volume de 7,6519 L e contagem de nomes por
  corpo igual à da geração.

`verif_step.py` (independente, lê só o texto do STEP) confere:
- interfaces e planos de entrada/saída nas cotas certas;
- cilindros com os raios certos (if_voluta e aro r = 92; tubos 50 e 57,5);
- porca cônica e 24 faces de pá.
