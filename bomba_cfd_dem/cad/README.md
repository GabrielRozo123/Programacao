# CAD da bomba: domínio de fluido 3D com faces nomeadas

Versão 2: a geometria de uma bomba centrífuga de verdade, com:
- **rotor fechado** com 6 pás 3D de dupla curvatura (tipo Francis);
- **voluta espiral** com seção trapezoidal e topo arredondado;
- **lingueta** com espessura e **bocal difusor**;
- **câmaras laterais** (side rooms) na frente e atrás do rotor.

Arquivos gerados por `gerar_bomba.py`. Depois, rode `verif_step.py`,
`figuras_bomba.py` e `render_3d.py`.

| Arquivo | Conteúdo |
|---|---|
| `Bomba_nomeada.step` | **Entregável.** 3 corpos (Succao, Rotor, Voluta), 60 faces, 19 nomes, em mm |
| `Bomba_nomeada.stl` | Reserva: um `solid` por corpo_nome |
| `relatorio_cad.json` | Parâmetros, pás por linha de corrente, seções da voluta, áreas por nome e checagens |
| `bomba_cortes.png` | Corte meridional, corte em planta e evolução das seções da voluta |
| `bomba_3d.png` / `bomba_rotor.png` / `bomba_voluta.png` | Vistas 3D: conjunto, rotor sem o disco frontal, voluta cortada no plano médio |

## Dimensionamento (1D)

Ponto de projeto: **Q = 68,4 m³/h, H = 8,3 m, n = 1450 rpm**. É o mesmo de Tang et
al. (2021), um estudo CFD-DEM no STAR-CCM+. Rotor por Gülich; voluta por Stepanoff
(velocidade constante).

| Grandeza | Valor | Origem |
|---|---|---|
| nq | 40,9 | n·√Q / H^0,75 |
| ψ ótimo | 0,883 | Gülich: 1,21·exp(−0,77·nq/100) |
| **D2** | **180 mm** | u2 = √(2gH/ψ) = 13,6 m/s |
| **b2** | **21 mm** | Kb2·(Q/n)^(1/3), Kb2 = 0,64·(ns/100)^(5/6) |
| Olho D0 / cubo | 95 mm / 30 mm | K0 = 4,0 |
| Pás | 6, e = 4 mm, **3D (dupla curvatura)** | nariz arredondado nos primeiros 6 mm |
| β2B | 25° em todas as linhas de corrente | |
| Escorregamento (Wiesner) | 0,815 | |
| Hth / H (ηh = 0,85) | 9,9 m / **8,4 m** | contra 8,3 m de projeto |
| Folga mínima entre pás vizinhas | 14,7 mm | passa partícula de até ~10 mm |
| Voluta | círculo de base r3 = 94,5 mm (1,05 r2), b3 = 41 mm no círculo de base | |
| Seção da voluta | flancos abrindo a 15°, topo elíptico tangente aos flancos | |
| Velocidade na voluta c3 | 5,49 m/s (K3 = 0,43) | |
| **Garganta** | **3463 mm²** além da lingueta; parede externa em r = 166,7 mm | |
| Lingueta | ponta em y = 0, de r = 94,5 a 98,5 mm (2,7 mm no plano médio, 3 mm nas laterais) | folga para o rotor 4,5 mm (5% de r2) |
| Bocal difusor | garganta → Ø100 em 190 mm (cone equivalente ≈ 5°), eixo em x = 145 mm | |
| Câmaras laterais | folga axial de 5 mm, discos com 5 mm de espessura | |
| Sucção | Ø115 × 230 mm + cone de 60 mm até o olho | igual a Tang et al. |
| Descarga | bocal de 190 mm + tubo Ø100 × 200 mm | |
| Volumes | Sucção 2,90 L, Rotor 0,73 L, Voluta + câmaras 4,31 L (total 7,94 L) | |

### Pás 3D (bordo de ataque inclinado dentro do olho)

O bordo de ataque fica no arco do cubo (240°) e no arco do disco (200°), por isso é
inclinado. β1B sai do triângulo de velocidades com c1m = 2,3 m/s (já com bloqueio),
mais 3° de incidência. β varia linear no comprimento meridional até β2B = 25°.

| Linha de corrente | r no bordo de ataque | β1B | Envolvimento |
|---|---|---|---|
| cubo (extrapolada, dentro do metal) | 23,1 mm | 36,3° | 128° |
| 25% | 31,0 mm | 29,0° | 121° |
| meio | 37,0 mm | 25,3° | 115° |
| 75% | 43,0 mm | 22,4° | 109° |
| disco (extrapolada, dentro do metal) | 50,9 mm | 19,6° | 103° |

### Seções da voluta (área além de r3 cresce linear com φ)

| φ | 10° | 45° | 90° | 180° | 270° | 360° (garganta) |
|---|---|---|---|---|---|---|
| r externo (mm) | 97,3 | 106,5 | 117,3 | 136,4 | 153,1 | 166,7 |

Entre a lingueta e φ = 5° a seção é constante (cunha). Ali a área é pequena e
limitada por uma aresta mínima de ~1 mm.

## Sistema de coordenadas

- Unidades: **mm**.
- Eixo de rotação: **+z**. A sucção vem de +z, com o escoamento em −z no olho.
- Rotação **anti-horária vista de +z**: ω = **+1450 rpm em torno de +z**.
- Lingueta em +x (y = 0). Descarga em **+y**, com o eixo do tubo em x = 145 mm, z = 10,5 mm.
- Plano médio da saída do rotor: z = 10,5 mm. Discos do rotor: cubo de z = −5 a 0;
  disco frontal de z = 21 a 26.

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
| | `aro` | Parede **girando**: borda dos dois discos (r = 90,5) |
| | `disco_ext` | Parede **girando**: face externa do disco frontal (câmara frontal) |
| | `cubo_ext` | Parede **girando**: face traseira do cubo (câmara traseira) |
| | `eixo` | Parede **girando**: luva do eixo (r = 20) |
| | `carcaca` | Parede estática das câmaras laterais |
| | `anel` | Parede estática: anel de desgaste fechado (z = 56) |
| | `voluta`, `lingueta`, `bocal`, `tubo_saida` | Paredes estáticas |
| | `saida` | Pressure Outlet |

As paredes girantes da região estática (`aro`, `disco_ext`, `cubo_ext`, `eixo`,
`porca`) usam *Wall Rotation* com 1450 rpm em torno de +z. São elas que dão o
**torque de atrito de disco**. Para o torque total do eixo, some o momento em z de
`pas` + `cubo` + `disco` + `aro` + `disco_ext` + `cubo_ext` + `eixo` + `porca`.

`lingueta`, `pas`, `disco`, `voluta` e `carcaca` ficam separados para dar
relatórios de desgaste por superfície.

## Importar no STAR-CCM+

1. *File > Import > Import CAD Model*, com o modo de nomes **One per face name**
   (o mesmo do biorreator) e unidades em mm.
2. Devem aparecer **3 partes** (Succao, Rotor, Voluta) e **2 contatos** entre partes
   (`if_succao` e `if_voluta`, com faces coincidentes).
3. *Assign Parts to Regions*: uma região por parte, com **interface a partir dos contatos**.
4. No Surface Repair, a diagnose *Part to part* vai acusar **faces duplicadas**
   nas duas interfaces. **Isso é esperado**: são as faces coincidentes das
   interfaces. Não apague.
5. Pás, espiral e bocal são superfícies B-spline (o STEP tem ~10 MB). Por isso, a
   malha de superfície precisa de *curvature refinement* nas `pas` (bordo de
   ataque) e na `lingueta`.

## Simplificações (declarar no relatório)

- **Anel de desgaste fechado**. Não há vazamento da câmara frontal de volta para o
  olho: a folga real, de ~0,3 mm, não comporta partícula de 1 mm no DEM não
  resolvido. Some a perda volumétrica pelas correlações de Gülich.
- **Sem furos de equilíbrio** no cubo e sem selo/gaxeta: a câmara traseira termina
  na luva do eixo (r = 20 mm).
- **Lingueta com ponta reta** (2,7 a 3 mm de espessura, sem arredondamento).
- Discos do rotor com espessura constante de 5 mm e borda reta. A interface
  rotor/voluta fica em r = 90,5 mm, ou seja, 0,5 mm além do bordo de fuga das pás
  (r2 = 90 mm).

## Revisão automática (estado atual: tudo OK)

`gerar_bomba.py` confere:
- 3 sólidos válidos (BRepCheck), cada um com 1 casca fechada;
- volumes sem sobreposição entre corpos;
- todos os 19 nomes presentes e nenhuma face sem nome; `lingueta` com 1 face;
- áreas das interfaces iguais dos dois lados e iguais ao valor analítico
  (if_succao 6381,36 mm²; if_voluta 11941,19 mm²; aro 5686,28 mm²);
- nenhuma face menor que 5 mm² nem aresta menor que 1 mm, para não haver lascas
  para o mesher (a menor aresta é 1,06 mm, no flanco da cunha da lingueta);
- tipo de superfície no STEP igual ao da face de origem;
- releitura do STEP: 3 sólidos válidos, 7,945 L, e contagem de nomes por corpo igual
  à da geração.

`verif_step.py` (independente, lê só o texto do STEP) confere:
- interfaces e planos de entrada/saída nas cotas certas;
- cilindros com os raios certos: if_voluta e aro r = 90,5; eixo r = 20; disco_ext
  r = 52,5; tubos 50 e 57,5;
- planos do anel (z = 56), do cubo_ext (z = −5) e do disco_ext (z = 26);
- lingueta com 1 face plana em y = 0, porca cônica, faces de pá em múltiplo de 6, e
  os 19 nomes esperados.
