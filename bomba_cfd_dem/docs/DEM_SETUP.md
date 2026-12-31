# Etapa 3: receita de setup do DEM na bomba (rascunho)

Este roteiro monta o caso com areia a partir dos PDFs de setup do STAR-CCM+ 21.02
(DEM Workflow, DEM Particles Reference, DEM Particles Model Reference, Spherical
Particles Model Reference e Creating Individually Composed Particle Shapes). A teoria
e as decisões de modelagem estão em `DEM_TEORIA.md`.

Os itens marcados **[falta PDF]** dependem de páginas que ainda não foram lidas.

## Lições aprendidas no STAR 2612 (leia antes de mexer no injetor ou no acoplamento)

1. **Com Two-Way Coupling, o Lagrangiano roda em todas as iterações internas** (padrão
   *Recommended*): volta ao início do passo e re-avança os grãos a cada iteração. Com o
   Random Injector, os grãos novos podem cair em lugares diferentes a cada iteração, e
   as fontes mudam o tempo todo: a água não converge, e o H oscila de −25 a 80 m.
   **Correção: Implicit Unsteady (Lagrangiano) > Update Frequency = Once per Time-Step.**
2. **O alvo do Parcel Count é reavaliado sempre que o Lagrangiano roda.** Com Once per
   Time-Step, `${n_parcelsReport} + N` injeta N por passo e continua certo depois que
   a areia começa a sair. O modo *Timestep* da Injection Time Rate **não** muda isso.
3. **Volume Fraction Limit enche uma vez e para:** não serve para alimentação contínua.
4. **Injected Volume Correction = On** é para o enchimento inicial (grãos postos antes
   da água). Na injeção contínua, deixe **Off**.
5. **`$TimeStep` é o Δt (s), não o número do passo.** Para contar passos, use
   `floor(($Time - t0)/$TimeStep + 0.5)`. Condições com `$Iteration` dentro do
   injetor não funcionaram.
6. **Cell Cluster** (o *two-grid* do manual) fica em Solvers > Lagrangian Multiphase >
   Two-Way Coupling > Volume Source Smoothing Method. Só ajuda onde a célula é menor que
   o grão; na Succao (~5 mm) não fez diferença. Mantido em 4 mm para o rotor e a voluta.
7. **Diagnóstico rápido:** desligar o Two-Way Coupling separa "problema do acoplamento"
   de "problema do escoamento". Mudar o acoplamento no meio da rodada dá um tranco de
   alguns passos; julgue só depois dele, com zoom (H de 0 a 15 m, Mz de −20 a −5 N·m).
8. **Clear Solution** zera o tempo e o histórico (a opção History é forçada). Para
   experimentos, reabra o arquivo base sem salvar, em vez de limpar.
9. **Um passo de tranco é normal** ao ligar a injeção (~6 passos, H até ±200 m). Depois
   o H volta a ~7,3 a 7,9 m e o Mz a ~−11,3 N·m (E6).

## 0. Ponto de partida

O caso parte do arquivo `bomba_agua_RBM_M1_10voltas.sim`, que guarda a água já periódica
após 10 voltas. Salve uma cópia com outro nome (`bomba_areia_M1_base.sim`) antes de
mexer.

Esse arquivo já atende aos pré-requisitos do DEM:
- o tempo é **Implicit Unsteady**, como o DEM exige (aceita também PISO);
- o escoamento é Segregated;
- o material do contínuo é um líquido, e o DEM aceita qualquer material menos sólido.

## 1. Modelos no contínuo

Em Physics > Models, ligue nesta ordem:
1. **Lagrangian Multiphase** (Optional Models);
2. **Discrete Element Model (DEM)** (Optional Models). O *Multiphase Interaction* entra
   sozinho;
3. **DEM Boundary Forces**. Este modelo registra a força que as partículas fazem nas
   paredes. **Sem ele não há "torque das partículas" separado do torque do fluido**,
   que é o item 2 de "O que medir" na proposta.

Não use *Meshfree DEM*: ele serve para casos sem fluido, sem malha de volume.

## 2. Fase de areia

1. Em Lagrangian Multiphase > Lagrangian Phases, clique com o direito e escolha
   **New > Free-stream Phase**. Renomeie para `areia`.
2. Em areia > Models > Select Models:
   - *Particle Type*: **DEM Particles**;
   - *Particle Shape*: **Spherical Particles** (caso base);
   - material **Solid**, equação de estado **Constant Density**.
3. Propriedades do material: densidade **2650** kg/m³, módulo de Young **1e8** Pa e
   Poisson **0.25**. No STAR, digite com ponto.
4. O diâmetro (**0.001** m) é definido no injetor: Conditions > Particle Size
   Specification = Constant e Values > Particle Diameter (seção 4).

### Tipos de partícula disponíveis e uso na bomba

| Tipo | Uso |
|---|---|
| Spherical | caso base e varreduras de Cv |
| **Coarse Grain** | uma esfera maior representa várias partículas reais. **Útil para d = 0,5 mm** (~6e6 partículas com o volume real de 7,94 L). |
| Composite | caso de forma (grão anguloso, rígido) |
| Clumps / Parallel Bonds | não: o grão não quebra |
| Cylindrical / Capsule / Polyhedral / Fibers | não |

### Acoplamento com a água (Two-Way Coupling)
Em areia > Models, ligue **Two-Way Coupling**.
- **Sem ele:** a água empurra a areia, mas não "sente" a areia. Com 5% em volume e
  densidade 2,65, a areia é ~12% da massa da mistura; ignorar a reação seria um erro
  grosseiro.
- **Com ele:** aparecem as fontes de momento no fluido, a field function **Void
  Fraction** (fração de vazio) e o *Two-Way Coupling Solver*.
- **[falta PDF]**: two-grid.

### Forças no grão (areia > Models > Optional Particle Forces)
Dois números de referência para escolher as forças (`d` = 1 mm em água):
- **Re da partícula:** ~150, com escorregamento de ~0,15 m/s. Não é regime de Stokes.
- **Tempo de resposta do grão:** τ_p ≈ 0,026 s, cerca de **3,8× o intervalo entre pás**
  (6,9 ms). O grão **não acompanha** a água dentro do rotor: Stokes ~4. Ele corta as
  linhas de corrente e bate nas pás. Isso é exatamente o que gera desgaste, e vale contar
  no post.

| Força | Escolha | Por quê |
|---|---|---|
| **Drag Force** | método **Di Felice** | para escoamento particulado mais denso; corrige o arrasto pela fração de vazio local. Exige Two-Way Coupling, que já está ligado. Com 5% de média, haverá regiões mais concentradas (voluta e câmaras). |
| Drag, alternativas | Schiller-Naumann (padrão Lagrangiano, ignora a vizinhança); Gidaspow / EMMS (leito fluidizado); Haider-Levenspiel (**caso de forma**, grão não esférico); Clift (cilindros) | |
| **Shear Lift Force** | método **Sommerfeld** | sustentação por gradiente de velocidade, forte junto às pás e às paredes, e muda onde o grão bate. Saffman vale só para Re baixo; com Re ~150, Sommerfeld. |
| **Spin Lift Force** | método **Sommerfeld** | efeito Magnus: os grãos giram depois de cada contato com parede. Barato de ligar. |
| **Drag Torque** | método **Sommerfeld** | freia a rotação do grão na água. **Obrigatório se o Spin Lift estiver ligado**: sem ele, o grão gira sem perder rotação e o efeito Magnus fica superestimado. |
| **Pressure Gradient Force** | **ligar, se aparecer** (ver abaixo) | |
| **Virtual Mass Force** | **ligar, se aparecer**, coeficiente 0.5 (esfera) | |

#### Atenção: gradiente de pressão e massa virtual
Os manuais dos dois modelos dizem "Requires: **Material Particles**", e não DEM
Particles. A *Particle Equations of Motion*, porém, escreve as duas forças "para
partícula material **ou DEM**".

**Confirmado no STAR 2612:** com DEM Particles, a lista de modelos da fase mostra
**Pressure Gradient Force** e **Virtual Mass** como disponíveis. Os dois ficam ligados.

**Histórico:** no tutorial de leito fluidizado (*Defining the Coarse Grain
Particles*), ao escolher DEM Particles, aparece **"Pressure Gradient Force (selected
automatically)"**. Ou seja, para DEM o gradiente de pressão **vem ligado sozinho** e o
empuxo está garantido. Confira só que ele aparece em areia > Models e não o desligue.
A massa virtual continua a confirmar.

O mesmo tutorial usa **E = 100 MPa** (1e8 Pa) para o catalisador, o mesmo valor reduzido
que escolhemos para a areia.

**Conferir no STAR:** se as duas aparecem em areia > Models > Optional
Particle Forces.

**Por que importa tanto:**
- **Empuxo.** A gravidade do STAR é só **m_p·g**. Sem o gradiente de pressão, o grão
  pesa como se estivesse no ar (2650 kg/m³ em vez de 2650 − 998). Ele afunda a
  **0,21 m/s em vez de 0,155 m/s**, cerca de +35%.
- **No rotor.** A água acelera ~ω²r ≈ **1600 m/s²** (164 g) na direção radial. A força
  de gradiente de pressão dá ao grão ρ_f/ρ_p = 0,38 disso, **~600 m/s²**. O arrasto, com
  1 m/s de escorregamento, dá só ~40 m/s². Ou seja, no rotor o gradiente de pressão
  **domina** o arrasto.
- Sem essa força, o grão é jogado para fora com força demais e o desgaste nas pontas
  das pás e na voluta sai superestimado.

**Se não aparecerem para DEM:**
- crie uma **User-Defined Body Force** (por unidade de volume) com a field function
  `-grad($Pressure)`;
- confira antes o que é `$Pressure` com gravidade ligada. Se o STAR subtrai a parcela
  hidrostática, some `998.2*[0,-9.81,0]` para recuperar o empuxo;
- a massa virtual fica de fora: ela é ~0,19 m_p de massa extra, um erro menor que o do
  gradiente de pressão.

**Teste barato que tira a dúvida:** solte 1 grão em água parada, numa caixa com
gravidade e 1 s de tempo físico. A velocidade terminal tem que ser **~0,155 m/s**. Se
der ~0,21 m/s, falta o empuxo.

**Referencial:** a *Particle Equations of Motion* tem a força de corpo de referencial
girante (centrífuga + Coriolis). Ela vale só para MRF. Com rotor em RBM, o grão é
calculado no referencial absoluto, e essa força não entra.

Os modelos de lift exigem Drag Force ligado e só valem para esferas ou grãos quase
esféricos. No caso de forma, use Haider-Levenspiel e reavalie os lifts.

**Calibração:** o arrasto aceita Field Function, por exemplo
`0.5*$ParticleGidaspowDragCoefficient`. Serve para testes de sensibilidade sem trocar de
modelo.

## 3. Interações (Phase Interactions)

O STAR exige uma interação para cada par, inclusive a fase com ela mesma e a fase com
cada tipo de contorno. São dois caminhos.

**Pares individuais:** em Models > Multiphase Interaction > Phase Interactions, use
**New > Particle > Particle** e depois **New > Particle > Wall**. Esses são os nomes do
menu no tutorial; "Particle" é a fase. Renomeie as interações para `areia-areia` e
`areia-parede`.

**Por modelo (template):** use **New > DEM Particle-Particle Interaction** e
**New > DEM Particle-Boundary Interaction**. Os pares entram como filhos em Phase Pairs.
Com uma só fase, os dois caminhos dão o mesmo resultado. O template é mais prático
quando houver várias fases (varredura de tamanho na mesma rodada).

Em cada interação, abra Models > Select Models e marque:
- *Phase Interaction Topology*: **DEM Phase Interaction**;
- *DEM Contact Model*: **Hertz Mindlin**;
- **Rolling Resistance**, com método Constant Torque e μr = 0.01. Ele vem **marcado
  sozinho**; o tutorial o desmarca, nós o mantemos;
- a erosão **não** fica na interação. Ela entra como modelo da fase e é configurada em
  cada parede (seção 5b).

Cada interação tem o nó **Phase Pairs**. É nele que se acrescentam pares que usam o
mesmo modelo (New > areia > [parede]). Field functions úteis da interação:
- **Contact Normal Overlap**: confirma o overlap estimado;
- Contact Elastic Force e Contact Damping Force;
- Contact Area.

Os campos ficam em [interação] > Models > **Hertz Mindlin**:
- **Static Friction Coefficient**;
- **Rolling Friction Coefficient**. Ligue antes o modelo Rolling Resistance, que aparece
  como Optional Model do Hertz Mindlin, com o método Constant Torque;
- **Normal Restitution Coefficient**;
- **Tangential Restitution Coefficient**.

Não usar: Linear Spring, Walton-Braun e Constant Rate Damage (este último é para clumps
que quebram).

Valores (Tang et al. 2021):

| Interação | Restituição normal / tangencial | Atrito estático | Rolamento |
|---|---|---|---|
| areia-areia | 0.5 / 0.5 | 0.3 | 0.01 |
| areia-parede | 0.7 / 0.7 | 0.15 | 0.01 |

## 4. Injetor

Para criar: Injectors > New. Em seguida defina:
- **Lagrangian Phase** = areia;
- **Type**;
- **Inputs**, as parts que geram os pontos de injeção;
- **Conditions** e **Values**.

Deixe *Retain Injected Parcels* desligado, a não ser que queira pós-processar a injeção.

### Qual tipo usar

| Tipo | Na bomba |
|---|---|
| **Random Injector** (DEM) | **escolhido**: pontos aleatórios dentro de um volume; o número de partículas é controlado pela *Particle Packing Specification* |
| Surface Injector | injeta nos centroides das faces de uma superfície, como o inlet. **Não serve aqui**: entram 219 grãos por passo, e cada grão anda só 0,21 mm por passo (menos que o diâmetro). Os grãos nasceriam sobrepostos ao anterior, no mesmo centroide. |
| Lattice Injector (DEM) | malha regular de pontos, boa para encher um volume parado de uma vez. Não serve para alimentação contínua. |
| Table Injector | posições e tempos lidos de tabela. Não é necessário. |
| Part / Point / Cone / Nozzle / Parcel Transfer | não |

### Contas para a alimentação (Cv = 5%, d = 1 mm)
A sucção é um tubo de Ø115 mm. Com 18.954 kg/s de água, a velocidade média é
**u = 1.83 m/s**.

| Grandeza | Valor |
|---|---|
| vazão de areia | **2.65 kg/s** (Q_areia = 1.0e-3 m³/s) |
| grãos por segundo | 1.9e6 (219 por passo, ~79 mil por volta) |
| deslocamento do grão por passo (1,15e-4 s) | 0.21 mm |
| trânsito do injetor até o olho (~200 mm) | 0.11 s, ou seja, ~2,6 voltas |

### Ideia: uma "fatia" que se repõe
O injetor fica numa fatia cilíndrica do tubo de sucção, logo depois da entrada. Com uma
fatia de **10 mm** de espessura:
- volume da fatia: 1.04e-4 m³;
- 5% desse volume em grãos de 1 mm dá **~9.900 partículas**;
- a água atravessa a fatia em 5.5 ms, cerca de **48 passos**.

Logo, manter a fatia com 5% de areia dá a mesma vazão de 2.65 kg/s, sem sobreposição.

O *Random Injector* faz exatamente isso com o método **Volume Fraction Limit**:
- ele injeta grãos sorteados na região do injetor até a fração de volume de partículas
  atingir o limite;
- se não há espaço, ele para;
- à medida que a água leva os grãos embora, a fatia se esvazia e ele repõe.

**Isso precisa ser confirmado no primeiro teste:** o manual não diz com todas as letras
se a fração é recontada a cada passo. Confira com o relatório de vazão de areia na saída.

### ⚠ Resultado do teste (STAR 2612): Volume Fraction Limit **não repõe**
No primeiro teste, os 11.475 grãos tinham todos a mesma idade (Residence Time
Min = Max = 8 passos) e `n_parcels` ficou constante. O Volume Fraction Limit **enche a
região uma vez e para**; é o enchimento inicial de leito fluidizado.

**Configuração que funcionou: Parcel Count como controlador**
- Particle Packing Specification = **Parcel Count**;
- Number of Parcels = **`${n_parcelsReport} + 21.9`**. O injetor tenta manter no
  domínio o número de grãos do alvo. Como o alvo é "os que existem + 21,9", ele injeta
  ~22 grãos por **iteração**. Com **10 iterações internas por passo**, isso dá **219 por
  passo = 2,65 kg/s**, e continua certo depois que a areia começa a sair pela descarga;
- Number of Seeds = 2000, Injection Cycle Limit = 5;
- com `+ 219`, o resultado foi 10× maior, porque o alvo é reavaliado a cada iteração.
  **Se o número de iterações por passo mudar, mude o 21.9 junto** (219 / N_iter);
- conferido: 16.900 grãos em 0,0088 s, ou seja, **220 por passo, 2,66 kg/s**. Os mais
  velhos ficam na frente, do lado do rotor.

**Clear Solution:** para limpar só a areia, marque apenas Lagrangian (Fields
desmarcado). O tempo volta a zero, mas o campo da água fica. Como 0,4552 s = 11 voltas,
o ângulo do rotor praticamente não muda.

A tabela abaixo é a configuração original, com Volume Fraction Limit. Ela vale só como
referência; use a correção acima.

### Configuração do injetor (Injectors > New)

| Onde | Propriedade | Valor |
|---|---|---|
| injetor | Lagrangian Phase | areia |
| injetor | Type | **Random Injector** |
| injetor | Inputs | a fatia: um cilindro Ø115 × 10 mm no tubo de sucção, colado à entrada (ver abaixo) |
| Conditions | Particle Packing Specification | **Volume Fraction Limit** |
| Values | Volume Fraction Limit | **0.05** (padrão 0.1) |
| Values | Number of Seeds | **5000**. A regra do manual (os grãos que enchem 10% da região) daria 0.1 × 1.04e-4 / 5.24e-10 ≈ 19.800, mais que os ~9.900 da meta de 5%. Com 5000 por tentativa, o limite é atingido em 2 a 3 tentativas, sem passar do alvo. |
| Values | Injection Cycle Limit | padrão |
| Conditions | Flow Rate Specification | **Dynamic** (a vazão sai da fração de volume; só existe no Random Injector) |
| Conditions | Particle Size Specification | Constant, Particle Diameter **0.001** m |
| Conditions | Velocity Specification | Components, **(0, 0, −1.83)** m/s, Absolute. A sucção escoa em −z; o grão já nasce com a velocidade da água. |
| Conditions | Injection Time Rate Specification | **Substep**: espalha a injeção ao longo dos subpassos do DEM, em vez de soltar milhares de grãos de uma vez |
| Conditions | Injection Volume Correction Specification | **On**: a fração de volume do fluido desconta o volume dos grãos (1 − α_areia). Sem isso há instabilidade no início. |
| Conditions | Angular Velocity / Orientation | padrão (esfera) |

**Inputs.** Confirmado no STAR 2612: o Random Injector aceita uma Shape Part
(Cylinder) como Inputs. O injetor precisa de uma part de volume. Crie em Geometry > Parts >
**New Shape Part > Cylinder**:
- eixo z;
- raio de ~55 mm, um pouco menor que os 57,5 mm do tubo, para os grãos não nascerem
  colados à parede;
- comprimento de 10 mm, logo abaixo do plano de entrada.

Se o STAR só aceitar região em *Inputs*, a alternativa é separar essa fatia como região
na malha. A outra opção (Parcel Count) mantém um número total de grãos no domínio
inteiro e não serve para alimentação contínua.

**Plano B: Part Injector numa grade de pontos.** Vale se o Random Injector não aceitar a
fatia. Segue o tutorial *Creating an Injector*:
1. em Derived Parts > New Part > Probe > **Presentation Grid**, crie um plano z = const
   logo abaixo da entrada, com ~**50 × 50** pontos sobre um quadrado de 115 mm;
2. crie o injetor com Type **Part Injector**. Em Inputs, marque a grade, que fica em
   Derived Parts;
3. Conditions: Flow Rate Distribution **Per Injector Point** e Flow Rate Specification
   **Mass Flow Rate**. Para o STAR repartir entre os pontos, a outra opção é Particle Flow
   Rate por ponto, 1.9e6 / N_pontos dentro do tubo;
4. Velocity (0, 0, −1.83) m/s e diâmetro 0.001 m.

Conta de sobreposição: com ~2000 pontos dentro do círculo, cada ponto solta ~0,11 grão
por passo. Um grão leva ~5 passos para andar o próprio diâmetro, o que dá ~0,5 grão
"no caminho" por ponto. É aceitável, mas pior que o Random Injector. Use Injection
Time Rate **Substep**.

Ainda falta confirmar se os pontos da grade fora do tubo (nos cantos do quadrado) são
descartados. Confira o número de pontos ativos no primeiro passo.

O tutorial mostra também que *Inputs* aceita Derived Parts. É provável que o Random
Injector aceite uma part de volume da mesma forma.

**Coarse Grain** (para d = 0,5 mm), seguindo os tutoriais *Defining / Injecting the
Coarse Grain Particles*:
1. em areia > Models, escolha Particle Shape **Parcel Contact Coarse Grain**. Cada
   esfera simulada é um "parcel" que representa vários grãos iguais. As forças do fluido
   são calculadas para 1 grão real e multiplicadas;
2. no injetor, o valor **Particle Count** é o número de grãos por parcel, porque o
   Random Injector só aceita o método Constant;
3. o **Particle Diameter** é o diâmetro do **grão real**. O tutorial define os dois
   tamanhos por parâmetros (`${Particle Diameter}`, `${Parcel Count}`);
4. para areia de 0,5 mm em parcels de 1 mm: (1 / 0,5)³ = **8 grãos por parcel**.
   Assim o número de partículas simuladas é o mesmo do caso de 1 mm.

**Cuidado:** o desgaste por impacto escala com a massa que bate. Confira, na primeira
rodada com coarse grain, se a taxa de erosão por massa de areia fica coerente com o caso
de 1 mm. Um parcel de 8 grãos bate como 1 corpo, não como 8 impactos separados.

### Tamanho
- **Caso base:** Particle Size Specification **Constant**, diâmetro 0.001 m.
- **Variação (opcional):** uma areia real tem uma faixa de tamanhos. Dá para usar
  **Rosin-Rammler** (tamanho de referência, expoente, mínimo e máximo) ou uma **Table
  (particle size CDF)** feita da curva granulométrica de uma areia real.
- **Cuidado:** o passo do DEM é governado pelo menor grão. Um mínimo de 0,5 mm já
  reduz o passo pela metade.

### Gravidade: ligar no caso com areia
Um grão de 1 mm afunda em água a ~0.15 m/s, cerca de 8% da velocidade na sucção. Isso não
é desprezível, sobretudo na voluta e nas câmaras laterais, onde a areia pode se acumular
embaixo.

**Confirmado:** +y é para cima. A bomba tem o eixo deitado (+z) e a descarga sobe. Então:
1. no contínuo, ligue o modelo **Gravity**;
2. em Reference Values > Gravity, coloque **(0, −9.81, 0)** m/s².

**Cuidado ao comparar com a água.** Com gravidade, a pressão calculada passa a incluir a
parcela hidrostática, ~3 kPa nos ~0,3 m de altura da bomba. A altura H precisa ser
comparada com o caso de água na mesma base, com a mesma definição de H entre os mesmos
planos de entrada e saída. Ainda falta confirmar no STAR se a pressão de saída (0 Pa) passa
a ser piezométrica. O jeito mais limpo de isolar o efeito da areia é rodar **uma volta só
com água e gravidade ligada** como referência.

## 5. Contornos

Cada parede tem *Lagrangian Specification*:
- **Use Phase Defaults**: segue o padrão de todas as fases Lagrangianas;
- **Specify for Boundary**: cria Phase Conditions > areia nessa parede.

O padrão de cada **tipo** de contorno fica em areia > **Boundary Conditions**. Por
exemplo, Boundary Conditions > Wall > Mode. Esse padrão vale para todo contorno daquele
tipo, a menos que a parede use *Specify for Boundary*.

Modos disponíveis para partícula DEM (*Boundary Interaction Modes Reference*):

| Contorno na bomba | Tipo | Modo da areia | Comentário |
|---|---|---|---|
| todas as paredes (pás, cubo, discos, voluta, tubos) | Wall | **DEM** (padrão) | o grão bate com as propriedades da interação areia-parede. O movimento da parede do rotor vem do RBM |
| `entrada` | Mass Flow Inlet | **Escape** (único) | grão que volte para trás sai do domínio; com 1,83 m/s para dentro, não deve acontecer |
| `saida` | Pressure Outlet | **Escape** (único) | o grão sai junto com a água: é a "saída" da areia |
| `if_succao`, `if_voluta` | Internal (interfaces) | **Transmit** (único) | o grão atravessa a interface deslizante |

Ou seja, quase nada precisa ser mexido: os padrões já são os certos. Escape em
paredes, Composite e Rebound **não existem** para DEM. A alternativa a DEM numa parede
é só Escape, que não serve.

**Specify for Boundary** só entra quando uma parede precisa de algo diferente das
outras, por exemplo erosão ligada só no rotor e na voluta (5b) ou material próprio
(5a). Caminho: [parede] > Physics Conditions > Lagrangian Specification > Specify for
Boundary > Phase Conditions > areia > Mode.

*Phase Impermeable* (um contorno de escoamento que a partícula vê como parede) não é
necessário: a areia deve sair pela descarga.

### 5a. Material da parede
O material sólido padrão da parede no DEM é **Al** (alumínio), em Phase Conditions >
Solid > Al. Ele entra no E_eq do contato.
- Com a areia em E = 1e8 Pa, a parede é ~700× mais rígida, seja alumínio (70 GPa) ou
  aço (200 GPa). Por isso **trocar o material não muda o contato**.
- Não precisa da receita "Specific Material Properties for Specific Walls".
- Se quiser por capricho, troque por aço: na parede, Specify for Boundary >
  Phase Conditions > Solid > Al > **Replace With...**. Isso exige criar uma interação
  areia-parede para essa parede. As paredes da bomba já são contornos separados (pas,
  disco, lingueta etc.).
- Os coeficientes de erosão **não** vêm do material: ficam na seção 5b.

### 5b. Erosão
1. Em areia > Models, ligue **Impact Wear** e **Abrasive Wear**. Eles aparecem no grupo
   *Erosion* depois de ligar DEM Particles e podem ser usados juntos.
2. Em areia > Boundary Conditions > Wall > Physics Values, escolha o método:
   - **Impact Wear**, Method **Oka**: **manter todos os padrões**. Eles são para areia
     sobre aço 0,25% C, com Hv = 1,34 GPa. Conferi: n1, n2 e o expoente de velocidade
     saem das fórmulas de Oka com esse Hv (n1 = 0,71·Hv^0,14, n2 = 2,4·Hv^-0,94,
     k2 = 2,3·Hv^0,038). **Não mude só o "Coefficient Hv"**: isso desacopla os demais
     coeficientes.

     Conjunto coerente para ferro fundido (Hv ≈ 2,0 GPa), se quiser:

     | Coeficiente | Valor |
     |---|---|
     | Coefficient Hv | 2.0 |
     | n1 | 0.7824 |
     | n2 | 1.2510 |
     | Velocity Exponent | 2.3614 |
     | Reference Erosion Ratio | 2.0407E-4 (escala com Hv^-0,12) |
     | Reference Velocity, Reference Diameter, Diameter Exponent | os mesmos |

     A diferença no impacto normal é pequena, mas em ângulos rasos o n2 muda bastante;
   - **Abrasive Wear**, Method **Archard**: Abrasive Wear Coefficient **3.6e-9** kg/J.
     **Não deixe o padrão 0.01**, ~10⁶× maior (`DEM_TEORIA.md`).
3. As correlações são condição de contorno. Dá para usar valores diferentes por parede
   se o rotor e a voluta tiverem materiais diferentes.
4. Resultado: field functions de taxa de erosão em kg/(m² s), uma por modelo. A taxa
   total é a soma das duas.

Para converter em mm/ano: E_f / ρ_parede × 1000 × 3.156e7.

### 5c. Forças das partículas no rotor (DEM Boundary Forces)
Com o modelo ligado no contínuo (seção 1), cada parede ganha *DEM Boundary Force
Accumulation*. Nas paredes do rotor (pás, cubo, disco e capa) marque:
- **Average Force** e **Average Moment**: as duas são necessárias para o relatório de
  momento;
- **Maximum Force**, opcional: força de pico por face num passo, o maior valor entre os
  subpassos do DEM;
- **Impulse**, opcional.

Relatórios: Reports > New Report > Lagrangian > **DEM Moment** (eixo z, origem no centro
do rotor) e **DEM Force**.
- Torque total no eixo = torque do fluido (o `Mz_rotor` que já existe) + DEM Moment.
- A fração do torque devida às partículas é o número-chave do post com areia.
- Fx e Fy de DEM Force entram na força radial nos mancais.

**Paredes giratórias fora da região Rotor.** `disco_ext` e `eixo` ficam na Voluta,
nas câmaras laterais, e giram por *Tangential Velocity Specification* (Wall Relative
Rotation). Marque nelas também Average Force, Average Moment e Maximum Force.

**A conferir no 1º teste:** não está claro se o contato DEM "vê" a velocidade
tangencial imposta. Ele certamente vê o movimento da malha (RBM) nas pás. O sinal do
DEM Moment em `disco_ext` responde:
- **mesmo sinal** do DEM Moment nas `pas` (freia o rotor): a parede gira para o DEM;
- **sinal oposto**: o DEM trata a parede como parada, e os grãos que giram com a água
  "empurram" a parede.

Faça o mesmo **DEM Force** na lingueta e na voluta: ali se concentra o impacto, então é
bom par para o mapa de erosão.

### 5d. Saída das partículas
- A areia sai pela `saida` (Pressure Outlet) em modo **Escape**, que é o padrão.
- Monitore a vazão de areia que sai. Pode ser um relatório Lagrangiano de massa/vazão
  que escapa pela `saida`, ou a contagem de partículas no domínio, que deve estabilizar.
  Sem isso não dá para saber quando o regime se estabelece. Pela conta de trânsito
  (~0,11 s até o olho, ~0,05 s no rotor e na voluta), o regime chega em ~5 a 8 voltas.
- Confira na primeira volta se os grãos **atravessam** as interfaces `if_succao` e
  `if_voluta` com o rotor girando em RBM. Se alguns "presos" aparecerem na interface,
  é bug ou limitação, e precisa de um teste pequeno antes da rodada longa.
- O *DEM Trap Walls* serve para descarga por um orifício não malhado (leito fluidizado).
  **Não se aplica**: a bomba tem saída real.

## 6. Solver DEM

Em Solvers > **Discrete Element Method**:

| Propriedade | Valor | Comentário |
|---|---|---|
| Time Scale | padrão | fração do tempo de Rayleigh usada como passo do DEM; reduza se aparecerem overlaps grandes ou grãos "explodindo" |
| Static Timestep | **0.0** (padrão) | deixa o passo dinâmico. O manual desaconselha fixar o passo |
| Grid Scale | padrão | tamanho da grade de busca de contatos em relação ao diâmetro do grão |
| Reordering Frequency | **50** | o padrão 0 nunca reordena. Com ~10⁵ grãos que se misturam, reordenar a memória a cada tantas iterações costuma acelerar |
| Skin | **5e-5 m** (5% de d) para testar | a detecção de contato só roda quando o grão anda mais que o skin. Um grão anda ~0,005 mm por subpasso, então 0,05 mm dá detecção a cada ~10 subpassos. Compare o tempo por passo com skin 0 |
| Verbose | Off | só para depurar |

Em Discrete Element Model, deixe **Register Basic Contact Field Functions** em Off. Ligue
só para depurar: são field functions por contato, pesadas com muitos grãos.

**Cuidado com o particionamento.** Se uma partícula ocupar 3 ou mais partições,
colisões podem ser perdidas ou registradas com atraso. O remédio é malha mais grossa
ou menos processos. Com 471 mil células em 44 núcleos (~10.700 células por partição),
cada partição tem vários centímetros de largura. Um grão de 1 mm não chega perto do
limite.

## 7. Pós-processamento: field functions úteis

| Field function | Para quê |
|---|---|
| **Particle Volume Overlap** | conferir a estimativa de overlap de ~10% de d com E = 1e8 (`DEM_TEORIA.md`) |
| **Parcel DEM Timestep** | ver o passo real do DEM, que vem do contato |
| **Particle Incidence Angle**, Particle Velocity | ângulo e velocidade de impacto (item 5 de "O que medir") |
| Contact Force, Compression Force, Contact Time | carga nos contatos |
| Particle Critical Velocity | confirmar que fica muito acima dos ~14 m/s |
| Particle Slip Velocity e os coeficientes de arrasto (Di Felice, Gidaspow, Ergun, Wen-Yu, Haider-Levenspiel) | acoplamento com o fluido |

**Relatórios de contagem** (tutorial *Visualizing the DEM Particles in Motion*):
- `n_parcels`: Reports > New > User > **Element Count**, com Parts = Lagrangian Phases >
  areia. É o número de grãos simulados;
- `n_graos`: Reports > New > User > **Sum**, com Field Function **Particle Count** e Parts
  = areia. Com coarse grain, é o número de grãos reais. Sem coarse grain, é igual ao
  anterior.

- `m_areia`: Reports > New > User > **Sum**, com Field Function **Parcel Mass** e Parts =
  areia. É a massa de areia no domínio. Em regime, ela fica constante. Com ~0,16 s de
  trânsito, a conta dá m ≈ 2,65 × 0,16 ≈ **0,4 kg**.

Vazão que sai pela descarga: não há field function de fluxo de massa Lagrangiano numa
fronteira para DEM (*Incident Mass Flux* é só para Material Particles). Em regime,
porém, a vazão que sai é a injetada menos d(m_areia)/dt. Com `m_areia` constante, ela
vale **2,65 kg/s**. Para contar impactos por parede há o *Boundary Sampling Model*;
fica para depois, porque a erosão já dá isso.

Faça um monitor e um plot de `n_parcels` e de `m_areia` × tempo. Quando a curva achatar, a areia
entrou em regime. É o critério para começar a média das grandezas.

**Cena para o vídeo:**
- Scalar Particles: Parts = areia, colorido por **Particle Velocity > Magnitude**,
  com Auto Range Off. Use uma escala fixa de 0 a 15 m/s, perto de U2 = 13,7 m/s;
- Scalar Fluid: plano z = meio do rotor com a velocidade da água (Lab Reference Frame),
  ou a pressão, como no vídeo da água;
- uma anotação Simple Text com `$n_parcelsReport`. A sintaxe é
  `$<NomeDoRelatório>Report`, como no tutorial (`$SumParticleCountReport`).

### Solution History (tutorial *Lagrangian DEM on an Auger*)
São **dois arquivos .simh** separados, como no tutorial: um para as paredes e outro para
os grãos. Em Inputs vão só as **superfícies**, e não as regiões. Regiões levam a malha
inteira a cada estado, e o arquivo explode.

**1. `bomba_paredes`** (Solution Histories > New)
- Inputs: as paredes **pas, cubo, disco** (giram, então o movimento do rotor fica
  gravado), **lingueta**, as paredes da voluta e o Plane Section do meio do rotor, para o
  fundo de pressão ou de velocidade da água;
- Functions: Pressure, Velocity (Lab) Magnitude, **Erosion Rate** (Impact + Abrasive),
  Average DEM Total Force.

**2. `areia`**
- Inputs: **Lagrangian Phases > Areia**;
- Functions: **Parcel Index**, Particle Velocity > Laboratory > Magnitude (e i, j, k se
  quiser colorir por componente), **Particle Residence Time**.

Em ambos: Update Trigger = Time Step, Frequency **2** (um quadro a cada 2°, 180 por
volta: 6 s de vídeo a 30 fps por volta).

**Tamanho.** Em regime há ~0,4 kg de areia no domínio, ~**2,9e5 grãos**. Isso dá ~14
MB por estado e **~2,5 GB por volta** com Frequency 2.

**Auto-record Off** durante o transiente e no teste. Ligue só nas **2 últimas voltas**,
com a areia em regime (`n_parcels` estável).

**Cena "bomba 3D"**, como a do tutorial:
- Surface displayer para o rotor (pas, cubo, disco) em cor constante escura, por
  exemplo RGB 43, 60, 81. Specular Highlight Mode = Light, Lighting `0,1,1,12`
  (ambiente, difusa, especular, potência) e **Ignore Clip** ligado;
- Surface displayer para a carcaça (voluta + tubos) em cor clara constante, **cortada
  por um Clip Plane**, para mostrar o interior;
- Scalar displayer na Areia: Point Scale Mode = **Particle Model** (o tamanho real do
  grão), Ignore Clip ligado, cor por velocidade com escala fixa de 0 a 15 m/s;
- anotações de Time Step e Solution Time.

**Animação:**
- em Solution Views, use Animation Mode = Time Step com início e fim fixos e selecione
  as duas views juntas, para andarem sincronizadas;
- Write Animation com **Directory of PNG frames**, na mesma resolução da janela. O
  vídeo é montado depois com ffmpeg, no mesmo fluxo do vídeo da água;
- a câmera em movimento fica para o *Screenplay*.

**Data Focus (bônus):**
- faça um XY Plot em modo **Heatmap** (Representation `areia`), por exemplo Particle
  Velocity × Particle Residence Time;
- arraste uma caixa (Data Focus) sobre os grãos mais rápidos ou mais "velhos" e solte
  o Data Focus na cena, com Coloring Mode = Mask;
- os grãos selecionados acendem na bomba e o resto fica cinza. Isso mostra, por
  exemplo, onde ficam presos os grãos que recirculam nas câmaras laterais.

### Vídeo com Screenplay (tutorial *Screenplay Animation*)
O Screenplay anima propriedades por keyframes, sem rodar nada. Valem as propriedades
destacadas em azul-claro: transformação, visibilidade, offset de plano, opacidade e
câmera (View).

Roteiro proposto para a bomba (eixo z, sucção em +z, descarga em +y), ~15 s:

| Tempo | Ação (linha do Screenplay) | Como |
|---|---|---|
| 0–5 s | bomba 3D gira 1 volta, carcaça cortada, areia dentro | Tools > Transforms > Simple Transform `Spin` aplicado a todos os displayers; keyframe final Rotation Angle = 1 rev, em torno de **y**, para a bomba rodar "de pé" |
| 5–9 s | câmera "entra" pela sucção e desce até o olho do rotor | arraste Scene > Attributes > **View** para o editor; keyframes com Position e Focal Point ao longo de z (de z ≈ 0,6 m até ~0,05 m), com Hold no rotor |
| 9–12 s | plano de velocidade da água varre a bomba | Offset do Plane Section, de z = 0,35 m a z = −0,05 m; Repeat Mode = Mirror |
| 9 e 12 s | plano surge e some | Opacity 0 → 1 e 1 → 0 em 1 s, Interpolation Mode = **Smooth Step** |
| 12–15 s | a carcaça translúcida dá lugar ao **mapa de erosão** na lingueta e nas pás | toggle de **Part Visibility**: Hide All Parts na carcaça e Show All Parts no displayer de erosão |

Dicas do tutorial:
- crie cada keyframe de câmera posicionando a vista na tela e usando **Paste Current
  View**. Para revisar, arraste o nó do Scene View para a janela gráfica;
- desligue (Enabled = Off) as ações pesadas, como a varredura do plano, enquanto edita
  as outras;
- o botão **Scale** muda o ritmo do vídeo inteiro. Factor 2 deixa tudo 2× mais lento;
- exporte com Record Screenplay Animation, Resolution **Custom**: 1080 × 1350 para o
  vertical 4:5 do LinkedIn, ou 1920 × 1080 para o horizontal.

**A conferir:** se o *Time Step* da Solution View pode ser controlado pelo Screenplay,
para os grãos andarem durante o voo da câmera. Se não puder, use uma solution view
fixa num instante bonito, e o movimento dos grãos fica para o vídeo do Solution
History.

## 9. Teste curto antes da rodada longa

Salve como `bomba_areia_M1_teste.sim`. O tempo atual é ~0,4138 s (10 voltas da água).

**Teste A: 100 passos (~0,28 volta)**
- critério de parada: Maximum Physical Time = t_atual + 0,0115 s;
- o que olhar:
  1. **Injetor repõe?** `n_parcels` sobe a ~9.900 (fatia cheia) e **continua subindo**
     ~220 por passo quando a água começa a esvaziar a fatia (depois de ~50 passos).
     Se travar em ~9.900, o limite de fração é acumulado; nesse caso, passar ao plano B
     (Part Injector);
  2. **Overlap:** máximo de Particle Volume Overlap baixo (< ~5% do volume) e nenhum
     grão "explodindo" para fora;
  3. **Passo do DEM:** Parcel DEM Timestep ≈ 1e-6 a 3e-6 s (~40 a 100 subpassos);
  4. resíduos e `Mz_rotor` sem salto em relação à água;
  5. **tempo por passo** contra a água, para estimar o custo da rodada longa.

**Resultado do teste A (STAR 2612, ~100 passos):**
- injetor: 220 grãos por passo, 2,66 kg/s (com o Parcel Count; ver seção 4);
- Parcel DEM Timestep = **2,79e-6 s**, ou seja, **41 subpassos** por passo de fluido,
  exatamente o previsto em `estimativas_dem.py` para E = 1e8;
- Particle Volume Overlap máximo = 2,3e-15 m³, ~5e-6 do volume do grão. Na sucção,
  diluída, quase não há contato.

**Problema encontrado: a injeção perturba a água inteira (H de −25 a 80 m)**

Experimentos de 20 a 100 passos a partir do `bomba_areia_M1_base.sim` (0,4552 s,
passo 3960):

| Exp. | Configuração | H e Mz_rotor | Conclusão |
|---|---|---|---|
| teste2 | Parcel Count `${n_parcelsReport} + 21.9` (≈22 por **iteração**) | H −5 a 80 m, Mz −31 a −38 N·m, não assenta | injeção espalhada pelas iterações piora |
| controle | `${n_parcelsReport} + 219`, Substep ou Timestep | +2.190 por passo nos dois modos | o alvo é reavaliado a **cada iteração**; o modo Timestep **não** injeta só uma vez |
| — | condição com `$Iteration` | 0 grãos | `$Iteration` não serve dentro do injetor |
| — | `219*($TimeStep - 3960)` | erro "Number of Particles is negative" | **`$TimeStep` é o Δt**, não o número do passo |
| E1 | alvo pelo tempo (abaixo) | pico inicial; depois H −25 a +35 m, resíduos de momentum ~5e-3 (água: ~1e-4) | melhora, mas não resolve |
| E3 | E1 + **Two-Way Coupling desligado** | **volta ao normal** (H ~7 m com a ondulação das pás) | o vilão é o **retorno da areia para a água** |

**Alvo pelo tempo (injeta 219 de uma vez, na 1ª iteração do passo):**
```
219*max(0, floor(($Time - 0.4551624)/$TimeStep + 0.5))
```
- `0.4551624` é o tempo do arquivo de partida; troque se partir de outro arquivo;
- conferido: 438 grãos em 0,4554 s e ~1.530 em 0,45596 s, ou seja, 219 por passo;
- **limitação:** é um total acumulado. Quando a areia começar a sair pela descarga
  (~3,5 voltas), o injetor repõe também os que saíram. Precisa de correção antes da
  rodada longa (por exemplo, somar ao alvo um relatório de grãos que saíram).

**Por que o acoplamento perturba:** a fatia do injetor tem ~6% de areia em volume, o
que é pouco na média. Mas a malha M1 tem células menores que o grão (1 mm) nas camadas
de prisma. Um grão dentro de uma célula menor que ele dá fração de areia local
absurda e fontes de momento enormes, que sacodem a pressão de todo o domínio
incompressível. É exatamente o caso do **Two-Grid Procedure** (seção 2 de
`DEM_TEORIA.md`): agrupar células numa malha virtual de ~3 a 4 mm para o
acoplamento. **Próximo experimento (E4):** Two-Way Coupling ligado + two-grid.

**E4 (Cell Cluster, Absolute 0.004 m): não resolveu.** O H continua com picos fora
da escala nos 100 passos, e os resíduos de momentum no fim do passo ficam em ~4e-3.

**O que os PDFs do solver mostram (Lagrangian Multiphase Solver Reference):**
- o solver Lagrangiano, no padrão *Recommended* com Two-Way Coupling, roda **em todas
  as iterações internas**: volta ao estado do início do passo e re-avança os grãos.
  Isso explica o injetor reavaliado a cada iteração. Com o **Random Injector**, os
  grãos novos podem cair em posições diferentes a cada iteração, e as fontes mudam
  de iteração para iteração: a água não tem como convergir dentro do passo;
- **Update Frequency = Once per Time-Step:** o Lagrangiano roda só na 1ª iteração, e as
  fontes ficam fixas nas outras. Para areia diluída (bem abaixo de 1% na média), o
  acoplamento é fraco e isso basta. Bônus: o alvo `${n_parcelsReport} + 219` volta a
  funcionar e continua certo depois que os grãos saem pela descarga;
- solver **Two-Way Coupling** (*fx*): Under-Relaxation Factor (Eqn. 3013, sub-relaxa
  a fração de vazio e as fontes), Maximum Volume Fraction, **Linearize Sources**,
  **Limit Sources**, Under-Relaxation Factor Ramp;
- **Injection Volume Correction = On** serve para o enchimento inicial: a água é
  inicializada já descontando o volume dos grãos. Numa injeção contínua com a água em
  movimento, é suspeita de reiniciar a fração de água localmente a cada injeção.

**E6:** Update Frequency = Once per Time-Step + Number of Parcels
`${n_parcelsReport} + 219` + Injection Volume Correction Off + Linearize Sources e
Limit Sources On, com o Cell Cluster de 4 mm mantido.

**✅ Resultado do E6 (40 passos a partir do base limpo, arquivo `bomba_areia_M1_E6.sim`):**
- `n_parcels` sobe **219 por passo, exato** (~8.760 em 40 passos) com
  `${n_parcelsReport} + 219`: o Once per Time-Step faz o injetor rodar uma vez por passo;
- **H assenta em ~7,3 a 7,9 m** depois de ~6 passos de tranco inicial (até +120 e −240 m
  no 1º e 2º passos). A variação lenta é a passagem das pás (período de 60 passos);
- **Mz_rotor assenta em ~−11,3 N·m** (água: ~−11,1 N·m) depois do mesmo tranco;
- resíduos de momentum no fim do passo: ~2,5e-3, contra ~2,5e-4 só com água. Eles
  caem de forma contínua dentro do passo; avaliar no teste B se valem mais iterações;
- no solver Two-Way Coupling: Under-Relaxation 1.0, Maximum Volume Fraction 0.75,
  Linearize e Limit Sources On (já eram o padrão); Cell Cluster sem *Use Averaged Flow*;
- a Succao tem só ~25 mil células (~5 mm), maiores que o cluster de 4 mm. Por isso o
  E4 não mudou nada ali: o problema era a fonte mudando a cada iteração, não o tamanho
  de célula.

**Configuração final do acoplamento e do injetor (vale para a rodada longa):**

| Onde | Propriedade | Valor |
|---|---|---|
| Solvers > Lagrangian Multiphase > Implicit Unsteady | Update Frequency | **Once per Time-Step** |
| Solvers > Lagrangian Multiphase > Two-Way Coupling | Volume Source Smoothing | Cell Cluster, Absolute 0.004 m |
| inj_areia | Particle Packing / Number of Parcels | Parcel Count / **`${n_parcelsReport} + 219`** |
| inj_areia | Injection Time Rate | Substep |
| inj_areia | Injected Volume Correction | **Off** |

**Teste B: 2 voltas (720 passos)**
- o primeiro grão chega ao olho em ~0,11 s (~2,6 voltas). Então este teste vê só a
  frente da areia chegando ao rotor. Se o teste A estiver bom, estenda para 4 voltas;
- o que olhar:
  1. grãos atravessam `if_succao` e `if_voluta` (cena com a areia);
  2. sinais de `M_DEM_rotor` e `M_DEM_camaras` (ver 5c);
  3. aparecem taxas de erosão nas pás e na lingueta;
  4. custo por passo com ~1e5 grãos, para extrapolar até ~2,9e5.

**Resultado do teste B (STAR 2612, config. do E6, 0,4552 → 0,6208 s, 1.440 passos):**
- rodou até o fim sem erro (TimeStep 5401, iteração 55510);
- a frente de areia entra no olho do rotor em ~0,58 a 0,59 s (~3,2 voltas desde a
  partida; a previsão era ~2,6). As pás aceleram os grãos de ~1,8 para ~9,8 m/s;
- **H estável em ~7,2 m** também com a areia no rotor (0,6174 s: 7,24 m);
- resíduos no fim do passo, com areia no rotor: ~2,6e-3 (continuidade), ~7e-3 (X e Y
  momentum), ~9e-4 (Z). São maiores que no E6, mas os monitores não oscilam.
- **Mz_rotor, média por volta** (CSV exportado do monitor):

  | Volta | Situação | Mz médio (N·m) | vs água |
  |---|---|---|---|
  | −1 (0,414–0,455 s) | só água | −11,10 | — |
  | +1 (0,497–0,538 s) | areia na sucção | −11,24 | +1,3% |
  | +2 (0,538–0,579 s) | areia na sucção | −11,24 | +1,3% |
  | +3 (0,579–0,621 s) | areia entrando no rotor | −11,40 | +2,7% |
  | últimos 60 passos | areia no rotor | −11,65 | +4,9% |

  O torque cresce à medida que a areia enche o rotor. Estimativa para o regime:
  ΔMz ≈ ṁ_areia · r₂ · c_u2 ≈ 2,66 × 0,09 × ~10 ≈ **2,4 N·m (~+20%)**, somando o
  caminho pela água (Mz_rotor) e o contato direto (M_DEM_rotor);
- **DEM Moment (contato direto) em 0,6208 s:** rotor = **−0,130 N·m** (pas −0,122;
  cubo −0,007; disco −0,001), com o mesmo sinal do Mz_rotor, ou seja, a areia freia o
  rotor. Nas câmaras (`disco_ext`, `eixo`) = **0**: a areia ainda não chegou lá, e o
  check de sinal fica para a rodada longa. Até aqui, o efeito da areia passa mais pela
  água (ΔMz_rotor ≈ −0,55 N·m) do que pelo contato direto (−0,13 N·m);
- os relatórios `M_DEM_rotor` e `M_DEM_camaras` não estavam no arquivo base e foram
  recriados no E6 (Reports > New Report > Lagrangian > DEM Moment, eixo [0,0,1]);
- `n_parcels` = 313.827 em 0,61999 s, exatamente 219 por passo menos 1 passo: nenhum
  grão saiu ainda;
- Erosion Rate de pico = 0,047 kg/m²·s. É um valor **instantâneo e local** (um impacto
  numa face pequena). Para avaliar o desgaste, use a média no tempo, na rodada longa.

**Rodada longa, etapa 1 (`bomba_areia_M1_longa.sim`, 0,6208 → 0,70 s):**
- `n_parcels` = 462.746 em 0,69815 s, exatamente 219 × (passos − 1): **nenhum grão saiu
  ainda**. Na cena, a frente da areia acaba de chegar ao topo do tubo de descarga;
- médias por volta (volta 0 = início da injeção em 0,4552 s):

  | Volta | Areia | Mz_rotor (N·m) | η |
  |---|---|---|---|
  | −1 | só água, **sem gravidade** | −11,10 | 0,821 |
  | +1, +2 | sucção | −11,24 | 0,76 |
  | +3 | entrando no rotor | −11,29 | 0,752 |
  | +4 | rotor e voluta | −11,64 | 0,744 |
  | +5 (até 0,70 s) | voluta e descarga | −11,64 | 0,734 |

  A volta −1 é do arquivo de água, que rodou **sem gravidade** (H 7,76 m). A gravidade
  foi ligada com o DEM, e o H lido cai ~0,4 m (parte hidrostática dos 0,39 m entre
  entrada e saída). A referência justa são as voltas +1 e +2: a areia só está na sucção,
  com efeito desprezível (η ≈ 0,76, Mz ≈ −11,24 N·m).
  Contra essa referência, em 0,70 s: **Mz +3,5%** (−11,64, estável nas voltas +4 e +5)
  e **η −3,4%** (0,734, ainda caindo um pouco). Como η ∝ H/Mz, o **H ficou praticamente
  igual (~7,2 m)**: até aqui, a perda de eficiência vem do torque extra para acelerar a
  areia, e não de perda de altura;
- DEM Moment nas câmaras (`disco_ext`, `eixo`) continua **0**: nenhum grão entrou nas
  câmaras laterais até agora;
- **antes da etapa 2:** confirmar que a areia **sai** pela `saida` (n_parcels deixa de
  crescer em linha reta) e que o η e o H formam patamar.

**Etapa 1b (0,70 → 0,75 s):**
- a `saida` está certa: Areia = Pressure Outlet, e uma pressure outlet só tem o modo
  Escape para DEM (*Boundary Interaction Modes Reference*);
- grãos saindo: o 1º em ~0,698 s, depois ~1 a 2 por passo em 0,74 a 0,75 s (550 no
  total), contra 219 injetados por passo. `n_parcels` = 561.185 em 0,750 s, ainda em reta;
- **a estimativa de regime estava baixa.** O tubo de descarga (Ø100, v ≈ 2,4 m/s, 0,39 m)
  sozinho leva ~0,17 s; com a sucção (~0,13 s), o rotor e a voluta, o tempo de trânsito
  médio é de ~0,35 s. Estoque em regime ≈ 1,9e6 grãos/s × 0,35 s ≈ **6,5 a 7e5 grãos**,
  alcançado por volta de **0,85 a 0,90 s**;
- H médio por janela de 0,01 s: 7,1 / 7,0 / 6,5 / 6,8 / 7,1 m. O **desvio padrão subiu**
  de ~0,45 m (até 0,70 s) para **1,1 a 1,5 m** (0,72 a 0,75 s), quando a areia encheu a
  voluta e a descarga;
- DEM Moment: rotor −0,289 N·m (pás −0,265); câmaras = 0. Limitação do modelo: o anel
  de desgaste está fechado (sem vazamento), então não há fluxo líquido que leve areia
  para as câmaras, e a força centrífuga mantém os grãos no raio externo;
- **decisão:** Two-Way Coupling > Under-Relaxation Factor = **0.5** (com Once per
  Time-Step, isso mistura as fontes de dois passos seguidos: um atraso de ~1e-4 s, muito
  menor que τp ≈ 26 ms) e etapa 1 estendida até **0,90 s**.

**Rodada até 1,5 s (decisão do usuário), tudo numa tirada só:**
- Under-Relaxation Factor = 0.5; Maximum Physical Time = 1.5 (~9.050 passos a partir
  de 0,46 s; ~6.500 a partir de 0,75 s, ~18 voltas);
- relação passo ↔ tempo: TimeStep n ↔ t = 0,4598749 + (n − 4001) × 1,1494e-4 s;
- **médias de erosão** (Field Mean Monitor de Erosion Rate em pas, cubo, disco,
  lingueta e voluta) a partir de **1,0 s = TimeStep 8700**, ou seja, ~12 voltas de média
  com a areia em regime;
- **Solution History** só nas **últimas 2 voltas**: de **1,4172 s = TimeStep 12330**
  até o fim, para não encher o disco (~2,5 GB por volta).

**⚠ Situação em 0,906 s (Under-Relaxation 0.5 desde 0,75 s):**
- `n_parcels` = 852.600, ainda em reta. Injetados ≈ 858.700, então **só ~6 mil grãos
  saíram**: a areia está se **acumulando** em algum lugar;
- H por janela de 0,025 s: média 7,2 → 6,95 → 6,7 → 6,1 a 6,7 → 5,7 m; o **desvio padrão
  cresce sem parar**: 0,4 (até 0,70 s) → 1,4 → 2,5 → 3,1 → 2,7 → 4,3 → **5,9 m**
  (0,90 s). A sub-relaxação não segurou;
- **hipótese principal: leito de areia no tubo de sucção horizontal.** A velocidade
  limite de deposição de Durand é V_L = F_L·√(2gD(s−1)) ≈ 1,3 × √(2 × 9,81 × 0,115 ×
  1,65) ≈ **2,5 m/s**, maior que os **1,83 m/s** da sucção. Abaixo de V_L, os grãos
  que tocam o fundo formam leito. A cena em 0,589 s já mostrava os grãos no tubo em azul
  escuro (~0,3 a 1 m/s), mais lentos que a água. A fração de volume local sobe até o
  limite de 0,75 do acoplamento, e as fontes ficam fortes e instáveis;
- **a conferir:** cena dos grãos vista de lado (Particle Velocity e Residence Time) e
  um corte da fração de volume de areia no plano x = 0, mostrando sucção, voluta e
  descarga.

**Areia por região em ~0,906 s** (Volume Integral e Maximum de `alfa_areia =
1 − $VoidFraction`; 1 grão = 5,236e-10 m³; vazão de 1,905e6 grãos/s):

| Região | Volume (m³) | Grãos | Residência média | Esperado se só passasse | α máx. |
|---|---|---|---|---|---|
| Succao | 2,43e-4 | ~464 mil | ~0,24 s (grão a ~1,15 m/s) | ~0,15 s (1,83 m/s), ~290 mil | 0,36 |
| Rotor | 5,25e-5 | ~100 mil | ~0,053 s (~1,3 volta) | poucos ms a ~0,02 s | **0,47** |
| Voluta (+ bocal e descarga) | 1,53e-4 | ~293 mil | ~0,15 s | ~0,19 s (só a descarga: 0,17 s) | **0,50** |
| Total | 4,49e-4 | ~857 mil | | | |

- a soma bate com o `n_parcels` (852,6 mil);
- **sucção:** ~170 mil grãos a mais que o trânsito livre. Os grãos andam a ~60% da
  velocidade da água: há leito ou camada lenta no fundo (1,83 m/s < V_L ≈ 2,5 m/s);
- **rotor:** ~1,3 volta de residência e α de até 0,47, quase empacotado (empacotamento
  aleatório ≈ 0,6). É provável que seja areia presa na zona de estagnação do cubo,
  atrás da porca: a cena mostrou um aglomerado escuro no centro do olho;
- **voluta:** α de até 0,5, a camada densa que desliza na parede externa da espiral, o
  que é esperado em bomba de polpa. Mas ainda quase nada sai pela descarga;
- regiões com α de 0,4 a 0,5 dão fontes de acoplamento fortes: é a causa provável do
  ruído crescente do H.

**Cortes de `alfa_areia` em 0,906 s (planos x = 0 e z = 0,0105 m):**
- **não há leito na sucção:** a areia fica espalhada por igual a ~5 a 10%. Só há um
  acúmulo pequeno (α ~0,25) no **fundo do cone redutor**, logo antes do olho;
- **rotor:** camadas finas (α 0,15 a 0,3) na **face de pressão** das pás, que é o
  efeito de Coriolis, mais forte perto da saída. É física esperada, e coerente com o
  mapa de erosão; explica a residência maior (os grãos deslizam com atrito na pá);
- **voluta:** camada densa (α 0,4 a 0,5) na **parede externa**, no trecho logo depois
  da lingueta, como em bomba de polpa; o tubo de descarga, no plano z, aparece quase
  vazio;
- **revisão da conta do regime:** sucção ~0,24 s + rotor ~0,05 s + voluta e descarga
  ~0,19 s ≈ **0,48 s de trânsito médio**. O grão médio injetado em 0,4552 s só sai em
  ~0,95 a 1,0 s. Estoque em regime ≈ 1,905e6 × 0,48 ≈ **9e5 grãos**, em ~1,1 a 1,2 s.
  Não há acúmulo patológico: a areia anda mais devagar do que a primeira estimativa;
- risco que continua: o ruído do H (desvio padrão de ~6 m em 0,9 s). Critério para
  parar: H fora de ±30 m ou desvio padrão maior que ~8 m numa janela de 0,025 s.

**⚠ Situação em 1,21 s: a areia não entra em regime.**
- `n_parcels` = 1,406e6 em 1,2065 s, ainda em reta. Injetados ≈ 1,431e6, então só
  **~26 mil (1,8%) saíram** em ~0,5 s depois da chegada da frente (~51 mil/s, contra
  1,9e6/s injetados). A revisão de "regime em ~9e5 grãos" estava errada;
- H por janela de 0,05 s: média 7,2 (0,65 s) → 6,3 a 6,6 (0,8 a 1,05 s) → **4,9 m**
  (1,15 a 1,2 s); desvio padrão de **6 a 9 m** nas janelas com amostragem completa;
- cortes: anel denso (α ≥ 0,5) em **toda a parede externa da voluta**, estrias amarelas
  nas paredes da descarga. Na cena 3D, a descarga está cheia até a `saida`, com grãos
  quase parados na parede interna do tubo;
- se a descarga estivesse escoando, a vazão de grãos na saída seria α·A·v/V_grão ≈
  0,05 × 0,00785 × 2,4 / 5,24e-10 ≈ 1,8e6 grãos/s. Os ~5e4/s observados indicam que
  **os grãos chegam à `saida` e não escapam**, ou que voltam pela parede da descarga.
  Também é possível que os poucos que saem estejam saindo pela `entrada` (o injetor fica
  a 1 cm dela);
- **decisão:** pausar a rodada (não adianta tirar médias com o estoque crescendo) e
  diagnosticar: modo da Areia na `saida`, grãos coloridos por Residence Time e um corte
  em x = 0,145 m (eixo da descarga).

**Diagnóstico em ~1,23 s (Residence Time e corte em x = 0,145 m):**
- `saida`: tipo Pressure Outlet, com Areia = Pressure Outlet (não Phase Impermeable).
  **Não trocar para "Outlet"**: no STAR, Outlet é a saída de *flow split* (fração de
  vazão, sem pressão imposta) e muda o problema do fluido. Para DEM, as duas só têm o
  modo Escape;
- **grãos mais velhos** (0,5 a 0,75 s de residência): no olho/entrada do rotor e numa
  faixa que sobe por **uma parede do tubo de descarga** até a saída. Sucção e voluta:
  grãos jovens;
- **corte na descarga:** uma **camada densa (α 0,3 a 0,5) colada numa parede**, do bocal
  até a saída; o resto do tubo quase sem areia. A areia sobe **devagar, deslizando na
  parede**, em vez de ser carregada pelo núcleo a 2,4 m/s;
- **causa provável:** o **Turbulent Dispersion está desligado**. No RANS, a velocidade
  média junto à parede é baixa. Sem a dispersão turbulenta, nada tira o grão da camada
  lenta, e o atrito com a parede (0,15) mais a gravidade o seguram. O acoplamento piora:
  a camada densa freia a água perto da parede. Num tubo vertical real a 2,4 m/s, com
  grão de 1 mm (v_t ≈ 0,15 m/s), a turbulência mantém a areia em suspensão;
- **plano:** recomeçar de um estado sem areia nas paredes (o E6, ou o base), com
  **Areia > Models > Turbulent Dispersion ligado**, e repetir até ~0,9 s comparando a
  saída de grãos e o corte da descarga.

**Rodada TD (Turbulent Dispersion ligado, URF 0.5), partindo do E6 em 0,4598 s, até 0,90 s:**
- `n_saiu` (expressão `219*floor(($Time - 0.4551624)/1.1494e-4 + 0.5) - ${n_parcelsReport}`)
  = **5.575 em 0,898 s**, quase igual à rodada sem TD (~6 mil em 0,906 s). A taxa de saída
  em 0,85 a 0,90 s é de ~46 mil/s, contra 1,9e6/s injetados;
- **o ruído do H caiu ~40 a 50%** em relação à rodada sem TD, na mesma janela (desvio
  padrão: 1,1 / 1,6 / 2,6 m em 0,75 a 0,90 s, contra 2,7 / 2,4 / 3,7 m). A média é parecida
  (6,4 a 6,7 m);
- corte na descarga em 0,9 s: α < ~0,1, só um leve realce na parede, sem a camada densa
  vista em 1,23 s na rodada sem TD (mas a comparação no mesmo instante não existe);
- **ainda falta saber onde a areia fica:** inventário por região (Succao, Rotor, Voluta)
  e, dentro da Voluta, só a descarga (`x > 0,08` e `y > 0,05`), para comparar com os
  números de 0,906 s sem TD (464 mil / 100 mil / 293 mil).

**Inventário na rodada TD em ~0,898 s** (1 grão = 5,236e-10 m³; 219 grãos por passo):

| Região | Volume (m³) | Grãos | Equivale a quanto tempo de injeção | Sem TD em 0,906 s |
|---|---|---|---|---|
| Succao | 2,369e-4 | ~452 mil | ~0,237 s | ~464 mil |
| Rotor | 5,03e-5 | ~96 mil | ~0,050 s | ~100 mil |
| Voluta, só a espiral | 9,51e-5 | ~182 mil | ~0,095 s | (293 mil espiral + descarga) |
| Voluta, só a descarga (`alfa_desc`) | 5,86e-5 | ~112 mil | ~0,059 s | — |
| Total | 4,409e-4 | ~842 mil | | ~857 mil |

- o TD **não mudou o inventário** até 0,9 s;
- lendo como fila (o primeiro a entrar é o primeiro a sair): a sucção guarda a injeção
  dos últimos ~0,24 s (grão médio a ~1,16 m/s, contra 1,83 m/s da água), o rotor os
  0,05 s anteriores, a espiral os ~0,095 s antes disso, e a descarga só o **começo da
  injeção** (0,457 a 0,516 s). Pela fila, o grosso da areia ainda não chegou à descarga;
- o que decide se o TD resolveu: na rodada sem TD, em 1,21 s, só ~26 mil tinham saído
  (~5 grãos por passo). Com TD, em ~1,1 s, a saída deve ter disparado para dezenas de
  grãos por passo e estar subindo para 219;
- ponto em aberto: por que o grão anda a ~63% da velocidade da água na sucção (α médio
  ~8%, contra os 5% sem escorregamento).

**Rodada TD até 1,03 s:**
- `n_saiu` = 12.021 em 1,030 s. A taxa ficou **estável em ~50 mil/s (~5,7 grãos por
  passo)** desde ~0,85 s, sem acelerar, igual à rodada sem TD. **O TD não resolveu a
  saída**;
- **o TD estabilizou o ruído:** desvio padrão do H em ~2,1 a 2,4 m de 0,85 a 1,03 s, sem
  crescer (sem TD: 3,6 a 6 m e subindo). H médio de 6,2 a 6,6 m;
- corte da descarga: a **camada na parede volta** (α ~0,25 a 0,3), numa das paredes
  laterais (lado −z, o do disco traseiro), do bocal até a saída. Não é a gravidade (ela
  é −y): é a areia que entra no bocal por esse lado, vinda do escoamento secundário da
  voluta;
- **hipótese:** o grão que encosta na parede "vê" a velocidade da água da célula onde
  está o seu centro, e numa camada de prismas fina essa velocidade é quase zero. Ele
  fica parado, desliza com atrito e forma a camada lenta. Na sucção, o mesmo mecanismo
  explicaria o grão médio a ~63% da velocidade da água. No CFD-DEM não resolvido, o
  fluido visto pelo grão deve ser filtrado numa escala maior que o grão; é o que faz o
  **Cell Cluster > Use Averaged Flow** (média no cluster de 4 mm);
- **teste E7:** continuar a rodada TD a partir de 1,03 s com **Use Averaged Flow
  ligado**, até ~1,15 s. Se a hipótese estiver certa, a camada da descarga é varrida em
  ~0,1 a 0,2 s, e a taxa do `n_saiu` salta de ~6 para dezenas ou centenas de grãos por
  passo.

**E7 (Use Averaged Flow) de 1,03 a 1,062 s:**
- `n_saiu` = 13.845 em 1,062 s: ~57 mil/s (~6,5 grãos por passo), sem mudança. Mas
  são só ~280 passos (~0,03 s), pouco para varrer a camada;
- H 1,03 a 1,065 s: média 6,05 m, desvio padrão 2,75 m (antes: 6,3 a 6,5 m e 2,4 a 2,5 m);
- corte da descarga: a camada na parede −z continua, mais grossa no começo do bocal;
- **outra suspeita: o Spin Lift (Magnus).** Para um grão que **rola** subindo pela
  parede (contato no lado −z, velocidade +y), a rotação é ω ∝ −x̂. Com a água mais
  rápida que o grão (u_rel = +y), a força de Magnus ∝ ω × u_rel = (−x̂) × ŷ = **−ẑ, contra
  a parede**. O mesmo vale para qualquer parede: o grão que rola numa camada lenta é
  empurrado contra a parede, o atrito o segura, e ele não volta para o núcleo. A camada
  se mantém sozinha. No CFD-DEM não resolvido, a camada-limite em volta do grão não é
  resolvida, e o Magnus de um grão rolando é questionável; muitos estudos de erosão em
  bombas o desligam;
- **E8:** a partir do estado atual, com Use Averaged Flow ligado, **desligar o Spin Lift
  Force** (mantendo Shear Lift e Drag Torque) e seguir até ~1,15 s. Critério: a taxa do
  `n_saiu` subir bem acima de ~6 grãos por passo.

**E7 até 1,15 s: o Use Averaged Flow desestabilizou o acoplamento.**
- o Spin Lift não pôde ser desmarcado sem reiniciar (só o Use Averaged Flow foi ligado, em 1,03 s);
- H em janelas de 0,025 s: desvio padrão 1,9 a 2,7 m até 1,075 s, depois **3,5 → 6,2 → 5,3 m**,
  com picos alternando de passo em passo entre **−9,5 e +17 m** a partir de ~1,10 s (~600
  passos depois da mudança). É o mesmo padrão de oscilação do acoplamento antes do E6;
- dentro de um passo (iterações internas em ~1,132 s), o H deriva sem convergir;
- `n_saiu` = 19.856 em 1,146 s: a taxa subiu de ~57 mil/s para ~85 mil/s entre 1,10 e 1,14 s
  e depois achatou. Um pouco da camada se soltou de uma vez, mas a saída continua muito
  abaixo dos 1,9e6/s injetados;
- leitura: com o fluxo médio do cluster, os grãos da camada passam a ver a água rápida de
  fora da camada de prismas. O arrasto sobre eles salta, a fonte de quantidade de movimento
  na água salta junto, e o acoplamento (URF 0,5) não aguenta;
- **decisão:** desligar o Use Averaged Flow. Para o Spin Lift sem reiniciar, ver se o nó
  Spin Lift Force aceita coeficiente Constante ou Field Function e zerar.

**⏸ Pausa (31/12/2026), onde paramos:** arquivo `bomba_areia_M1_TD.sim` em ~1,15 s. Próximo
passo: desligar o Use Averaged Flow, ver se o Particle Lift Coefficient do Spin Lift Force
(hoje em Sommerfeld) aceita Constant = 0 ou Field Function, e seguir até 1,25 s olhando a
inclinação do `n_saiu`, o ruído do H e o corte da descarga.

## 8. Caso de forma: partícula composite

O caminho mais simples é o método **Part**:
1. criar uma part com a forma de um grão de areia anguloso. Dá para gerar em Python
   como STL e importar;
2. em areia > Models, escolher Particle Shape **Composite Particles**;
3. em Composite Particles > Inputs, definir Method **Part** e escolher a part;
4. clicar com o direito em Composite Particles > **Update Properties**. O STAR preenche
   a forma com N esferas;
5. conferir em **Show Model**.

Cuidados com o composite:
- esferas pequenas reproduzem melhor as quinas, mas derrubam o passo do DEM. Comece com
  poucas esferas e aumente só se a forma ficar ruim;
- o tamanho do grão inteiro é ajustado pelo *Particle Template Scaling*, para ter o
  mesmo volume de uma esfera de 1 mm;
- o preenchimento pode sair assimétrico. Se isso importar, mude o número de esferas;
- funciona bem para formas convexas, como pedras e grãos;
- **Projected Property Resolution: 1 ou 2.** O padrão 0 calcula a área projetada de
  forma grosseira. Com arrasto importante, que é o nosso caso, o manual recomenda subir;
  o custo cresce com o valor;
- o modelo calcula a **Sphericity** sozinho, e o arrasto **Haider-Levenspiel** usa esse
  valor. Troque o Di Felice por ele no caso de forma;
- Moment of Inertia Scaling: deixe [1, 1, 1].

## PDFs que ainda faltam

1. two-grid: *Two-Grid* ou *Fluid-Particle Coupling Grid*, onde se define o tamanho
   da célula virtual;
2. *User-Defined Body Force*, se o Pressure Gradient não aparecer para DEM;
3. *Parcel Contact Coarse Grain Model Reference* (opcional; o básico já está nos tutoriais).

A confirmar no primeiro teste, sem PDF:
- a velocidade terminal de 1 grão (0,155 m/s).
