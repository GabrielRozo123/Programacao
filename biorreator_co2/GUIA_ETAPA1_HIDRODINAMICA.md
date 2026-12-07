# Etapa 1: hidrodinâmica Euler–Euler (RANS, MRF) do biorreator de 15 kL, setup 1

Arquivo: `bio15kL_EMP_s1_hidro.sim`
Objetivo: escoamento ar/água convergido a 60 rpm, com q_sub = 120 L/min e q_side = 0.

Saídas desta etapa:
- Po pelo torque;
- holdup e tempo de residência do gás;
- campo de ε;
- kLa "local" (potencial).

A transferência de massa (Dissolution) entra na Etapa 2, sobre este escoamento.

Convenções: z para cima, origem no ponto mais baixo do fundo, unidades em m.

---

## A. Geometria (3D-CAD)

| Corpo | Como fazer |
|---|---|
| `Tanque` | Esboço no plano XZ: arco de centro (0; 1,8167) de (0; 0) a (1,0; 0,30); linha até (1,0; 4,124); linha até (0; 4,124); linha pelo eixo até (0; 0). Revolver 360° em torno de Z. |
| `Chicana` (4×) | Bloco com x de 0,80 a 1,02, y de −0,01 a 0,01, z de 0,30 a 4,124. Padrão circular em Z: 4× a 90°. |
| `Eixo` | Cilindro com r = 0,05, z de 0 a 2,80. |
| `Cubo` (3×) | Cilindro com r = 0,10, altura 0,24, centrado em z = 0,915 / 1,830 / 2,745. |
| `Pa` (9×) | Bloco com x de 0,07 a 0,4575, y de −0,15 a 0,15, z de −0,01 a 0,01. Girar +45° em torno de X. Padrão circular em Z (3× a 120°). Transladar para z = 0,915 e fazer padrão linear em Z (3×, passo de 0,915). |
| `Asp_Fundo` | Bloco com x de 0,08 a 0,40, y de −0,0125 a 0,0125, z de 0,3375 a 0,3625. |
| `Asp_Lateral` | Bloco com x de 0,70 a 0,98, y de 0,020 a 0,045 (folga de 10 mm da chicana +x), z de 2,1225 a 2,1475. |
| `Rotor` | Cilindro com r = 0,60, z de 0,70 a 2,96. |

**Conferência do sentido das pás:** na pá que aponta para +x, a borda do lado +y precisa ficar **mais alta**. Com rotação positiva em torno de +z, isso dá **bombeamento para baixo** (hipótese inicial; o tempo de residência do gás de 21 s ajuda a discriminar depois). Se ficou ao contrário, gire −45°.

**Nomes de faces** (antes das booleanas; os nomes passam para o resultado):

| Face | Nome |
|---|---|
| Costado | `parede` |
| Calota do fundo | `fundo` |
| Topo plano do tanque | `superficie` |
| Chicanas | `chicanas` |
| Eixo | `eixo` |
| Cubos | `cubos` |
| Pás | `pas` |
| Face de cima (z = 0,3625) do aspersor de fundo | `inlet_sub` |
| Demais faces do aspersor de fundo | `asp_fundo` |
| Face de cima (z = 2,1475) do aspersor lateral | `inlet_side` |
| Demais faces do aspersor lateral | `asp_lateral` |
| Faces do Rotor | `rotor_if` |

**Booleanas:**
- `Fluido` = Tanque − (chicanas + aspersores + eixo + cubos + pás).
- Mantenha o `Rotor` como corpo separado.

## B. Partes e regiões

1. Transferir `Fluido` e `Rotor` para Geometry Parts.
2. Geometry > Operations > New > Boolean > **Subtract**: `Fluido` − `Rotor`. Nome: `Fluido_Estat`.
3. Geometry > Operations > New > Boolean > **Intersect**: `Fluido` ∩ `Rotor`. Nome: `Fluido_Rot`.
4. Execute as duas. Confira que `Fluido_Rot` contém as faces `pas`, `cubos` e parte de `eixo`.
5. **Imprint** (Operations > New > Imprint, método Precise) entre `Fluido_Estat` e `Fluido_Rot`.
6. **Assign Parts to Regions**:
   - uma região por parte;
   - um boundary por superfície;
   - criar interfaces a partir dos contatos.
   - Nomes das regiões: `Estatico` e `Rotativo`.
   - Nome da interface: `IF_Rotor`.

## C. Malha (Automated Mesh)

Mesher: Surface Remesher + Polyhedral + Prism Layer.

| Controle | Valor |
|---|---|
| Base Size | 0,03 m |
| Target Surface Size (padrão) | 100% |
| Minimum Surface Size | 10% |
| Prismas | 2 camadas, espessura total 4 mm |
| Surface Control `pas`, `cubos` | alvo de 8 mm |
| Surface Control `inlet_sub`, `inlet_side`, `asp_fundo`, `asp_lateral` | alvo de 4 mm, mínimo de 2 mm |
| Surface Control `superficie` | sem prismas |
| Volume Control `VC_Rotor` (forma: cilindro do Rotor) | 0,02 m |
| Volume Control `VC_Pluma_Fundo` (cilindro r = 0,45, z de 0,30 a 1,0) | 0,015 m |
| Volume Control `VC_Pluma_Lateral` (bloco x de 0,6 a 1,0, y de −0,2 a 0,25, z de 2,05 a 2,6) | 0,015 m |

Alvo: ~2 a 3 M células. Me mande o número de células e um corte da malha no plano y = 0,02.

## D. Física (continuum `EMP_Agua_Ar`)

> Lição do Mascotte: **desligue o Auto-select** antes de escolher os modelos.

**Modelos do continuum:**
- Three Dimensional;
- Steady;
- Multiphase → Eulerian Multiphase (EMP);
- Multiphase Interaction;
- Turbulent;
- Gravity;
- Cell Quality Remediation.

A formulação de escoamento é Multiphase Segregated Flow.

**Fases** (Multiphase > Eulerian Phases > New):

| Fase | Modelos | Propriedades |
|---|---|---|
| `Agua` | Multi-Component Liquid, Non-reacting, Constant Density, K-Epsilon (Realizable Two-Layer, All y+) | Componentes `H2O`, `O2` e `CO2`. Em O2 e CO2: densidade 999,7 kg/m³ e viscosidade 7,0e-4 Pa·s (iguais às da água); só a massa molar é a de cada espécie (32,00 e 44,01). Difusividade molecular: O2 = 3,0e-9 m²/s, CO2 = 2,5e-9 m²/s. H2O: 999,7 kg/m³ e 7,0e-4 Pa·s. |
| `Ar` | Multi-Component Gas, Non-reacting, Constant Density, Turbulence Response | Componentes `O2`, `N2` e `CO2`. Densidade constante de 1,36 kg/m³ (ar a 37 °C e ~1,21 bar, pressão média do tanque). Viscosidade 1,9e-5 Pa·s. |

**Por que densidade constante no gás:** evita ligar um modelo de energia, já que o caso é isotérmico. O efeito da pressão hidrostática no equilíbrio entra pelo K0 = H0/p_abs.

Se o Multi-Component Gas exigir Ideal Gas (e, portanto, energia), me avise antes de continuar. A alternativa é Segregated Fluid Temperature nas duas fases, com T = 310,15 K e Interphase Energy Transfer.

**Nomes dos componentes:** use exatamente `O2` e `CO2` nas duas fases, para o mapeamento automático do Dissolution. Se o banco de líquidos não tiver O2 ou CO2, adicione H2O, renomeie e troque a massa molar.

**Interação** (Phase Interactions > New > `Agua` > `Ar` (Continuous-Dispersed); nome `Agua_Ar`):

| Modelo | Ajuste |
|---|---|
| Drag Force | Tomiyama (se pedir contaminação: Slightly Contaminated) |
| Lift Force | Tomiyama |
| Turbulent Dispersion Force | padrão |
| Virtual Mass Force | coeficiente 0,5 |
| Interaction Length Scale | Constant, **0,005 m** (5 mm, hipótese da patente) |
| Interaction Area Density | padrão |
| Wall Lubrication / Particle Induced Turbulence | **desligados** nesta etapa |

**Gravidade e referências:**
- Gravity = [0; 0; −9,81].
- Reference Pressure = 101 325 Pa.
- Reference Altitude no topo: [0; 0; 4,124].

**Movimento (MRF):**
- Tools > Motions > New > Rotation. Nome `Rot_60rpm`; eixo [0; 0; 1]; origem [0; 0; 0]; **60 rpm** (positivo).
- Região `Rotativo` > Physics Values > Motion Specification > Reference Frame = `Rot_60rpm`.
- A parte do `eixo` que fica na região `Estatico` (z de 0 a 0,70) também gira. No boundary dela: Tangential Velocity Specification > Local Rotation Rate = 60 rpm, eixo z.

## E. Condições de contorno

**`inlet_sub`** (Velocity Inlet):

| Fase | Velocidade | Fração de volume | Composição |
|---|---|---|---|
| Ar | 0,443 m/s | 0,5 | O2 = 0,2323; CO2 = 0,00061; N2 = 0,7671 (mássicas) |
| Agua | 0 m/s | 0,5 | H2O = 1 |

Conferência: 120 L/min normais = 2,408e-3 kg/s de ar = 1,771e-3 m³/s a 1,36 kg/m³. Área de 8,0e-3 m² × 0,5 × 0,443 m/s ✓.

**`inlet_side`** (Velocity Inlet): no setup 1, **ar com velocidade 0 e fração de volume 0** (desligado).
Para o setup 4 (60 L/min): Ar a 0,253 m/s com fração de volume 0,5.

**`superficie`** (Wall, desgaseificação):
- Phase Conditions > Ar > Type = **Phase Permeable**: o gás sai e a água enxerga uma parede.
- Shear Stress Specification = **Slip** (é superfície livre, não parede real). Se a opção estiver por fase, aplique na Agua.

**Paredes:** `parede`, `fundo`, `chicanas`, `asp_fundo` e `asp_lateral` são No-slip. `pas`, `cubos` e `eixo` na região Rotativo são No-slip, relativos ao referencial rotativo (padrão).

**Interface `IF_Rotor`:** padrão (MRF).

## F. Condições iniciais

| Campo | Valor |
|---|---|
| Velocidades | 0 |
| Fração de volume | Agua = 1; Ar = 0 |
| Pressão | 0 (relativa) |
| Turbulência | intensidade 0,05; escala de comprimento 0,05 m |
| Composição da Agua | H2O = 1 |
| Composição do Ar | ar (como no inlet) |

## G. Relatórios e monitores

| Nome | Tipo | Definição |
|---|---|---|
| `Torque_z` | Moment | Eixo [0; 0; 1], origem [0; 0; 0], partes `pas` + `cubos` + `eixo` (as duas regiões) |
| `Potencia_W` | Expression | `abs(${Torque_z})*6.2832` |
| `Po` | Expression | `${Potencia_W}/(999.7*0.6413)` (ρ·N³·d⁵ com N = 1 rps e d = 0,915) |
| `PV_Wm3` | Expression | `${Potencia_W}/12.5` |
| `Holdup` | Volume Average | fração de volume do Ar, nas duas regiões |
| `mdot_ar_sai` | Mass Flow da fase Ar | `superficie` (alvo: 2,408e-3 kg/s) |
| `mdot_agua_sai` | Mass Flow da fase Agua | `superficie` (alvo: 0) |
| `tau_gas_s` | Expression | `${Holdup}*12.5*1.36/2.408e-3` |
| `eps_medio` | Volume Average | Turbulent Dissipation Rate da Agua |
| `kLa_O2_loc` | Volume Average | field function `kLa_O2_h` (abaixo) |
| `kLa_CO2_loc` | Volume Average | field function `kLa_CO2_h` |
| `pabs_fundo` / `pabs_topo` | Point Probe | Absolute Pressure em (0,6; 0,5; 0,35) e em (0,6; 0,5; 4,10) |

**Field functions do kLa local** (Lamont-Scott, kL = 0,4·Sc^−0,5·(εν)^0,25; a = 6α/d). Insira ε e α pelo menu do editor para pegar o nome exato do campo de cada fase:
- `kLa_O2_h` = `3600*0.02621*pow([eps_Agua]*7.0e-7,0.25)*6*[alfa_Ar]/0.005`
- `kLa_CO2_h` = `3600*0.02390*pow([eps_Agua]*7.0e-7,0.25)*6*[alfa_Ar]/0.005`

Crie um Monitor Plot para cada relatório.

## H. Solver e parada

- Usar os URFs padrão do EMP.
- Stopping Criteria:
  - Maximum Steps = 4000;
  - monitores com Asymptotic Criterion em `Po`, `Holdup` e `mdot_ar_sai` (variação < 1% em 300 iterações).
- Rodar em 44 núcleos.

## I. Cenas

Plane Section `Plano_y002`: normal [0; 1; 0], origem [0; 0,02; 0]. Ela passa pelos dois aspersores e ao lado da chicana +x.

| Cena | Campo |
|---|---|
| `Cena_Holdup` | fração de volume do Ar (escala de 0 a 0,02) |
| `Cena_Vel` | vetores de velocidade da Agua |
| `Cena_Eps` | ε da Agua em escala log (1e-3 a 10 W/kg) |

## J. Checagens antes de seguir

| Item | Esperado | Se falhar |
|---|---|---|
| `mdot_agua_sai` | ≈ 0 | revisar Phase Permeable |
| `mdot_ar_sai` | ≈ 2,408e-3 kg/s | ainda não convergiu |
| `Po` | ~5,2 (±20%; com gás cai um pouco) | ajustar a corda das pás |
| `pabs_fundo − pabs_topo` | ~ +40 kPa | o p_abs não inclui a hidrostática; precisamos rever antes do Dissolution |
| `Holdup` | ~0,3% (τ ≈ 20 a 30 s) | ver plumas e o sentido de bombeamento |
| `kLa_O2_loc` | ordem de 5 a 15 h⁻¹ (medido: 9,6) | ver ε e d |
| `kLa_CO2_loc` | ~6 a 7 h⁻¹ | — |

Sobre o `kLa_CO2_loc`: é **esperado** que fique bem acima do medido (1,1 h⁻¹). O kLa local não enxerga a bolha saturada. A diferença entre o local e o efetivo, que vem na Etapa 2, é a "bolha morta", o coração do post.

## Próximas etapas

- **Etapa 2:** congelar o escoamento e ativar o Dissolution:
  - Henry: O2 = 5,18e9 Pa e CO2 = 2,22e8 Pa;
  - Sherwood contínuo por Armenante-Kirwan (α = 0,4, β = 0,75, γ = 0,5, δ = 0);
  - Sherwood disperso por Ranz-Marshall;
  - CO2 inicial a 15% de saturação;
  - transiente de ~1 h com Δt de ~1 s → kLa efetivo de O2 e CO2.
- **Etapa 3:** setups 2 a 4 (aspersor lateral).
- **Etapa 4:** LES.
