# Ficha do caso: CO2 em biorreator industrial de cultura celular (RANS + LES no STAR-CCM+)

## 1. O problema de engenharia

Em biorreatores de cultura celular (CHO, anticorpos monoclonais) o CO2 produzido pelas células
precisa ser retirado pelas bolhas de aeração (stripping). Se não for, o pCO2 sobe, o pH cai e o
crescimento e a produtividade caem.

O que surpreende no scale-up:

| Escala | Efeito de dobrar/triplicar a agitação no kLaCO2 |
|---|---|
| Laboratório (2 a 3 L) | +70% (P/V de 21 para 168 W/m³) |
| Industrial (12 a 15 kL) | +5% |

Causa: o CO2 é cerca de 25 vezes mais solúvel que o O2. A bolha satura de CO2 em poucos segundos.
- No laboratório, a bolha chega à superfície antes de saturar (tempo de residência do gás de ~5 s no 30 L).
- No industrial, o tempo de residência é de ~21 s; a bolha satura (95%) em ~3,5 s, ou seja, nos
  primeiros **~0,6 m** de subida. Daí para cima ela é uma "bolha morta" para o CO2: ainda entrega O2,
  mas não retira mais CO2. Agitar mais só dispersa bolhas mortas.

Solução patenteada pela Boehringer (US 12,371,651 B2, jul/2025): um segundo aspersor (lateral) acima do
primeiro, a uma distância η ≥ 0,4 m. Ele injeta bolhas "frescas" na metade de cima do tanque. O resultado
é o controle independente de CO2 e O2.

Fontes:
- Nickel et al. 2024, *Front. Chem. Eng.* 6:1470991 (TUHH + Boehringer, CC BY). Dados brutos sob pedido aos autores.
- Patente US 12,371,651 B2 (Schulz & Wucherpfennig, Boehringer Ingelheim).

## 2. Reator de validação: 15 kL industrial (acrílico, TUHH/Boehringer)

| Item | Valor | Fonte |
|---|---|---|
| Volume de operação | 12,5 m³ | Frontiers, patente Tab. 1 |
| Diâmetro D | 2,0 m | Frontiers Tab. 1 |
| Altura de líquido | ~4,0 m (12,5/π·1²; ajustar ao fundo abaulado) | calculado |
| Chicanas | 4 | Frontiers |
| Impelidores | 3 × elephant ear (EE), d = 0,915 m, acionamento magnético pelo fundo | Frontiers |
| Posição | inferior a h = d do fundo; espaçamento entre EE = d → ~0,92 / 1,83 / 2,75 m | Frontiers |
| Po | 5,2 (conferir se é do conjunto ou por impelidor) | Frontiers |
| Aspersor de fundo | tubo aberto, 31 furos de 2 mm, abaixo do impelidor inferior, dentro do raio do impelidor | patente Ex. 2 |
| Aspersor lateral | tubo preso a uma chicana, a meia altura (~2 m); 15 furos de 3 mm | patente Ex. 2 |
| Aspersor lateral tipo A / B | 10 furos de 3 mm / 32 furos de 5 mm | patente Ex. 4 |
| Fluido | NaCl 0,9% a 37 °C, reator adiabático | ambos |
| Gás | ar comprimido (21% O2, 0,04% CO2) | ambos |
| Henry a 37 °C | H_O2 = 93 947; H_CO2 = 4 028 Pa·m³/mol | Frontiers |
| c*O2 | 9,34e-3 kg/m³; c*O2 = −6,0·cCO2 + 9,3e-3 | Frontiers eq. 5 |

### Matriz de operação (patente Tab. 1, n = 60 rpm, 37 °C)

| Setup | q_sub (L/min) | q_side (L/min) | q_total | kLaO2 (h⁻¹) | kLaCO2 (h⁻¹) |
|---|---|---|---|---|---|
| 1 | 120 | 0 | 120 | ~9,6 | ~1,11 |
| 2 | 100 | 20 | 120 | ~7,8 (−18%) | ~1,03 (−8%) |
| 3 | 120 | 20 | 140 | ~9,8 (+2%) | ~1,19 (+7%) |
| 4 | 120 | 60 | 180 | ~10,3 (+8%) | ~1,37 (+23%) |
| 4B (tipo B) | 120 | 60 | 180 | ~10,9 (+14%) | ~1,44 (+30%) |

Os valores absolutos foram lidos dos gráficos (Figs. 10, 11 e 13 da patente), com incerteza de ~±0,05 h⁻¹.
q = 120 L/min corresponde a uG = 0,64 mm/s, o mesmo uG do Frontiers.

Modelo de vazão modificada (patente): q_mod = q_sub + C·q_side, com C_O2 = 0,15 e C_CO2 = 0,6.

Mapas kLa(n, q) para 30 a 47 rpm: patente Figs. 14 e 15.
- Somente com o aspersor de fundo, o kLaCO2 depende quase só da vazão (por exemplo, ~1,0 h⁻¹ a 120 L/min).
- O kLaO2 depende da rotação e da vazão.

### Outros alvos de validação

- Tempo de residência do gás de 21 s no 12 kL (método degrau O2→N2, funil coletor) e de 5 s no 30 L (patente Fig. 20).
- Velocidade média de subida das bolhas de ~0,17 m/s, num percurso de 3,6 m.
- Altura de saturação de CO2 na bolha de ~0,6 m (estimativa da patente com d = 5 mm).
- Constantes de Van't Riet, kLa = K1 (P/V)^K2 uG^K3, do Frontiers:

| Gás | Reator | K1 | K2 | K3 |
|---|---|---|---|---|
| O2 | 3 L EE | 1,810 | 0,408 | 0,600 |
| O2 | 3 L RT+PB | 1,607 | 0,595 | 0,702 |
| O2 | 15 kL EE | 6,916 | 0,194 | 0,829 |
| CO2 | 3 L EE | 2,140 | 0,302 | 0,710 |
| CO2 | 3 L RT+PB | 2,238 | 0,399 | 0,704 |
| CO2 | 15 kL EE | 2,058 | 0,030 | 0,808 |

(K2 de CO2 em 15 kL ≈ 0: agitação não ajuda. Este é o número central da história.)

## 3. Caso de contraste (e de aquecimento): 3 L laboratório

D = 0,130 m, V = 2,8 L, 3 chicanas, Rushton + pitched blade com d = 0,054 m, Po = 5,5, espaçamento RT–PB = 1,65d.
A geometria é padrão e fácil de desenhar. A malha é pequena e as rodadas levam minutos. Com uG = 0,64 mm/s:
- kLaO2 vai de 5,4 a 16,7 h⁻¹;
- kLaCO2 vai de 4,4 a 9,5 h⁻¹;
- nos dois casos, com P/V de 10,3 a 82,2 W/m³.

## 4. Estratégia de modelagem no STAR-CCM+ 2612

### Fase 0: aquecimento no 3 L (RANS)
Serve para aprender e travar o setup Euler–Euler e a transferência de massa num caso barato.

### Fase 1: hidrodinâmica monofásica no 15 kL (RANS, MRF)
- Conferir o torque, e portanto o Po, contra 5,2. Isso calibra a geometria aproximada do elephant ear, que não é pública.

### Fase 2: Euler–Euler ar/água (RANS)
- Fases: água (contínua) e ar (dispersa).
- Forças interfaciais: arrasto de Tomiyama, sustentação, dispersão turbulenta e massa virtual.
- Turbulência: k-ε (ou SST) na fase contínua, com turbulência induzida por bolhas.
- Diâmetro de bolha: começar com d fixo de 4 a 5 mm; depois passar ao S-Gamma (quebra e coalescência).
- Rotação: MRF no estacionário; rigid body motion no transiente.
- Topo: saída só de gás (degassing). Conferir se o 2612 tem esse tipo de contorno; senão, usar headspace com pressure outlet.
- Saídas: holdup, tempo de residência do gás (traçador na fase gás) para comparar com 21 s, e campo de ε.

### Fase 3: transferência de massa O2/CO2/N2
- Espécies na fase gás e espécies dissolvidas no líquido, com Henry a 37 °C.
- kL por penetração de Higbie ou eddy cell (Lamont–Scott).
- Para reproduzir o método dinâmico do experimento:
  - congelar o escoamento e resolver só as espécies;
  - CO2 inicial a 15% e stripping com ar;
  - kLaCO2 ≈ 1,1 h⁻¹, ou seja, constante de tempo de ~1 h, inviável com escoamento acoplado.
- Calcular o kLa dos setups 1 a 4. O que mais importa é reproduzir o efeito relativo do aspersor lateral (CO2 +23% e O2 +8%).
- Visual-chave: fração de CO2 dentro das bolhas, mostrando onde elas saturam ("bolhas mortas").

### Fase 4: LES (transiente, rigid body motion)
- Modelo de subescala WALE; malha de 15 a 25 M células.
- Passo de tempo de ~1° de rotação (2,8 ms a 60 rpm); 20 a 30 rotações para estatística, ou seja, ~10 mil passos.
- Objetivos:
  - distribuição de ε, que o RANS costuma subestimar (estudo TU Delft 2025);
  - estruturas da pluma do aspersor lateral;
  - vídeo.
- Rodar os setups 1 e 4 (sem e com aeração lateral).

## 5. Lacunas de dados

1. Geometria do elephant ear (número de pás, ângulo, sentido de bombeamento): aproximar e calibrar pelo Po.
2. Largura das chicanas e forma do fundo: adotar o padrão D/10 e torisférico.
3. Comprimento e orientação dos tubos aspersores, e direção dos furos.
4. Se o Po = 5,2 é do conjunto dos três EE ou por impelidor (muda o P/V em 3×).
5. Distribuição de tamanho de bolhas: não medida; a patente assume 5 mm.
6. Observação: as Figs. 2 a 4 da patente citam Rushton/pitched blade para o 12 kL, enquanto o Frontiers usa 3× EE
   no 15 kL. Seguimos o Frontiers para a geometria e a Tab. 1 da patente para a operação.

Desgaseificação: o 2612 tem contorno Phase Permeable (tutorial "Aeration Tank Degassing"): a superfície vira saída só para o gás.

Opcional: pedir os dados brutos aos autores do Frontiers (o artigo os oferece).

## 6. História do post

Ideia de título (sem pontos nem travessões): **O scale-up que não escala**

1. No laboratório, mais agitação significa mais remoção de CO2. No tanque de 15 mil litros, quase nada (+5%).
2. A simulação mostra por quê: a bolha satura de CO2 nos primeiros ~60 cm e sobe mais ~3 m "morta".
3. Um segundo ponto de aeração a meia altura dá +23% na remoção de CO2, mexendo pouco no O2.
4. RANS dá a resposta de engenharia em horas; LES mostra a turbulência que o RANS suaviza.
5. Mensagem implícita: dá para testar essa mudança no computador antes de furar um tanque de aço inox validado GMP.

## 7. Geometria adotada no CAD (15 kL, z para cima, origem no ponto mais baixo do fundo)

Decisão: pular o 3 L e o monofásico e ir direto ao Euler–Euler no 15 kL. A conferência do Po sai do torque
de uma inicialização só com líquido, no próprio caso bifásico.

| Peça | Dimensões |
|---|---|
| Fundo | calota esférica com R = 1,8167 m, centro em (0, 1,8167), profundidade 0,30 m |
| Costado | r = 1,0 m, de z = 0,30 a z = 4,124 m (superfície livre); volume total de 12,50 m³ |
| Chicanas (4×, a 0/90/180/270°) | r de 0,80 a 1,0 m, espessura 0,02 m, z de 0,30 a 4,124 m |
| Eixo (acionado pelo fundo) | r = 0,05 m, z de 0 a 2,80 m |
| Cubos (3×) | r = 0,10 m, altura 0,24 m, centrados em z = 0,915 / 1,830 / 2,745 m |
| Pás "elephant ear" aproximadas | 3 por impelidor, placa plana de r = 0,07 a 0,4575 m, corda 0,30 m, espessura 0,02 m, inclinação de 45° |
| Aspersor de fundo (caixa) | x de 0,08 a 0,40, y de −0,0125 a 0,0125, z de 0,3375 a 0,3625; face de cima = inlet_sub (8,0e-3 m²) |
| Aspersor lateral (caixa, encostado na chicana +x) | x de 0,70 a 0,98, y de 0,020 a 0,045 (10 mm de folga da chicana), z de 2,1225 a 2,1475 (meio volume); face de cima = inlet_side (7e-3 m²) |
| Região rotativa | cilindro com r = 0,60 m, z de 0,70 a 2,96 m |

Números de operação:
- entradas com fração de gás 0,5 e ar a 1,36 kg/m³: inlet_sub a 0,443 m/s (120 L/min normais = 2,408e-3 kg/s); inlet_side a 0,253 m/s (60 L/min);
- velocidade de ponta das pás a 60 rpm: 2,87 m/s.

Po: no 3 L, o valor de 5,5 para RT+PB só faz sentido como soma dos dois impelidores. Então o 5,2 do 15 kL é provavelmente a soma dos três EE (~1,7 cada).
- Com isso, P/V a 60 rpm ≈ 267 W/m³.
- Na faixa de 30 a 47 rpm, P/V vai de 33 a 128 W/m³.

Henry adimensional a 37 °C (c_gás/c_líq): O2 = 36,4; CO2 = 1,56. O N2 é tratado como inerte (não dissolve no modelo).

## 8. Física de transferência de massa no STAR 2612 (Dissolution)

O que diz a documentação:
- **Equilíbrio na interface:** X*_gás = K0·X*_líq, em **frações molares** (eq. 2469).
- **Henry:** K0 = H0/p_abs (eq. 2471), com H0 em Pa na base de fração molar. O valor padrão de 4,2e9 Pa é para O2 em água a ~25 °C.
- **Taxa (dois filmes):**
  - lado líquido: ṁ_l = k_l·a·ρ_l·(Y*_l − Y_l);
  - lado gás: ṁ_g = k_g·a·ρ_g·(Y*_g − Y_g).
  - k_l e k_g vêm de Sherwood; a é a densidade de área interfacial.
- **Sherwood:** dois métodos, Ranz-Marshall ou Armenante-Kirwan. No Armenante-Kirwan, α, β, γ e δ são editáveis.

Valores a 37 °C (convertidos do Frontiers usando c_água = 55 138 mol/m³):

| Espécie | H0 (Pa, base fração molar) | K0 a 1 atm | Sc no líquido (D) |
|---|---|---|---|
| O2 | 5,18e9 | 51 100 | 232 (D = 3,0e-9 m²/s) |
| CO2 | 2,22e8 | 2 190 | 279 (D = 2,5e-9 m²/s) |

O K0 cai ~30% no fundo do tanque (p_abs ≈ 1,41 bar). O STAR faz essa correção sozinho, desde que a gravidade e a pressão de referência estejam corretas.

### Escolha do Sherwood do lado líquido

Ranz-Marshall é uma correlação de esfera rígida. Para d = 5 mm e deslizamento de 0,2 m/s, dá kL ≈ 0,8e-4 m/s.
Higbie e Lamont-Scott (interface móvel, a prática em tanque agitado) dão 3,5 a 5e-4 m/s, ou seja, ~4,5× mais.
- **Decisão:** usar Armenante-Kirwan configurado como eddy cell (Lamont-Scott).
  - Lamont-Scott: kL = 0,4·Sc^-0,5·(εν)^0,25, o que equivale a Sh = 0,4·Re_t^0,75·Sc^0,5, com Re_t = ε^(1/3)·d^(4/3)/ν.
  - Parâmetros: α = 0,4, β = 0,75, γ = 0,5 e δ = 0.
  - Confirmado pela eq. 2733: Sh = 2 + α·Re_T^β·Sc^γ·(Δρ/ρ)^δ, com Re_T = ε^(1/3)·L^(4/3)/ν. O termo "2 +" é desprezível (Sh ~ 900).
- **Lado gás:** Ranz-Marshall, porque a resistência do lado gás é desprezível.

### Componentes
- **Líquido (Multi-Component Liquid):** H2O, O2 e CO2. Nas espécies dissolvidas, copiar a densidade e a viscosidade da água e manter só a massa molar, para evitar artefatos de propriedades de O2 e CO2 em estado líquido puro.
- **Gás (Multi-Component Gas):** O2, N2 e CO2, como gás ideal.
- **Transferidos (Phase 0 Components):** O2 e CO2; o N2 fica inerte.
- **Energia:** sem modelo de energia (isotérmico a 37 °C).
