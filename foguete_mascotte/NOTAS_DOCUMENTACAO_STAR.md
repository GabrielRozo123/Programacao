# Mascotte A-60 / RCM-3 (LOX/GH2, 60 bar) no STAR-CCM+ 2612: notas da documentação

## Lote 1: gás real

| Página | O que traz | Uso no caso |
|---|---|---|
| Real Gas Models Reference | Equações de estado: Peng–Robinson, Redlich–Kwong, SRK, SRK modificado, Van der Waals, Equilibrium Air, IAPWS-IF97. Propriedades por espécie: fator acêntrico, Tc, Pc, massa molar, cp (Constant, Polynomial in T, Table, **Thermodynamic Polynomial Data**, Gas Kinetics); o cp real inclui o termo de afastamento do gás ideal (Eq. 144). Field functions: fator de compressibilidade, pressão e temperatura reduzidas, velocidade do som, cp real. Propriedade *Density Limiting* | Escolher **SRK** (ver tabela abaixo). cp ideal por **Thermodynamic Polynomial Data** (NASA, coerente com o mecanismo). A página **não cita volume translation** (Peneloux) nem regras de mistura e parâmetro de interação binária: procurar na teoria ("Peng-Robinson/SRK Formulation") |
| Thermal Non-Equilibrium Model Reference | Modelo de duas temperaturas (translacional e vibracional) para escoamentos hipersônicos | **Não se aplica** ao Mascotte |

## Escolha da equação de estado: O2 a 60 bar (`eos_oxigenio.py`, referência Schmidt–Wagner/CoolProp)

| T (K) | Referência (kg/m³) | PR | SRK |
|---|---|---|---|
| 85 (injeção do LOX) | 1178 | 1329 (**+12,8 %**) | 1181 (**+0,3 %**) |
| 100 | 1106 | +12,6 % | −0,2 % |
| 120 | 999 | +10,7 % | −1,9 % |
| 140 | 857 | +5,6 % | −6,1 % |
| 150 | 748 | +0,2 % | −10,2 % |
| 160 | 389 | +1,1 % | −5,5 % |
| 200 a 300 | 142 a 80 | +1 a +3 % | −0,5 % |

- **SRK acerta a densidade do LOX na injeção** (0,3 %); o PR superestima em ~13 %, o que erra a razão de fluxos de quantidade de movimento J entre H2 e O2 (parâmetro que controla o comprimento do núcleo líquido).
- Perto da temperatura pseudocrítica (159 K a 60 bar) o SRK erra até 10 %, mas é uma camada fina; o PR é melhor ali.
- H2 a 287 K e 60 bar: 4,89 kg/m³, Z = 1,04 (quase ideal).
- Decisão provisória: **SRK**; testar PR como sensibilidade.

## Lote 2: FGM

| Página | O que traz | Uso no caso |
|---|---|---|
| Flamelet Generated Manifold Model Reference | Exige **Multi-Component Gas** + Reacting + Flamelet. Transporta fração de mistura Z e sua variância, variável de progresso c e sua variância. Massa molar e cp vêm da tabela. Schmidt turbulento separado por equação. Ignitor de variável de progresso. Fontes de usuário nas equações de Z e c | Material multicomponente gasoso (o LOX é tratado como "gás" denso pela equação de estado real) |
| FGM Table Reference | Mecanismo Chemkin (química + termo + transporte opcional). **Reatores de flamelet: 0D Ignition (reator de pressão constante; rápido e estável, superestima OH e CO), 1D Premixed Strained, 1D Premixed Freely Propagating**. Não há flamelet difusivo de contrafluxo. Variável de progresso: pesos manuais, entalpia química ou **ótimos**; para H2 o padrão é peso 1 no H2O. **Pressão absoluta única da tabela.** Faixa de razão de perda de calor (não adiabático). Temperatura mínima da tabela. Precisão simples ou dupla. Exporta e reimporta a tabela (.tbl) | Tabela a **60 bar**, correntes H2 a 287 K e O2 a 85 K; **temperatura mínima ≤ 85 K**; reator **0D Ignition** para começar (o mais robusto; a chama é difusiva e a dimensão Z cobre a mistura) e 1D Premixed Strained como comparação; variável de progresso com H2O (testar pesos ótimos) |
| FGM Reaction / FGM Kinetic Rate | Constante de dissipação, número de correntes; o FGM Reaction ativa **equação de estado ideal ou real**. Kinetic Rate: fonte de c vinda da tabela, recomendada para LES e quando ignição e extinção importam | Kinetic Rate |
| Restoring the Premixed FGM | Compatibilidade com versões antigas | Não se aplica |

**Atenção às propriedades de transporte:** se o arquivo de transporte do Chemkin for importado, viscosidade, condutividade e difusividade são tabeladas pela teoria cinética dos gases, que não vale para o LOX denso (viscosidade real a 85 K e 60 bar ~2e-4 Pa·s, ordens de grandeza acima da estimativa de gás). Em RANS de alto Reynolds a viscosidade turbulenta domina longe das paredes, mas é preciso verificar como o STAR trata isso com gás real.

**Mecanismo H2/O2 sugerido:** Burke et al. (2012), *Comprehensive H2/O2 kinetic model for high-pressure combustion* (Int. J. Chem. Kinet. 44, 444–474), validado a alta pressão.

## Lote 3: dimensões da tabela, correntes e gráficos

| Página | O que traz | Uso no caso |
|---|---|---|
| Table Dimensions Reference | FGM com duas correntes: razão de perda de calor, Z, variância de Z, c, variância de c (útil em pré-mistura). Grade adaptativa por tolerância ou número fixo de pontos (Z agrupado perto da estequiometria). Variâncias com mais de 1 ponto ativam as equações de transporte | Z adaptativo; variância de Z com ~11 a 21 pontos; c com ~21 a 51; **variância de c = 1 ponto** (chama difusiva); tabela adiabática para começar |
| Fluid Streams Reference | 2 ou 3 correntes; componentes, composição (massa ou mol) e **temperatura de cada corrente** | Oxidante: O2 puro a **85 K**. Combustível: H2 puro a **287 K** |
| Flamelet Table XY Plots | Gráficos de qualquer variável tabelada (temperatura, **densidade**, cp, viscosidade, condutividade, termo fonte de c) contra Z, c etc. | **Teste da tabela:** a densidade em Z = 0 deve dar ~1 181 kg/m³ (O2 a 85 K e 60 bar pelo SRK). Se der ~272 kg/m³ (O2 a 85 K e 60 bar como gás ideal: ρ = pM/RT), a tabela não está usando gás real |
| Coherent Flame Model / TFC | Modelos de chama pré-misturada | Não se aplicam (chama difusiva) |

Números do caso: Z estequiométrico do H2/O2 = 1/(1 + 8) = **0,111**; com 100 g/s de O2 e 70 g/s de H2, **O/F = 1,43** (muito rico) e Z global = **0,41**.

## Lote 4: equações de estado (teoria) e o caso (Coclite et al., arXiv 1502.05360)

**STAR:** a teoria traz as formas de Van der Waals, PR, RK, SRK e SRK modificado **para substância pura**; não documenta regras de mistura, parâmetro de interação binária, volume translation nem viscosidade e condutividade a alta pressão. Existe **User Defined EOS** (densidade e derivadas por field function), saída caso o SRK não baste. Conferir regras de mistura e transporte na GUI (propriedades da mistura do Multi-Component Gas).

**Caso RCM-3 (Coclite et al.):**

| Item | Valor |
|---|---|
| O2 | 0,1 kg/s, 85 K, 1 177,8 kg/m³, 4,35 m/s na saída do duto, intensidade turbulenta 5 %, escala 4 mm |
| H2 | 0,07 kg/s, 287 K, 5,51 kg/m³, 236 m/s, 5 %, 4 mm |
| Injetor | duto de O2 divergente de 3,6 para 5 mm; anel de H2 de 5,6 a 10 mm; 50 mm de comprimento |
| Câmara | 50 × 50 mm, modelada como cilindro de raio 28,21 mm; pressão 6 MPa; comprimento não informado no texto |
| Malha deles | ~18 000 células, 2D axissimétrica, 24 blocos estruturados |
| Mecanismo | Li et al. (9 espécies, 25 reações, válido até 9 MPa) |
| Termodinâmica | PR com regras de mistura clássicas (a = ΣΣ xi xj aij, b = Σ xi bi); viscosidade de Chung (Cho e Chung) e condutividade de Ely–Hanley |
| Tabela | 125 pontos em Z e C, 25 nas variâncias |
| Validação | **temperatura (CARS) em x = 15, 50 e 100 mm**, só 4 raios (4, 8, 12, 16 mm); imagem de OH (Abel): **chama fechando em x ≈ 90 mm** |

**Conclusões deles que importam aqui:**
1. Com equação de estado de gás ideal, o O2 a 85 K e 60 bar sai com 271,7 kg/m³ contra 1 177,8 e a vazão de O2 cai para 0,023 kg/s: inviável.
2. **Flamelet gerado com gás real ou ideal muda a chama:** com flamelet ideal a temperatura máxima e o ângulo de abertura da chama são maiores. Ou seja, é essencial saber se a tabela FGM do 2612 é gerada com gás real.
3. A química detalhada importa (esquemas reduzidos erram o atraso de ignição a baixa temperatura).

## Lote 5: malha adaptativa (AMR)

| Página | O que traz | Uso no caso |
|---|---|---|
| Adaptive Mesh General Workflow | **"AMR works for all the 3D volume mesh types, but not for 2D meshes or 2D axisymmetric analyses."** A malha inicial só é refinada (nunca engrossada abaixo do tamanho inicial); a superfície vem da tesselação inicial. Critérios: definidos pelo usuário (ex.: `mag(grad(${MachNumber}))*${AdaptionCellSize}` para choques) ou por modelo, inclusive **Mesh Adaption for Reacting Flows** | **Não serve para a etapa 2D axissimétrica**: lá a malha é refinada estaticamente. Entra na **etapa 3D** (câmara quadrada real), com o critério de escoamento reativo |
| Adaptive Mesh Model Reference | Refinamento por subdivisão; malha inicial trimmed, poliédrica, **2.5D** (uma célula de espessura); largura de transição; tamanho mínimo de célula; refinamento de prismas (isotrópico, tangente, normal); reconstrução de contorno; **critério para escoamento reativo com indicador de erro em espécies, temperatura, Z e c** | 3D: critério reativo em T e Z, tamanho mínimo ~0,05 mm junto ao lábio |
| Adaptive Mesh Solver Reference | Disparo por passo de tempo, intervalo de tempo ou evento; Refine/Coarsen Once; Evaluate Refinement Status; Clear Adaption | Em RANS permanente: disparo por iteração |
| Trimmed Cell Mesh Support | Células trimmed com níveis de octree diferentes lado a lado ficam sem refinamento; checar com Adaption Refinement Status = 4 | Se usar trimmed no 3D, conferir as células não refináveis |

## Falta (próximos lotes)
1. (Documentação não traz) regras de mistura e transporte a alta pressão: verificar na GUI.
2. Viscosidade e condutividade a alta pressão (Chung ou equivalente) para mistura real.
3. Página nova do 2612: **Real Gas compatibility with FGM** (a tabela é gerada com gás real? a densidade vem da tabela ou da equação de estado?).
4. Table Dimensions Reference e Fluid Streams Reference.
5. Teoria do FGM (integração com PDF presumida, normalização da entalpia).

## Teste do 2π (Mass Flow Inlet em axissimétrico), 1 iteração no 2612

Na face Entrada_O2: ρ = 234,1 kg/m³ e u = 263,5 m/s. Logo, ρ·u·A(360°) = 234,1 × 263,5 × 1,018e-5 = 0,628 kg/s = 2π × 0,1.
**Conclusão:** no axissimétrico, o STAR lê a vazão do Mass Flow Inlet **por radiano**. Entrar ṁ/2π:
O₂ 0,1/2π = 0,015915 kg/s; H₂ 0,07/2π = 0,011141 kg/s. Os relatórios de Mass Flow também são por radiano.

As densidades das faces depois de 1 iteração (O₂ 234, H₂ 12,97 kg/m³) ainda misturam a T de contorno com a
composição inicial da célula (Z = 0,41, PV = 1). A 287 K, essa composição dá ρ ≈ 12 kg/m³, compatível com a face do H₂.
Reavaliar depois de algumas iterações (esperado: O₂ 1 178 kg/m³ e cp 1 666 J/(kg·K) a 85 K; H₂ 4,89 kg/m³ a 287 K, CoolProp).

## Referências de temperatura (Cantera, Burke 2012, 60 bar; LOX 85 K, GH₂ 287 K)

- Afastamento de entalpia real − ideal do LOX a 85 K (CoolProp): −216 kJ/kg.
- T adiabática máxima: 3 621 K (entalpia real do LOX) e 3 639 K (ideal), ambas em Z ≈ 0,115 (≈ Z_st).
- T adiabática em Z = 0,41 (global): 1 610 K. A condição inicial de 1 650 K está só 40 K acima e não explica Tmax ≈ 3 800 K.
- Partida estável: Clear Solution; 1ª ordem; URF V 0,3, p 0,1, energia 0,3, FGM 0,5, k-ω 0,5;
  rampa nas vazões min(1, max(0,02, Iteration/500)); T entre 60 e 4 000 K.

## Diagnóstico do Tmax ≈ 3 750 K (tabela FGM exportada, 0D Ignition adiabática)

- A tabela está certa. Ordem dos dados no .tbl (File Version 5): Z externo, depois variância de Z, depois PV
  (`tabela_fgm/le_tabela_fgm.py`). T(Z) com PV = 1 e variância nula reproduz o equilíbrio com LOX de entalpia
  **ideal**: pico de 3 638 K contra 3 639 K no Cantera. Entalpia do O₂ a 85 K na tabela: −193 967 J/kg (ideal).
- **Causa do excesso:** a tabela guarda só 5 espécies (H, H2, H2O, O2, OH). No pico, O, HO2 e H2O2 somam
  1,6 a 2,2% em massa, quase tudo O (h_f ≈ +15,6 MJ/kg). A CFD reconstrói a entalpia, e daí a T pelo SRK, com
  as 5 espécies renormalizadas. A energia química do O "some" e vira calor sensível:
  ΔT ≈ Y_O·(h_f,O − h̄_f,outras)/cp ≈ 0,016 × 25,4e6 / 3 250 ≈ +125 K em Z_st e ≈ +190 K em Z = 0,08.
  Isso bate com a dispersão da CFD: +130 K de mediana no lado pobre e pico de 3 753 K.
- **Correção:** guardar as 8 espécies na tabela (incluir O, HO2 e H2O2), regenerar e dar propriedades críticas
  aos novos componentes (O como O2; HO2 e H2O2 com 728 K, 22,0 MPa, ω = 0,358).

## Tabela com 8 espécies: correção confirmada (URANS, passo 67, t = 0,134 ms)

- Tmax = 3 342,7 °C = 3 615,9 K, contra 3 621 K do equilíbrio com LOX real. Com 5 espécies eram 3 752 K.
- ρ na face da Entrada_H2 = 4,84 kg/m³ (CoolProp: 4,89). Entradas somam 0,02706 kg/s por radiano (rampa completa).
- Courant máximo = 74 com Δt = 2e-6 s: localizar as células. A continuidade cai pouco dentro de cada passo,
  com 15 iterações internas.
- Para mudar as espécies da tabela (Parameters > Species For Tabulation), foi preciso apagar a tabela antes.
  Os componentes foram recriados e as propriedades críticas tiveram de ser digitadas de novo. A solução não foi apagada.

## URANS até 6,2 ms (Δt = 1e-6 s, 1ª ordem, 13 núcleos): diagnóstico

- Tmax: média ~3 450 K, máximo 3 620 K. Fisicamente coerente (limite de 3 621 K).
- T_Saida: subiu de 1 650 para 1 702 K. **A saída ainda vê o gás inicial**: a lavagem não terminou
  (tempo de residência estimado em ~9 ms).
- mdot_Saida: média de 0,016 a 0,021 kg/s/rad (entrada: 0,02706), desvio-padrão de 0,014, com refluxo instantâneo.
  **Pico em ~1,2 kHz** (Welch; resolução de 244 Hz). O Tmax oscila no mesmo pico.
- 1º modo longitudinal de 1/4 de onda (fechado no injetor, aberto no Pressure Outlet): c = 1 885 m/s
  (produtos de Z = 0,41 a 1 610 K, γ = 1,305) dá 1 178 Hz para L = 0,40 m. **É ressonância acústica do contorno**:
  o Pressure Outlet a p constante reflete totalmente a onda. A chama responde a ela (acoplamento termoacústico artificial).
- Correção física: incluir o bocal com garganta bloqueada (saída supersônica, que não reflete para montante).
  c* = 2 469 m/s → d* = 9,44 mm para 0,17 kg/s a 60 bar (confirmar o valor do Mascotte, ~9 mm).
  Com razão de áreas 4, Ma_saída = 2,78 e p_e/p0 = 0,036 (≈ 2,1 bar).
- Courant máximo: ~40 em média com Δt = 1e-6 s. Continuidade cai ~2× por passo; "Temperature did not converge"
  em 8 a 24 células.

## Geometria fiel do A-60 (`mascotte_rcm3_A60_bocal.step`)

Fonte principal: Hannemann et al. (DLR), Mascotte A-10 e A-60, Progress in Propulsion Physics / EUCASS
(elib.dlr.de/118198): câmara quadrada de 50 mm; **478 mm do plano de injeção à garganta**; garganta de 15 mm no
A-10 e "6 mm menor", **9 mm, no A-60**; A-60 com O₂ 100 g/s e H₂ 70 g/s, 60 bar, O/F 1,4, J = 13,8;
tubo de O₂ de 5 mm e anel de H₂ de 5,6/10 mm. Poste de LOX: 3,6 → 5 mm com divergência de 10°
(tabela de injetor do arXiv 2311.15034, interpretado como meio-ângulo; trecho divergente de 3,97 mm).
O c* do Cantera (2 469 m/s) dá d* = 9,44 mm a 60 bar, coerente com os 9 mm (pressão prevista de ~63 a 66 bar
com parede adiabática).
Formato do bocal não publicado: convergente cônico de 30° a partir de x = 435,73 mm, arco de garganta com
R = 4,5 mm e divergente de 15° até ε = 4 (saída em x = 495,39 mm, R = 9 mm, Ma ≈ 2,8).
**Sem rampa de vazão**: com a garganta bloqueada, a pressão da câmara acompanha a vazão (2% de vazão daria ~1 bar).

## AMR no LES 3D (STAR 2612): calibração da prévia

Modelo Adaptive Mesh: Mid-Point Subdivision, Initial Mesh = Trimmed (HEX), Transition Width = 2,
Boundary Reconstruction = Smoothing. Critério Mesh Adaption for Reacting Flows (Max Refinement Level 3)
com Mixture Fraction, Progress Variable e Temperature.

- **Smoothing só funciona se a malha for gerada com o modelo Adaptive Mesh já ativo** (senão: "mesh is
  missing edges", e é preciso gerar a malha de novo). Também não pode ser ligado depois da 1ª adaptação.
- **Error Indicator Limits** = [engrossa abaixo, refina acima]. Padrões (T [2, 10] K; Z e PV
  [0,001, 0,01]) refinaram ~40% da malha no 1º nível: 1,23 → 4,77 M. Usados: T [50, 200], Z e PV [0,01, 0,05].
- **Min Adaption Cell Size vale para o diâmetro da esfera envolvente da célula filha** (aresta × √3), e só
  atua com Limit Cell Size marcado. 1e-3 m → aresta mínima de 1 mm; 6e-4 m → 0,5 mm.
- Sem piso: 1,23 → 2,90 → 11,7 M em 2 níveis. Piso de 1 mm: 1,244 M (os cilindros estáticos já tinham
  1 mm ou menos). **Piso de 0,5 mm: 1,533 → 1,551 M (escolhido).**
- Evaluate Refinement Status + Threshold de Adaption Refinement Status [1, 100]: vazia (malha trimmed 100% refinável).

## 3D: divergente do bocal inviável com SRK + FGM (segregado)

RANS 3D estacionário convergiu na câmara (64,4 bar, ṁ 0,170 kg/s, Tmax 3 525 K), mas o divergente
(ε = 4) produziu estados não físicos: faixas com T → 60 K, velocidade do som colapsando e Mach até 14,8
(o isentrópico daria Ma ≈ 2,8 e ~750 K na saída). No estacionário isso só quebrou na iteração 1 467; no
transiente (URANS ou LES) a compressibilidade 1/c² entra na equação da pressão e diverge na 1ª iteração.
Parede no-slip: faces a 4 000 K; slip: faces a 60 K (o sintoma muda, a causa não).
**Decisão:** cortar o domínio na garganta (x = 478 mm, r = 4,5 mm), saída subsônica com Ma ≈ 0,9:
p_saida ≈ 41 bar abs (−1,9e6 Pa gauge com referência de 60 bar), câmara ≈ 66 bar (γ ≈ 1,3, c* = 2 469 m/s).

## Transiente 3D (garganta cortada): o que funcionou e o que não

- RANS estacionário (1ª ordem): 66,5 bar, ṁ 0,170, Mach_max 0,88, Tmax 3 525 K.
- Steady → Implicit Unsteady: os nós do solver voltam ao padrão (Δt = 0,01 s!): ajustar DEPOIS da troca.
- **URANS SST estável** só com **convecção de 1ª ordem em tudo** e Δt = 2e-7 s (10 iterações internas),
  entrando por uma escada 1e-8 → 5e-8 → 2e-7. Com 2ª ordem na energia/FGM: faces de parede do injetor
  a 4 000 K e centenas de milhares de células travadas em 60 K (sobre/subelongação na interface LOX/gás),
  divergência em ~90 passos. Δt = 5e-7 diverge mesmo assim. Malha verificada (Face Validity 1,
  Volume Change mín. 0,011): não é a causa. No URANS estável o Mach_max fica em 1 a 2 (picos locais).
- **LES WALE falhou** em todas as variantes (BCD, 2ª ordem upwind, tudo em 1ª ordem): sem o μt do SST,
  surgem oscilações espúrias na interface LOX/gás no lábio do poste (Mach_max 20 a 45; 128 células com
  Mach > 5, todas no lábio). Problema conhecido de LES transcrítico com EOS cúbica (literatura usa
  esquemas "double-flux"). Candidatos para tentar depois (Segregated Flow > Expert, ver Flow Models Reference):
  Limiting Acoustic-CFL (Per-Model; "larger values damp more spurious oscillations"), Unsteady Flux
  Dissipation Corrections = On, e Upwind Blending Factor do BCD acima de 0,15.
- **Decisão para o vídeo:** produção em URANS SST, 1ª ordem, Δt = 2e-7, 1 ms, com AMR e hardcopy.

### Produção URANS: divergência com AMR e passo de tempo adaptativo

- **1ª tentativa (AMR a cada 50 passos, Δt fixo 2e-7):** divergiu no passo 258 (t ≈ 44 µs), 7 passos
  depois da adaptação do passo 250. Hardcopies dos passos 200/225/250 mostravam campo saudável → explosão
  súbita (Y-momentum 610, Mach 11 → faces da Ponta_Poste a 4000 K → erro não-finito em Sdr).
  Sanidade: o "blob" de densidade > 500 kg/m³ a jusante era artefato (LOX a ~8 m/s anda 0,1 mm em 14 µs).
- **Correção adotada:** AMR desligado durante a corrida (malha já adaptada mantida) +
  **Adaptive Time-Step** com provider **Convective CFL**: Target Mean 0,5, **Target Max 5,0**, Cut-off 0;
  teto = Time-Step do Implicit Unsteady (2e-7); Minimum Time-Step 2e-8; Change Factor Bounds 0,5/1,2;
  Verbosity on. CFL máximo medido no estado saudável: 5,43 → Δt proposto 1,84e-7 (confirmado na corrida).
- "Refresh Time-Step Proposals" fica cinza até rodar um passo com o modelo ativo.
- Com Δt variável, as cenas usam Update por **Delta Time = 5e-6 s** (200 quadros em 1 ms).
- Monitor do Δt: Expression Report `$TimeStep` → Create Monitor and Plot (eixo X em Physical Time).

### Produção URANS (2ª tentativa): "balão" de turbulência no fluido denso

- Com Δt adaptativo e sem AMR, não divergiu, mas a partir de **~45 µs** (mesmo instante da explosão da
  1ª tentativa → AMR inocente) a chama inchou até ocupar a câmara, p_camara foi de 0,67 a 2,4 MPa gauge,
  "Turbulent viscosity limited" passou de ~9 para ~171 mil células e ~190 células/iteração batiam na T mínima.
- Threshold Turbulent Viscosity Ratio > 1e4 e Threshold Density > 300 kg/m³ mostram o **mesmo bloco**,
  colado no poste de LOX → μt = ρk/ω amplificado ~100× pela densidade do oxigênio denso (realimentação:
  μt alto → mistura exagerada → mais fluido frio/denso → mais μt).
- Opções da doc K-Omega: Durbin (já é padrão, não resolve), Compressibility Correction (dilatação, não se
  aplica), Free-Shear Modification (só Wilcox). Usada: **Turbulent Viscosity User Scaling** (modelo opcional;
  aparece em Physics Values > User Turbulent Viscosity Scaling, Method = Field Function) com
  `escala_mut = min(1, 100/${Density})` (Dimensionless). Mínimo medido 0,0842 (LOX a ~1 190 kg/m³).
- Reinício a partir de `@03000` (t ≈ 32 µs), salvo como `chama_URANS_v2.sim`, Auto Save com 5 arquivos.

### Testes de solver contra a deriva de pressão (todos a partir de 31,6 µs, com escala de μt)

| Variante | p_camara ~44 µs | Observação |
|---|---|---|
| SIMPLE, 10 iterações internas | ~0,74 MPa | continuidade parada (~26-31) dentro do passo |
| SIMPLE, 20 iterações | 0,77 MPa | energia/momento convergem melhor; continuidade parada; "T did not converge" cai à metade |
| SIMPLEC + Enhanced Stability + URF vel 0,8 + Dynamic Local URF, 15 it. | 0,78 MPa | momento converge bem melhor; pressão idêntica |

- Min/Max Allowable Absolute Pressure = 1e4 / 1e8 Pa → não são a origem de "pressure corrections limited".
- A curva de pressão é a mesma com três algoritmos → deriva determinística do modelo, não erro de convergência.
- SIMPLEC seguiu até 74 µs: p_camara 2,6 MPa gauge e subindo mais rápido que a 1ª corrida
  (que fez pico de 2,41 MPa em 123 µs); "T did not converge" ~10 800, pressure corrections limited ~8 000.
- **Decisão:** encerrar o transiente 3D para o 1º post. Post 1 = RANS 3D estacionário (garganta cortada,
  66,5 bar) com vídeo de câmera girando em volta da chama. Transiente 3D fica para a parte 2
  (Peng-Robinson para densidade do LOX, Coupled Flow, eventualmente esquema "double-flux"/equilíbrio de fases).
