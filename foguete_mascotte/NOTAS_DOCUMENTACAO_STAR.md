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

## Falta (próximos lotes)
1. Teoria das equações cúbicas no STAR: regras de mistura, parâmetro de interação binária, volume translation.
2. Viscosidade e condutividade a alta pressão (Chung ou equivalente) para mistura real.
3. FGM: geração da tabela com gás real (novidade do 2612) e limitações.
