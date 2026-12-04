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
| Flamelet Table XY Plots | Gráficos de qualquer variável tabelada (temperatura, **densidade**, cp, viscosidade, condutividade, termo fonte de c) contra Z, c etc. | **Teste da tabela:** a densidade em Z = 0 deve dar ~1 181 kg/m³ (O2 a 85 K e 60 bar pelo SRK). Se der ~87 kg/m³ (gás ideal), a tabela não está usando gás real |
| Coherent Flame Model / TFC | Modelos de chama pré-misturada | Não se aplicam (chama difusiva) |

Números do caso: Z estequiométrico do H2/O2 = 1/(1 + 8) = **0,111**; com 100 g/s de O2 e 70 g/s de H2, **O/F = 1,43** (muito rico) e Z global = **0,41**.

## Falta (próximos lotes)
1. Teoria das equações cúbicas no STAR: regras de mistura, parâmetro de interação binária, volume translation.
2. Viscosidade e condutividade a alta pressão (Chung ou equivalente) para mistura real.
3. Página nova do 2612: **Real Gas compatibility with FGM** (a tabela é gerada com gás real? a densidade vem da tabela ou da equação de estado?).
4. Table Dimensions Reference e Fluid Streams Reference.
5. Teoria do FGM (integração com PDF presumida, normalização da entalpia).
