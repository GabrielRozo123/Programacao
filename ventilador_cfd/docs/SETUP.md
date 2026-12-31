# Ventilador centrífugo com voluta: CFD no STAR-CCM+

Projeto de geometria feito no Claude 3D Builds. Este documento guarda as especificações,
as verificações e o passo a passo no STAR (versão 2612).

## 1. Especificações

**Geometria**
- ventilador centrífugo com voluta (caixa espiral), simples aspiração;
- rotor de **D2 = 800 mm**, **12 pás aerofólio curvadas para trás**;
- dois STEP: a máquina completa e os domínios de fluido (ainda em revisão).

**Fluido e operação**

| Item | Valor | Origem |
|---|---|---|
| Fluido | ar a 20 °C, ρ = 1,204 kg/m³ | escolha do projeto |
| Rotação | 1500 rpm (157,08 rad/s) | ponto do artigo |
| Vazão | 7 m³/s (8,428 kg/s) | ponto do artigo |
| Pressão | 2000 Pa, **pressão total do ventilador** | ponto do artigo |

**Contorno:** entrada livre (ar vindo de um plenum, entrando pelo bocal) e saída para duto
reto: instalação **categoria B da ISO 5801**.

## 2. Verificações do ponto de projeto

| Grandeza | Valor |
|---|---|
| Velocidade periférica u2 = ω·r2 | 62,83 m/s |
| Mach na ponta | 0,183, então densidade constante |
| Boca de saída 587 × 440 mm | A = 0,2583 m², Dh = 0,503 m |
| Velocidade média na saída | 27,1 m/s |
| Pressão dinâmica na saída | 442 Pa |
| **Pressão estática do ventilador** | **~1558 Pa** (= 2000 − 442) |
| Coeficiente de vazão φ = Q / (π/4·D2²·u2) | 0,222 |
| Coeficiente de pressão ψ = 2Δpt / (ρ·u2²) | 0,842 |
| Rotação específica ωs = ω·√Q / (Δpt/ρ)^0,75 | 1,60 |
| Potência útil Q·Δpt | 14,0 kW |
| Torque esperado (η ≈ 0,8) | ~111 N·m |
| Reynolds u2·D2/ν | 3,3e6 (turbulento) |
| Frequência de passagem das pás | 300 Hz |
| Δt para 1° por passo | 1,1111e-4 s |

φ ≈ 0,22 e ψ ≈ 0,84 estão na faixa típica de ventiladores centrífugos com pás aerofólio
curvadas para trás, e ωs = 1,6 também. O ponto do artigo é coerente.

**Cuidado na comparação:** 2000 Pa é a pressão **total** do ventilador (ISO 5801:
p_f = p_t2 − p_t1). Com entrada livre, p_t1 = pressão do plenum. Comparar com a média
mássica da pressão total na boca de saída menos a do plenum, nunca com a estática.

## 3. Estratégia (a confirmar com os procedimentos)

1. MRF permanente, em vários pontos de vazão, para a curva Δp × Q e a eficiência;
2. malha deslizante no ponto de projeto, para pulsação, torque e vídeo;
3. opcional: usar a curva numa Blower Interface, num modelo de sistema.

Modelos simplificados do manual (Fan Interface, Blower Interface, Fan Momentum Source)
precisam da curva conhecida e não modelam as pás; só entram na etapa 3.

## 4. Definições de pressão do manual (Fan Pressure Components, Fan Configurations)

- **Pressão total do ventilador:** p_tF = p_t2 − p_t1;
- **pressão dinâmica do ventilador:** p_dF = pressão dinâmica média na saída;
- **pressão estática do ventilador:** p_sF = p_tF − p_dF.

O nosso caso (plenum a montante, duto a jusante) é a configuração **Forcing Fan** do manual,
a categoria B da ISO 5801. Nela, a dinâmica a montante é zero, e

    p_sF = p_tF − p_d2 = p_s2 − p_t1 ≈ 2000 − 442 ≈ 1558 Pa

Isso é exatamente a definição **Standard** da curva no STAR (estática a jusante menos total a
montante). A outra opção, **Static to Static**, serve para o ventilador com dutos nos dois
lados. Se a curva do MRF alimentar depois uma Blower Interface, ela deve ser exportada como
p_sF × Q, com o tipo **Standard**.

**Relatórios no CFD** (a definir os nomes):
- p_t1: média mássica da pressão total na fronteira do plenum (ou na boca do bocal);
- p_t2 e p_s2: média mássica da pressão total e média por área da estática na boca de saída
  (flange, 587 × 440 mm);
- p_tF = p_t2 − p_t1 e p_sF = p_s2 − p_t1;
- eficiência total η = Q·p_tF / (M·ω) e estática η_s = Q·p_sF / (M·ω).

Lembretes do manual da Fan Interface: o lado 0 é a montante (se invertido, a vazão sai
negativa), e as pressões devem ser lidas nas fronteiras da própria interface.

## 5. Curva do ventilador no STAR (para a etapa 3)

Do manual (Fan Interface Properties, Fan Curve Type, Table, Polynomial):
- **Fan Curve Type:** Table (padrão) ou Polynomial (por intervalos, com coeficientes e expoentes
  livres). Para a curva do MRF, usar **Table**, com os pontos Δp × Q que sairem das rodadas;
- **Method (variável de entrada):** Local Velocity (padrão), Mass Average Velocity, **Volumetric
  Flow Rate** ou Mass Flow Rate. Para nós, **Volumetric Flow Rate**: um único Δp por vazão, igual
  à forma como a curva foi levantada. O Mass Average Velocity é o único não linearizado e o menos
  robusto;
- **Pressure Rise:** **Standard** (estática a jusante menos total a montante). Exigência do
  manual: a curva **mais a pressão dinâmica** precisa ser decrescente com a vazão. Conferir isso
  nos pontos do MRF, principalmente na região de baixa vazão, onde a curva de centrífugo pode ter
  um trecho instável (subindo);
- a tabela é interpolada linearmente e, **fora da faixa, usa o valor do extremo**. Levantar pontos
  que cubram toda a faixa de uso do modelo de sistema;
- **Data Rotation Rate × Operating Rotation Rate:** o STAR escala a curva pelas leis dos
  ventiladores. Com a curva a 1500 rpm, dá para simular o sistema em outras rotações sem rodar
  o MRF de novo (também há escala com a temperatura);
- a curva também pode ser aplicada direto numa **Stagnation Inlet** ou **Pressure Outlet**, como
  salto de pressão (sem swirl). Serve para um modelo de sistema bem simples, sem interface.

**Decisão sobre a Blower Interface:** não entra no estudo principal. Com as pás modeladas
(MRF e malha deslizante), ela não é necessária. Fica como etapa 3 opcional, só se quisermos
mostrar a curva do MRF usada num modelo de sistema. Notas dos últimos PDFs, para esse caso:
swirl na saída só para impeller (no centrífugo, não); Fan Verbosity On imprime o ponto de
operação a cada iteração; escala por temperatura com Data Temperature; orientação manual
(Reverse Contacts) quando a interface fica dentro da mesma região.

## 6. Rotação do rotor (Motion Specification e Direct Rotating Motion)

Duas formas de girar uma região no STAR 2612:
- **Motion Specification:** `Tools > Motions > New > Rotation`, depois atribuída à região em
  `Physics Values > Motion Specification`. Ao criar a Rotation, o STAR cria junto um
  **Reference Frame** só de leitura. **É a escolha do projeto**, porque serve às duas etapas:
  - **MRF permanente:** região com Motion = **Stationary** e Reference Frame = o frame da
    Rotation (a malha fica parada, o referencial gira);
  - **malha deslizante:** Implicit Unsteady, região com Motion = **Rotation** e Reference
    Frame = Laboratory;
- **Direct Rotating Motion:** a rotação vai direto na região (eixo, origem, rotação), com
  subgrupos por parte. Exige Implicit Unsteady e é incompatível, entre outros, com Blower
  Interface, Mixing Plane e Lagrangian Multiphase. Não usar aqui.

Valores: rotação **1500 rpm** (157,08 rad/s), eixo e origem do STEP (eixo do rotor). O sentido
de giro sai da geometria: com pás curvadas para trás, a ponta da pá fica atrás no sentido de
giro. Conferir com a regra da mão direita antes da primeira rodada. Superposing Motions não
se aplicam.

**Propriedades da Rotation (Rigid Motion Models Reference):**
- **Rotation Specification = Rotation Rate** (padrão): rotação escalar mais o eixo
  (Direction e Origin, no Coordinate System da Rotation). É o que usamos: 1500 rpm;
- a Rotation Rate aceita **expressão invariante no espaço** (só função do tempo). Não é
  necessária aqui, porque o transiente parte do MRF já na rotação final;
- outras opções (Rotation Angle, Angular Velocity, Euler Angles) e as motions Trajectory e
  Rotation and Translation não se aplicam ao ventilador;
- **Managed Coordinate Systems:** sistemas de coordenadas que giram com o rotor. Útil para
  um sistema local preso ao rotor, por exemplo para monitorar a carga numa pá.

## 7. Tutorial "Moving Reference Frames: Rotating Fan" × o que vamos fazer

O tutorial mostra o caminho no STAR, mas as escolhas dele são simplificações de tutorial.

| Item | Tutorial | Nosso caso | Por quê |
|---|---|---|---|
| Regime | Steady | Steady (MRF), depois Implicit Unsteady | igual na etapa 1 |
| Material e densidade | Gas, Constant Density | igual, ρ = 1,204 kg/m³, μ = 1,81e-5 Pa·s | Mach 0,18 |
| Escoamento | Segregated Flow | igual | incompressível, baixo Mach |
| Turbulência | Realizable k-ε Two-Layer | **k-ω SST (Menter)**, All y+ | descolamento nas pás e na lingueta, e pontos fora do projeto (curva inteira); é a prática em turbomáquinas |
| Referencial | `Tools > Reference Frames > New > Rotating`, atribuído à região | `Tools > Motions > New > Rotation`, região Stationary no frame dela | o mesmo objeto serve depois ao transiente; para o MRF puro, as duas formas são equivalentes |
| Entrada | Velocity Inlet 5 m/s | **Mass Flow Inlet no contorno do plenum** (8,428 kg/s no projeto) | impõe Q direto; no plenum grande a velocidade é baixa e o perfil não importa |
| Saída | não mostrado | **Pressure Outlet 0 Pa** no fim do duto (~5 Dh) | a pressão do ventilador sai das médias, não do valor imposto |
| Paredes | eixo na região estacionária com Rotation Rate | conferir **cada parede**: rotativas (pás, disco, coroa, cubo, eixo) giram; paredes da carcaça e do bocal dentro da região do rotor ficam paradas em absoluto | o padrão do STAR é "parado em relação à malha" |
| Condição inicial | k = 1,5 J/kg, ε = 150 m²/s³ | Intensity 5% + Viscosity Ratio 10; considerar **Grid Sequencing Initialization** | valores do tutorial são do caso dele |
| Solver | rampa linear de URF (velocidade 0,5→padrão, pressão 0,2→padrão em 200 iter.), AMG 0,05 | pode usar a rampa no início | ajuda a partida |
| Parada | 600 iterações fixas | **critério por monitores**: Δp_t, torque e η estáveis (Asymptotic Limit) e resíduos caindo | 600 iterações não garante nada |

**Cuidados próprios do MRF com voluta (frozen rotor):**
- o resultado depende da posição das pás em relação à lingueta. Rodar o ponto de projeto em 2 ou
  3 posições do rotor (por exemplo 0°, 10° e 20°, já que o passo é 30°) e ver a dispersão, ou
  usar o MRF só como partida para o transiente;
- fora do projeto, principalmente em baixa vazão, o MRF pode oscilar sem convergir. Nesse caso,
  médias das últimas iterações, ou transiente;
- a interface rotor/estator deve ficar a meio caminho entre o bordo de fuga e a lingueta, sem
  cortar a folga do bocal pela metade.

## 8. Tutorial "Rigid Body Motion: Rotating Fan" (transiente a partir do MRF)

O tutorial reaproveita o `.sim` do MRF:
1. Physics: desmarcar Steady e marcar **Implicit Unsteady**;
2. `Tools > Motions > New > Rotation`: Rotation Rate (no nosso caso 1500 rpm) e Rotation Axis;
3. região do rotor: `Motion Specification > Motion = Rotation`; o Reference Frame volta sozinho
   para o Laboratory;
4. relatório **Moment** nas pás, com monitor em **Trigger = Iteration**, para ver a convergência
   dentro do passo; os demais monitores e cenas em **Trigger = Time Step**, e plots contra
   Physical Time;
5. a pressão na entrada oscila com o período de passagem das pás (no tutorial, 1/12 de volta).

O que o tutorial não diz e vamos definir:
- **Δt = 1,1111e-4 s (1° por passo)**, 2nd-order, ~10 iterações internas (conferir pelo Moment
  por iteração, como na bomba);
- passagem das pás a **300 Hz = 30 passos**; uma volta = 0,04 s = 360 passos;
- rodar até o torque e a Δp ficarem **periódicos** (tipicamente 5 a 10 voltas a partir do MRF) e
  tirar **médias por volta** das últimas 2 ou 3 voltas para comparar com o MRF e com o artigo;
- se usarmos a Rotation de `Tools > Motions` já no MRF, os passos 2 e 3 viram só trocar a região
  de "Stationary no frame da Rotation" para "Rotation no Laboratory".

## 9. Conferência dos STEP (31/12/2026)

Arquivos: `ventilador_800_dominios_cfd.step` (4 sólidos de fluido) e `ventilador_800_maquina.step`
(40 sólidos: impulsor, voluta, bocal, eixo, mancais, motor, base, tela de entrada etc.). Unidade mm,
gerados pelo Open CASCADE 7.9. **Todos os sólidos válidos, sem sobreposição entre os domínios** e
**todas as faces nomeadas**.

| Domínio | Volume | Faces nomeadas |
|---|---|---|
| FLUIDO_ROTOR | 0,207 m³ | PA_01 a PA_12, DISCO_FRONTAL, DISCO_FRONTAL_COSTAS, DISCO_TRASEIRO, DISCO_TRASEIRO_COSTAS, CUBO, ROTOR_BORDA, EIXO_ROTOR, INT_ROTOR_VOLUTA |
| FLUIDO_VOLUTA | 0,687 m³ | BOCAL, LINGUETA, VOLUTA_COSTADO, VOLUTA_PAREDE_FRONTAL, VOLUTA_PAREDE_TRASEIRA, EIXO_VOLUTA, INT_ROTOR_VOLUTA, INT_ENTRADA_VOLUTA, INT_VOLUTA_SAIDA |
| FLUIDO_ENTRADA (plenum) | 7,276 m³ | INLET, PLENUM_LATERAL, PLENUM_FUNDO, BOCAL, INT_ENTRADA_VOLUTA |
| FLUIDO_SAIDA (duto) | 0,643 m³ | DUTO_SAIDA, OUTLET, INT_VOLUTA_SAIDA |

As áreas das interfaces batem dos dois lados (2,3409 / 0,2359 / 0,2571 m²).

**Geometria medida**
- **eixo de rotação = y**, origem (0, 0, 0). O ar entra por −y e o duto de saída corre em +z, do
  lado +x;
- rotor: D2 = 800 mm (ROTOR_BORDA em R 400); largura de saída b2 = 200 mm (disco traseiro em
  y = 0, coroa em y ≈ −200); bordo de ataque em r ≈ 293 mm (D1/D2 ≈ 0,73); coroa cônica;
  cubo com nariz esférico;
- bocal de entrada: boca em sino (toro de r 274 a 404 mm) no plenum e garganta R 274 mm
  (D 548 mm, velocidade média ~29,7 m/s); ponta do bocal em y = −306;
- **folga bocal/coroa:** bocal externo R 277, lábio da coroa R 281, ou seja **4 mm radiais**, com
  ~10 mm de sobreposição axial (vedação tipo encaixe);
- **folga da lingueta:** 63,7 mm até a ponta das pás (8% de D2), lingueta com raio de 40 mm;
- voluta com largura de 440 mm (2,2 b2); parede traseira em y = 66, frontal em y = −374/−379;
- **boca de saída 584,2 × 440 mm (A = 0,2571 m²)**, não 587 × 440: V = 27,2 m/s,
  p_d2 ≈ 446 Pa e **p_sF esperada ≈ 1554 Pa**;
- plenum cilíndrico R 1200 mm (3 D2), de y = −2160 a −560: INLET é o disco do fundo (4,52 m²;
  8,43 kg/s dão ~1,5 m/s); lateral e fundo (onde está o sino) são paredes;
- duto de saída de z = 800 a 3300 mm (2,5 m ≈ 5 Dh).

**Interface rotor/voluta (INT_ROTOR_VOLUTA):** disco em y = −300 (6 mm depois da ponta do bocal),
cilindro R 279 de y = −345 a −300 (**no meio da folga de 4 mm, 2 mm de cada lado**), plano em
y = −345, cilindro R 432 (32 mm além da ponta das pás, a meio caminho da lingueta em R 463,7) e
plano em y = 58 (8 mm antes da parede traseira). A região do rotor inclui as cavidades atrás da
coroa e do disco traseiro.
- corrigindo a nota da seção 7: passar a interface pelo meio da folga é uma prática comum
  (como em anéis de desgaste de bombas), porque ali as superfícies são cilíndricas e a malha
  desliza sem distorcer. O custo é a malha: cada meia folga de 2 mm precisa de ~5 células
  (~0,4 mm) e tamanhos parecidos dos dois lados da interface.

**Sentido de giro:** pás curvadas para trás, com o bordo de ataque em θ ≈ 38° e o de fuga em
θ ≈ 6° (θ = atan2(z, x)). A ponta fica para trás quando o rotor gira de +x para +z, o mesmo
sentido em que a voluta abre para o duto (+z no lado +x). **Portanto ω aponta para −y: no STAR,
eixo [0, −1, 0] com +1500 rpm** (ou [0, 1, 0] com −1500 rpm).

**Paredes que giram fora da região do rotor:** **EIXO_VOLUTA** (o trecho do eixo entre y = 58 e
66, na região da voluta) precisa de Tangential Velocity = Rotation Rate, como o "under-shaft" do
tutorial. **Paredes paradas na região do rotor:** nenhuma; todas as paredes do FLUIDO_ROTOR são
do impulsor ou do eixo.

**Na máquina, sem equivalente no CFD:** TELA_ENTRADA (tela de proteção na boca do sino, em
y = −571 a −560). Para a categoria B da ISO 5801, o ensaio é sem tela; se quiser incluí-la, como
meio poroso ou salto de pressão.

## 10. Visualização: Volume Rendering (tutorial Steckler Room)

Passos do tutorial: (1) ajustar a field function e a unidade do escalar; (2) **Derived Parts >
New > Resampled Volume** (Input Parts, Cell Size to Voxel Ratio, Minimum Voxel Size, Preview para
ver a contagem de voxels; recomendado 1 a 10 milhões); (3) **Tools > Color Maps > New**, com
pontos de cor em RGB; (4) na cena, esconder o escalar normal e ligar o **Resampled Volume Scalar**
com Representation = Volume Mesh; (5) cópia do color map com **pontos de opacidade** para deixar
transparente a faixa sem interesse.

Plano para o ventilador (depois da solução):
- escalar: **velocidade absoluta** (0 a ~70 m/s; u2 = 62,8 m/s); alternativas: pressão total,
  vorticidade ou Q-criterion;
- Input Parts: FLUIDO_ROTOR, FLUIDO_VOLUTA, FLUIDO_SAIDA e, se quiser o sino, só a parte do
  plenum perto do bocal (o plenum inteiro tem 7,3 m³ de ar quase parado);
- voxels: o volume sem o plenum é ~1,5 m³. Com voxel mínimo de 6 a 8 mm, fica entre 3 e 7
  milhões, o que cabe na RTX 3050 (6 GB);
- opacidade: zero abaixo de ~15 m/s (ar calmo transparente), subindo até ~0,8 nos jatos acima
  de ~50 m/s (saída do rotor, lingueta, núcleo do duto). Cores parecidas em luminosidade, como
  no tutorial, para a mudança ser visível;
- o STEP da máquina entra como peça só de visualização, para o Path Tracing.

## 11. Visualização: Studio Scene com Path Tracing (tutorial do carro)

Passos do tutorial: **Scenes > New > Studio**; em Scene/Plot, **New Displayer** com as parts;
Style = **Studio Material (Per-Part)** e Representation = Geometry; **Tags** (Automation > Tags)
para agrupar superfícies e aplicar um material de uma vez (Tools > Rendering Materials > Studio,
com filtro "Tag Contains"); **Set Material for Part(s)** clicando na peça; arrastar derived parts
(plano, streamlines) para a cena e escolher o campo (Velocity > Lab Reference Frame > Magnitude);
Scalar Range automático ou Custom; streamlines com material emissivo (Lights > Blue LED, Emission
intensity ~15) mantendo o gradiente de cor no **Surface Finish**.

Plano para o ventilador:
- importar o STEP da máquina como parts só de visualização (sem região e sem malha);
- tags: `metal_pintado` (voluta, base, pedestais, selas), `aco_inox` (eixo, acoplamento,
  prisioneiros), `motor`, `rotor` (impulsor), `borracha` (amortecedores), `tela` (tela de entrada);
- voluta com corte ou parcialmente transparente para mostrar o escoamento dentro;
- streamlines saindo do plenum, coloridas pela velocidade absoluta, com material emissivo;
- combinar com o Volume Rendering da seção 10, conferindo o limite de 6 GB da RTX 3050
  (reduzir a qualidade durante a interação e deixar refinar parado).

Imagem final: Studio Scene > **Rendering Quality = Very High** e esperar ≥ 30 s sem mexer (mover
a cena reinicia o refinamento). Para o post, exportar a imagem com a cena parada.

## 12. Física configurada (`vent_01_fisica.sim`)

- continuum: 3D, Steady, Gas (ρ 1,204; μ 1,813e-5), Segregated, Constant Density, SST k-ω,
  All y+; condição inicial com intensidade 0,05 e razão de viscosidade 10;
- `Tools > Motions > Rotation`: 1500 rpm, eixo [0, −1, 0], origem 0;
- FLUIDO_ROTOR: Motion = Stationary, Reference Frame = ReferenceFrame for Rotation (MRF);
- EIXO_VOLUTA: Reference Frame Specification = **Local Reference Frame** → ReferenceFrame for
  Rotation, Tangential Velocity = Fixed (gira com o rotor, eixo e sinal vêm do frame);
- INLET: Mass Flow Inlet 8,428 kg/s (I = 0,01, razão 10); OUTLET: Pressure Outlet 0 Pa;
- interfaces: 3 Internal Interfaces em boundary-mode.

## 13. Malha M1 (plano)

Uma Automated Mesh com as 4 parts (malha conforme nos contatos): Surface Remesher, Polyhedral
Mesher e Prism Layer Mesher.

| Controle | Valor |
|---|---|
| Base Size | 8 mm |
| Target Surface Size (padrão) | 100% (8 mm); Minimum 6,25% (0,5 mm) |
| Surface Curvature | 48 pontos por círculo |
| **Surface Proximity** | 4 pontos no gap (refina sozinho a folga de 4 mm e o lábio) |
| Volume Growth Rate | Slow |
| Prismas padrão (paredes paradas) | 6 camadas, 1ª 0,3 mm, total 4 mm (y+ ~30 a 100, lei de parede) |

Controles por superfície (tabela final, M1):

| Controle | Superfícies | Tamanho | Prismas (camadas / stretching / total) |
|---|---|---|---|
| `pas` | PA_01 a PA_12, ROTOR_BORDA, LINGUETA | 2,5 mm | 15 / 1,22 / 2,5 mm (1ª 0,029 mm) |
| `discos` | DISCO_TRASEIRO, CUBO | 4 mm | 15 / 1,22 / 2,5 mm |
| `folga` | DISCO_FRONTAL, BOCAL (voluta e plenum) | 4 mm (a proximidade refina a folga) | 8 / 1,3 / 1,0 mm (1ª 0,042 mm) |
| `costas` | DISCO_FRONTAL_COSTAS, DISCO_TRASEIRO_COSTAS, EIXO_ROTOR, EIXO_VOLUTA | 6 mm | padrão |
| `interfaces` | INT_ROTOR_VOLUTA, INT_ENTRADA_VOLUTA, INT_VOLUTA_SAIDA (os dois lados) | 6 mm | desligados |
| `plenum` | INLET, PLENUM_LATERAL, PLENUM_FUNDO | 40 mm | desligados |
| `duto` | DUTO_SAIDA | 12 mm | padrão |
| `saida` | OUTLET | 12 mm | desligados |
| (padrão) | VOLUTA_COSTADO, VOLUTA_PAREDE_FRONTAL, VOLUTA_PAREDE_TRASEIRA | 8 mm | 6 / 1,3 / 4 mm (1ª 0,31 mm) |

**Prismas no STAR 2612:** os Prism Layer Controls pedem número de camadas, **Stretching** (razão
entre camadas) e Total Thickness; a 1ª camada sai da conta t1 = T·(r − 1)/(rⁿ − 1).

| Conjunto | Camadas | Stretching | Total | 1ª camada | Última |
|---|---|---|---|---|---|
| Padrão (paredes paradas) | 6 | 1,3 | 4 mm | 0,31 mm | 1,16 mm |
| Pás, ROTOR_BORDA, LINGUETA, discos internos, cubo | 15 | 1,22 | 2,5 mm | 0,029 mm | 0,47 mm |
| Folga de 4 mm: BOCAL e DISCO_FRONTAL (lábio) | 8 | 1,3 | 1,0 mm | 0,042 mm | 0,26 mm |

Na folga, cada lado tem só 2 mm até a interface, por isso o total de 1 mm. Gap Fill Percentage
(25%) e Minimum Thickness Percentage (10%) ficam no padrão.

Controles de volume (formas): cilindro em volta do rotor e da lingueta com 6 mm, se o crescimento
a partir das superfícies não bastar. Estimativa inicial: 6 a 10 milhões de células.

Plano de independência de malha para a divulgação: M1 (base), M2 (tamanhos ÷ 1,4) e M3 (÷ 2) no
ponto de projeto, comparando Δp_t, torque e η (GCI).

**Turbomachinery Mesh (hexa estruturada alinhada ao escoamento): não serve aqui.** O manual a
restringe a **pás axiais**, com um canal entre pás e superfícies periódicas que "flutuam" na
malha, e superfícies de entrada, saída, cubo e coroa do canal. Não aceita bordo de fuga rombudo
(o nosso é cortado em R 400, dentro da ROTOR_BORDA). O ventilador é radial, com voluta e 360°.
Aproveitar só a dica de superfície: **Curvature Deviation Distance** (Enable Curvature Deviation
Distance, desvio de ~0,05 mm nas pás) para não facetar o aerofólio.

**Malha M1 gerada (31/12/2026):** 16,27 milhões de células (76,4 M faces, 52,1 M vértices), em
508 s de parede.

| Região | Células |
|---|---|
| FLUIDO_ROTOR | 8,03 M |
| FLUIDO_VOLUTA | 7,45 M |
| FLUIDO_SAIDA | 0,40 M |
| FLUIDO_ENTRADA | 0,38 M |

Qualidade: malha topologicamente válida, sem volume negativo; **Face Validity = 1 em 100%** das
células; Volume Change mínimo 8,4e-3 (uma célula abaixo de 1e-2; 3,4% entre 1e-2 e 1e-1, o resto
acima de 0,1). Acima da estimativa (6 a 10 M), puxada pela taxa de crescimento Slow, pela
proximidade e pelos prismas finos do rotor.

Independência de malha, revista: com M1 em 16 M, a malha mais fina viável na WS7 (63 GB) é a
própria M1. O estudo usa malhas mais grossas: M1 (16 M), M1c (tamanhos × 1,3, ~7,5 M) e M1cc
(× 1,3², ~3,5 M), com GCI no ponto de projeto.

Zooms da M1: prismas contínuos nas pás (inclusive no bordo de ataque) e na lingueta; na folga de
4 mm, prismas finos nos dois lados (bocal e lábio da coroa) e várias células poliédricas de
~0,3 a 0,5 mm no meio, com a interface conforme. O núcleo do bocal e o olho do rotor ficam com
~8 mm (escoamento uniforme); candidato a refino de volume na M2, se necessário.

## 14. Relatórios do MRF

| Relatório | Tipo | Superfície | Campo |
|---|---|---|---|
| `pt1` | Mass Flow Averaged | INLET | Total Pressure |
| `pt2` | Mass Flow Averaged | INT_VOLUTA_SAIDA (lado do duto, a flange) | Total Pressure |
| `ps2` | Surface Average | INT_VOLUTA_SAIDA (lado do duto) | Pressure |
| `m_out` | Mass Flow | OUTLET | — |
| `M_rotor` | Moment, eixo [0, −1, 0], origem 0 | todas as paredes do FLUIDO_ROTOR | — |
| `dpt` | Expression | — | `${pt2Report} - ${pt1Report}` |
| `dps` | Expression | — | `${ps2Report} - ${pt1Report}` |
| `P_eixo` | Expression | — | `-${M_rotorReport}*157.08` |
| `eta_t` | Expression | — | `7*${dptReport}/${P_eixoReport}` |
| `eta_s` | Expression | — | `7*${dpsReport}/${P_eixoReport}` |

Valores esperados no projeto: dpt ≈ 2000 Pa, dps ≈ 1554 Pa, M_rotor ≈ −110 N·m (η ≈ 0,8).
Critério de parada: Asymptotic Limit em dpt, M_rotor e eta_t, mais resíduos caindo; máximo de
3000 iterações.

**Lição (relatórios em interface):** com interface em boundary-mode, o STAR move as faces da
boundary original (`INT_VOLUTA_SAIDA`) para a boundary de interface
(`INT_VOLUTA_SAIDA [FLUIDO_SAIDA/FLUIDO_VOLUTA]`). A original fica vazia, e uma média ponderada
pela vazão nela dá divisão por zero ("Non-finite value… Report: pt2"). **Relatórios em
interfaces sempre na boundary com colchetes.** Corrigido em pt2 e ps2; dpt passou a ler
~1555 Pa no início da rodada (rodada reiniciada).

Primeiras iterações do MRF: resíduos caindo, M_rotor de −922 para −128 N·m em 19 iterações
(sinal certo, sentido de giro confirmado), refluxo transitório no OUTLET.

## 15. Primeiro MRF no ponto de projeto (M1, rodada reiniciada)

Na iteração 338: **dpt = 1564 Pa**, **M_rotor = −87,2 N·m** (P_eixo = 13,7 kW), **eta_t = 0,799**.
Resíduos: continuidade ~9e-3 (patamar desde ~290), momentos ~2e-3 a 4e-3, k ~7e-3. O refluxo no
OUTLET sumiu. dpt estável em ±5 Pa nas últimas ~60 iterações; o torque ainda deriva ~0,015 N·m
por iteração.

Leitura:
- a eficiência bate com o esperado (~0,8), mas a pressão total fica **~22% abaixo dos 2000 Pa** do
  artigo, porque o rotor faz menos trabalho: torque de 87 N·m contra ~110 esperados;
- Euler: cu2 = M/(ṁ·r2) = 25,9 m/s, ou seja, ρ·u2·cu2 ≈ 1960 Pa de trabalho ideal; com 1564 Pa, a
  eficiência "hidráulica" fica ~0,80, coerente;
- ângulo de saída das pás medido no STEP (linha média a meia altura, r 340 a 392 mm): β2 ≈ 25° a
  32° em relação à tangente (a estimativa oscila por causa da espessura do aerofólio). Com
  escorregamento de Wiesner (12 pás) e cm2 = 13,9 m/s: β2 = 25° dá cu2 ≈ 26 m/s (igual ao CFD) e
  β2 = 32° dá ≈ 33 m/s. Hipótese principal: a geometria gerada tem β2 efetivo menor que o do
  ventilador do artigo; não é necessariamente erro do CFD;
- conferências pendentes: dps (deve dar ~1118 Pa se pt2 for mesmo a total), m_out = −8,428 kg/s,
  convergência pelos critérios e sensibilidade à posição do rotor (frozen rotor).

Conferências: **m_out = 8,426 kg/s** (o imposto é 8,428) e **dps = 972 Pa**. A diferença
dpt − dps = 592 Pa é maior que a dinâmica pela velocidade média (446 Pa): o perfil na flange não
é uniforme (jato da voluta), com fator de energia cinética ~1,33. Logo o pt2 lê mesmo a total.
- pela ISO 5801, a pressão dinâmica do ventilador é a convencional, pela velocidade média:
  **p_sF = p_tF − 446 Pa ≈ 1118 Pa**. O dps (estática média por área) fica como informação
  complementar;
- **decisão: manter a geometria como está** e caracterizar este ventilador (a curva dele), em vez
  de perseguir os 2000 Pa do artigo.

Próximos passos: convergir o ponto de projeto pelos critérios; conferir y+; sensibilidade à
posição do rotor (0°, 10°, 20°); curva com Q = 4, 5, 6, 7, 8 e 9 m³/s (ṁ = 4,816; 6,020; 7,224;
8,428; 9,632; 10,836 kg/s); estudo de malha (M1c, M1cc) no ponto de projeto.

**Decisão (31/12/2026):** sem estudo de malha. O objetivo é divulgação no LinkedIn, com
credibilidade para o público da indústria. Ficam: convergência pelos monitores, y+ nas pás,
checagem de Euler, a curva Δp × Q e η × Q e, depois, o transiente para imagens e vídeo. A
sensibilidade à posição do rotor fica opcional (uma rodada extra, se houver tempo).
