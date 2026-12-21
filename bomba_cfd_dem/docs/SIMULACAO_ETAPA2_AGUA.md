# Etapa 2: bomba só com água (STAR-CCM+ 2612)

Objetivo: ter um caso de água **confiável** (altura, torque, eficiência) antes de
colocar a areia. A malha e as regiões desta etapa são a base da etapa 3 (CFD-DEM).

Roteiro:
1. Importar o STEP.
2. Diagnosticar a superfície.
3. Criar as regiões e as interfaces.
4. Gerar a malha.
5. Rodar em regime permanente com MRF, **só para inicializar**.
6. Rodar em transiente com RBM (malha deslizante): é este o resultado.

Valores de referência usados abaixo:

| Grandeza | Valor |
|---|---|
| Vazão | 68,4 m³/h = 0,019 m³/s → **18,954 kg/s** (água do STAR, ρ = 997,561 kg/m³) |
| Rotação | **1450 rpm** em torno de **+z** (anti-horária vista da sucção), ω = 151,84 rad/s |
| 1 volta | 0,04138 s |
| Δt de 1° | **1,1494e-4 s** (360 passos por volta) |
| Velocidade média | entrada Ø115: 1,83 m/s; saída Ø100: 2,42 m/s |
| Esperado | H ≈ 8,3–9 m; torque ≈ 12–14 N·m; potência no eixo ≈ 1,8–2,1 kW |

O torque esperado é P_hid / η / ω, com P_hid = ρgQH = 1543 W. A faixa corresponde
a η de 0,75 a 0,85: sem vazamento no anel, a eficiência do CFD costuma sair alta.

## 1. Importar

1. *File > Import > Import CAD Model* → `bomba_cfd_dem/cad/Bomba_nomeada.step`.
2. Opções:
   - unidades em **mm**;
   - uma parte por corpo;
   - part surfaces **uma por nome de face** (*One per face name*);
   - *Mark sharp edges* ligado (30°);
   - tesselação **Fine**.
3. Confira em *Geometry > Parts*:
   - **Succao**: 4 superfícies;
   - **Rotor**: 5 superfícies;
   - **Voluta**: 12 superfícies.

   No total são 21 part surfaces, porque `if_succao` e `if_voluta` aparecem em dois
   corpos. Se uma part surface tiver o nome genérico do corpo, o modo de nomes não
   foi o certo: reimporte.

## 2. Diagnóstico de superfície (10 min)

Siga o checklist de `PREPROC_SURFACE_REPAIR.md`, com as **3 partes** no modelo ativo:
- *Per-part*: zero faces que se cruzam, zero non-manifold, zero arestas livres;
- *Part to part*: só *Duplicate*/*Close proximity* (às vezes *Pierced*) nas
  interfaces. É esperado: são 3 corpos fechados que se encostam, o 1º caso da tabela
  de várias partes;
- limite próprio *Edge Length* < 0,5 mm → zero;
- diagnóstico *Feature*: erro ciano em junções reais (pontas das pás, lingueta) →
  *Not a feature error*.

**Não conserte nada** no Surface Repair. Só feche a ferramenta. Em especial, **não**
use *Auto-repair* nem *Merge* com *Active Model*: os dois destroem as interfaces.

## 3. Regiões e interfaces

Feito assim na 2612 (conferido na tela):

1. **Importação:** *File > Import > Import CAD Model into 3D-CAD*.
   - Opções: *Import Face Names* e *Check Body Validity* ligados. *Convert CAD to
     Faceted*, *Remove Redundant Topology* e *Simplify Geometry* desligados.
   - Output esperado: "3 bodies", "All imported bodies are valid".
2. **Partes:** feche o 3D-CAD. Clique com o direito em *3D-CAD Model 1* e escolha
   *New Geometry Part*:
   - *CAD Part with 3D-CAD Association*;
   - **Create Part Contacts from Coincident Entities** ligado;
   - *Sharp CAD edges* 30°;
   - *Tessellation Fine*.

   Saem 3 partes e **2 contacts in-place**: `if_succao/if_succao` e
   `if_voluta/if_voluta`.
3. **Regiões:** selecione as 3 partes, clique com o direito e escolha *Assign Parts
   to Regions*:
   - **Create a Region for Each Part**;
   - **Create a Boundary for Each Part Surface**;
   - **Create Boundary-mode Interfaces From Contacts**. *Contact-mode* é para malha
     conforme e não serve para o rotor deslizante.

   Output: "3 regions, 21 boundaries, 2 interface(s)". As interfaces `Rotor/Succao` e
   `Rotor/Voluta` saem como *Internal Interface*, *In-place*, *Connectivity
   Imprinted*. São não conformes: cada região tem a própria malha, e o rotor gira.

## 4. Malha (Automated Mesh, por parte)

*Geometry > Operations > New > Mesh > Automated Mesh*, entrada: as 3 partes.
- Meshers:
  - **Surface Remesher**;
  - **Polyhedral Mesher**;
  - **Prism Layer Mesher**.
- **Per-part meshing ligado.** Cada parte é malhada sozinha, então o mesher não
  reclama das faces coincidentes nas interfaces.

*Default Controls*:

| Controle | Valor |
|---|---|
| Base Size | **3 mm** |
| Target Surface Size | 100% |
| Minimum Surface Size | 25% (0,75 mm) |
| Surface Curvature | 36 pontos por círculo |
| Surface Proximity | 2 pontos no vão (câmaras de 5 mm → ~2,5 mm) |
| Surface Growth Rate | 1,3 |
| Number of Prism Layers | 3 |
| Prism Layer Total Thickness | 0,6 mm (absoluto) |
| Prism Layer Stretching | 1,3 |

*Custom Controls* (Surface Control):

| Nome | Part surfaces | Target / Minimum |
|---|---|---|
| `Fino` | `pas`, `lingueta` | 50% (1,5 mm) / 25% |
| `Tubos` | `tubo_succao`, `entrada`, `tubo_saida`, `saida` | 200% (6 mm) / 50% |

Para o `Fino`, ative também *Surface Curvature* com 72 pontos por círculo, por causa
do nariz das pás.

Execute a operação. Esperado: **~1 a 1,5 milhão de células**, quase metade delas
nas camadas de prisma.

Depois, *Mesh > Diagnostics*:
- zero células com volume negativo;
- *Face Validity* < 0,95: zero ou quase zero;
- *Volume Change* < 1e-3: só algumas dezenas;
- *Skewness* > 85°: poucas, e longe das interfaces.

**Me mande:** número de células por região e o resumo do diagnóstico.

**Resultado na 2612 (malha M1):** saiu em 24 s, com estes controles:
- Default Controls como na tabela;
- `Fino` em `pas` e `lingueta`;
- `Tubos` em `tubo_succao` e `tubo_saida`;
- `Entrada_saida` em `entrada` e `saida`, com 200% e sem prisma;
- `Interfaces` nos 4 `if_*`, sem prisma. No meshing por partes, o STAR trata tudo
  como parede, então os prismas precisam ser desligados à mão.

| Região | Células |
|---|---|
| Rotor | 221 176 |
| Voluta | 225 392 |
| Succao | 24 798 |
| **Total** | **471 366** |

Qualidade: zero volume negativo, Face Validity ≥ 0.95 em 100% das células, Volume
Change mínimo de 9e-3. Os prismas aparecem nas pás e na lingueta (2.8 mm de
espessura no plano médio). A folga entre o bordo de fuga (r = 90) e a interface
(r = 90.5) é de 0.5 mm.

**Estudo de malha:** a M1 serve para acertar o caso inteiro. A **M2** é a mesma
receita com Base Size de **2 mm** (~1.3 milhão de células). Compare H e Mz entre M1
e M2, primeiro no MRF e depois no transiente.

> Sobre a etapa 3: a areia de 1 mm pede células de ~3 mm ou mais no miolo. O
> `Fino` (1,5 mm) e as camadas de prisma ficam só junto às paredes. Vamos checar a
> fração de vazio nessas células quando ligarmos o DEM.

## 5. Física e regime permanente com MRF (só inicialização)

### Continuum `Agua`

- Three Dimensional;
- **Steady** (vira Implicit Unsteady no passo 6);
- Liquid (Water), Constant Density;
- Segregated Flow;
- Turbulent → RANS → **Realizable K-Epsilon Two-Layer**, Two-Layer All y+ Wall
  Treatment;
- **sem gravidade nesta etapa**. Ela entra na etapa 3 com g = (0, −9,81, 0) m/s²:
  eixo horizontal e descarga para cima.

### Movimento

1. *Tools > Motions > New > Rotation*: nome `Rot1450`, Rotation Rate **1450 rpm**,
   Axis Direction **[0, 0, 1]**, Axis Origin [0, 0, 0].
2. Região `Rotor` > *Physics Values > Motion Specification*:
   - **MRF** (agora): Motion = Stationary; Reference Frame = o frame da `Rot1450`;
   - **RBM** (passo 6): Motion = `Rot1450`; Reference Frame = Lab.

### Condições de contorno

| Região: fronteira | Tipo | Valores |
|---|---|---|
| Succao: `entrada` | Mass Flow Inlet | 18,954 kg/s; intensidade turbulenta 5%, escala 8 mm |
| Voluta: `saida` | Pressure Outlet | 0 Pa (manométrica); backflow 5% / 8 mm |
| Rotor: `pas`, `cubo`, `disco` | Wall | giram com a região (nada a fazer) |
| Voluta: `aro`, `disco_ext`, `cubo_ext`, `eixo`; Succao: `porca` | Wall **girante** | *Tangential Velocity Specification* = **Local Rotation Rate**, 1450 rpm em torno de [0,0,1] pela origem |
| demais | Wall | estática, no-slip |

### Relatórios (crie já, eles servem para as duas fases)

- `mdot_in`, `mdot_out`: Mass Flow em `entrada` e `saida`. Conferência: soma ≈ 0.
- `pt_in`, `pt_out`: **Mass Flow Averaged** de *Total Pressure* em `entrada` e `saida`.
- `H`: Expression Report `(${pt_out} - ${pt_in}) / (997.561 * 9.81)` [m].
- `Mz_rotor`: Moment, eixo [0,0,1] pela origem, Pressure + Shear, em `pas`, `cubo`
  e `disco`.
- `Mz_atrito`: mesmo Moment em `aro`, `disco_ext`, `cubo_ext`, `eixo` e `porca`
  (atrito de disco).
- `P_eixo`: Expression `-(${Mz_rotor} + ${Mz_atrito}) * 151.8436` [W]. O momento do
  fluido sobre o rotor é negativo (contra a rotação), então P_eixo sai positiva.
- `eta`: Expression `997.561 * 9.81 * 0.019 * ${H} / ${P_eixo}`.
- `Fx_rotor`, `Fy_rotor`: Force em x e y nas paredes do Rotor (carga radial).

Crie monitores e gráficos para `H`, `Mz_rotor` e `eta`.

### Rodar

- Inicial: velocidade 0, pressão 0.
- **~1500 iterações**. Pare quando H e Mz variarem menos de 0,5% nas últimas 200
  iterações. Resíduos oscilando em ~1e-3 é normal com MRF, por causa do rotor
  congelado diante da lingueta.
- Se divergir nas primeiras 50 iterações: relaxação da pressão 0,2 e da velocidade
  0,5. Depois volte para 0,3 / 0,7.
- **Esses números não são o resultado.** Anote H e torque só para comparar, e salve
  o `.sim` como `bomba_agua_MRF.sim`.

### Resultado do MRF na malha M1 (1500 iterações)

| Grandeza | Valor | Projeto |
|---|---|---|
| H | **8.242 m** | 8.3 m |
| Mz_rotor | −11.673 N·m | — |
| Mz_atrito | −0.462 N·m (3.8% do total) | — |
| P_eixo | **1843 W** | 1.8–2.1 kW |
| η | **0.832** | sem vazamento no anel de desgaste nem perdas mecânicas |

Os resíduos estabilizam perto de 1e-6 por volta da iteração 600, e H e Mz ficam
estáveis a partir de ~300 iterações.

## 6. Transiente com RBM (o resultado da etapa 2)

**Sonda de pressão na lingueta:** crie um ponto em (97, −3, 10.5) mm, na Voluta,
3 mm à frente da face `lingueta` (conferido no CAD), e um relatório de Static
Pressure nesse ponto. Use o monitor a cada passo de tempo. A FFT dele deve mostrar
o pico de 145 Hz da passagem das pás.

1. Continuum: troque Steady por **Implicit Unsteady**, com 2ª ordem no tempo.
2. Região `Rotor`: Motion = `Rot1450`, Reference Frame = Lab (RBM).
3. *Solvers > Implicit Unsteady*:
   - Time-Step **1.1494e-4 s** (1° por passo);
   - Temporal Discretization: 2nd-order.
4. *Stopping Criteria*:
   - Maximum Inner Iterations **10**;
   - Maximum Physical Time **0.4138 s** (10 voltas);
   - desligue *Maximum Steps*.
5. Nos monitores, Trigger = **Time Step**. Salve a cada volta (*Auto Save* a cada
   360 passos).
6. Salve como `bomba_agua_RBM.sim` e rode. Ordem de grandeza com 44 núcleos e
   ~1,2 M células: **30–60 min por volta**, ou seja, a noite toda para 10 voltas.

Critérios:
- os resíduos devem cair pelo menos 2 ordens dentro de cada passo. Se não caírem,
  suba para 15 iterações internas;
- regime periódico: média de H e Mz em uma volta variando menos de 1% entre voltas
  seguidas. Normalmente aparece entre a 4ª e a 6ª volta;
- resultado: **média da última volta** de H, P_eixo, η e Mz. Mz deve oscilar com a
  frequência de passagem de pá, 6 × 24,17 Hz = 145 Hz.

**Me mande:** os gráficos de H e Mz no tempo e as médias da última volta. Com isso
fechamos o ponto de projeto. Depois vêm a curva H-Q (0,6Q, 0,8Q, 1,2Q e 1,4Q) e a
etapa 3 (areia).

### Resultado do RBM na malha M1 (10 voltas, 21/12/2026)

Rodada de 17:21 a 19:53 (≈15 min por volta, 44 núcleos, 471 mil células). Os
dados estão em `resultados/M1_RBM/`, processados com
`python pos/analise_transiente.py resultados/M1_RBM`.

Os CSV do STAR vieram com a coluna `Time`. As iterações do MRF ficaram todas no
primeiro instante, e o limite de amostras do monitor deixou um ponto a cada 1.6 Δt,
menos no `p_lingueta`, que tem os 3600 passos. O script reinterpola tudo num
passo uniforme.

**Médias por volta:**

| Volta | H (m) | P_eixo (W) | η | Mz_rotor (N·m) | p_lingueta (Pa) |
|---|---|---|---|---|---|
| 1 | 7.979 | 1758.4 | 0.844 | −11.118 | −3632 |
| 2 | 7.846 | 1755.0 | 0.831 | −11.093 | −2831 |
| 3 | 7.772 | 1756.1 | 0.823 | −11.099 | −2359 |
| 4 | 7.762 | 1756.4 | 0.822 | −11.102 | −2237 |
| 6 | 7.763 | 1756.5 | 0.822 | −11.104 | −1799 |
| 8 | 7.757 | 1756.3 | 0.821 | −11.103 | −1946 |
| 10 | **7.760** | **1756.3** | **0.8215** | **−11.104** | **−1949** |

- **Regime periódico a partir da 4ª volta.** H, P_eixo e η variam menos de 0.1%
  entre voltas. A média da pressão na lingueta só assenta na 6ª volta.
- Mz_atrito (−0.463 N·m) ainda deriva 0.02% por volta: o fluido das câmaras
  laterais demora a entrar em rotação. É desprezível, porque é 4% do torque.

**Ponto de projeto (média da 10ª volta):**

| Grandeza | MRF | RBM | Diferença | Projeto |
|---|---|---|---|---|
| H | 8.242 m | **7.760 m** | −5.8% | 8.3 m |
| P_eixo | 1843 W | **1756 W** | −4.7% | 1.8–2.1 kW |
| η | 0.832 | **0.821** | −1.1 pt | — |

O MRF congela o rotor numa só posição em relação à lingueta. O RBM é a média real
das posições, então **o resultado da etapa 2 é o do RBM**. Na M2 a comparação será
RBM com RBM.

**Pulsações (10ª volta, pico a pico):**
- H: 7.05 a 8.26 m (±7.8%);
- Mz_rotor: 0.49 N·m (4.4%);
- P_eixo: 75 W;
- p_lingueta: 6.8 kPa, cerca de 8% do Δp da bomba (81 kPa).

**FFT (3 últimas voltas, resolução 8.1 Hz):**
- H, Mz_rotor, P_eixo e η: pico em **144.9 Hz = 5.99 × f_rot** (passagem de pá),
  com harmônicos em 290 e 435 Hz;
- p_lingueta: 145, 290 e 435 Hz com amplitudes parecidas (~1.2 kPa), o maior em
  290 Hz. A folga pá-lingueta é pequena (95.7 − 90 = 5.7 mm, 6% de r2), e por isso
  o pulso é estreito e rico em harmônicos;
- mdot_out: domina 290 Hz.

Figuras: `resultados/M1_RBM/transiente.png` e `resultados/M1_RBM/fft.png`.
