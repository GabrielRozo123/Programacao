# 03 — Pendências e perguntas ao cliente

> Log datado. Cada resposta recebida entra aqui com data e é propagada para o doc temático.

---

## 🔴 BLOQUEANTE — sem isto não há estudo

### 1. Vazão mássica de O₃ de cada cenário de liberação
**Tudo escala com ela** (§1 do `02`). Sem esse número, o estudo produz campos relativos,
não concentrações.

| caminho | o que precisamos |
|---|---|
| Exaustores | vazão do ventilador × concentração de O₃ no ar interno |
| PSVs | vazão de alívio na pressão de set, e duração do sopro |
| Off-gás | vazão da corrente × concentração de O₃ |

### 2. Concentração de O₃ na corrente liberada
Em branqueamento, o gerador entrega tipicamente **6 a 14 % em massa de O₃ em O₂**.

Isso importa por dois motivos:
- se a liberação for essa mistura, o jato **na fonte** é levemente denso (O₂ tem MM 32 contra
  29 do ar) e com momento alto a 10 bar — o **campo próximo** pode precisar de tratamento
  diferente do campo distante, mesmo com o escalar sendo passivo longe dali
- define a conversão entre vazão da corrente e vazão de O₃

---

## 🟠 Define premissas da Etapa 2

### 3. Dados meteorológicos — com timestamp horário
O portal mostrado na reunião (Zeus Agro) tem série horária de 01/01/2026 a 28/08/2026.
Precisamos de **velocidade + direção + hora do dia**, porque a **estabilidade atmosférica** se
infere disso (Pasquill-Turner). Se houver **cobertura de nuvens** ou **radiação solar**, melhor
ainda — o portal mostrava uma caixa "Radiação solar" desmarcada.

> Sem estabilidade, o estudo perde o cenário que governa — fator de 9× em vazão de fonte
> (§3 do `02`).

### 4. Rugosidade / uso do solo no entorno
A planta é sítio industrial, mas o entorno da LD Celulose é agrícola. **Distâncias mudam de
2 a 4×** conforme a escolha (§4 do `02`). Precisamos definir com o cliente o raio a partir do
qual o terreno deixa de ser industrial.

### 5. Os limiares de 0,2 e 0,5 ppm são instantâneos ou média em janela?
Muda o pós-processamento: campo médio vs percentil de uma série. **[A CONFIRMAR]** com a
equipe de segurança.

---

## 🟡 Dados de equipamento

### 6. Folha de dados dos exaustores contínuos — pedido do Marcus
Para modelar a interface de ventilação. **O que muda o resultado não é a vazão:**

| dado | por que importa |
|---|---|
| vazão (m³/h) | diluição na saída |
| **⭐ direção da descarga** | vertical para cima vs grelha horizontal **muda tudo** |
| **⭐ altura acima do solo** | de 5 para 15 m o pico no solo cai 9× (§5 do `02`) |
| diâmetro / área de saída | velocidade de saída → plume rise e downwash |
| curva vazão × pressão | permite o exaustor responder à contrapressão do vento |

### 7. Exaustores de emergência (2 un., disparam a 0,2 ppm)
Mesma folha de dados. **São cenário próprio**, não variação — mudam vazão *e* ponto de emissão.

### 8. PSVs
Cota exata (o ponto mais alto do prédio), diâmetro de saída, direção da descarga, pressão de
set e vazão de alívio. Se descarregam para chaminé ou direto para a atmosfera.

---

## 🟢 Geometria e contexto

### 9. Modelo 3D da planta — ✅ recebido em 15/10 (montagem completa, Solid Edge)
Veio a **planta inteira** (inclui guindastes e estacas). Critérios de limpeza em
`05_limpeza_CAD_criterios.md`. Para executar a limpeza, falta confirmar com o cliente:
- **onde está o prédio de O₃ e os 4 exaustores** dentro da montagem (nomes das ocorrências);
- se os **guindastes** são só de montagem (temporários) — esperado: sim, removê-los;
- **cota do solo acabado** (para cortar tudo que está abaixo);
- se possível, a **lista de peças (BOM)** exportada em Excel — acelera a classificação.

**19/10 — o `.x_t` enviado veio sem geometria** (só a árvore; modelo em coordenadas da planta, fora
do limite de 1 km do Parasolid). Mensagem sugerida ao cliente:

> Recebemos o modelo, obrigado. O arquivo .x_t chegou só com a estrutura da montagem, sem os
> sólidos — o modelo está em coordenadas da planta, muito longe da origem, e o formato Parasolid
> descarta a geometria nesse caso. Vocês conseguiriam exportar a partir do software de projeto
> (AVEVA/E3D ou o que gerou o Navisworks), em STEP ou Parasolid, **só a área do prédio de ozônio
> (1219) e as estruturas num raio de ~300 m**, **sem tubulação, internos e acessórios**, com a
> origem transladada para perto do prédio de ozônio (e nos informando o vetor de translação)?
> Também precisamos da **cota do piso acabado** e da confirmação de que os guindastes do modelo são
> temporários.

### 10. Onde estão as pessoas
Áreas ocupadas, passarelas, salas de controle e **tomadas de ar de HVAC**. O critério do
estudo é exposição humana; sem esse mapa, os contornos não viram recomendação.

### 11. Sensores existentes
Posição e tipo dos que já estão instalados. O entregável é "onde instalar" — melhor saber o
que já existe antes de recomendar.

---

## ⭐ Perguntas consolidadas — 20/10/2026 (antes de montar o CFD)

### Para o cliente (via Marcus)
**A. Fonte (bloqueia os cenários)**
1. Vazamento na alimentação dos misturadores (o caso da trinca): vazão de O₃ estimada [kg/h] — um valor típico e um
   pior caso — e a concentração de O₃ na corrente (% em massa em O₂).
2. Nesse vazamento, quais exaustores ligam (910/920, 930/940 ou todos), em quanto tempo e com que lógica
   (detector a 0,2 ppm?). Quais operam continuamente em operação normal?
3. As PSVs dos geradores (topo dos 1219-20-110/210/310): descarregam dentro do prédio ou para fora? Pressão de set e
   vazão de alívio.
4. Os desenhos CVC00P0015–P0018 (tabela de características técnicas) — para confirmar vazão e condição de operação
   dos ventiladores; e a densidade de projeto (0,90 × 1,01 kg/m³ nas curvas).

**B. Meteorologia e terreno**
5. Estação Zeus: o 0° de direção é o norte verdadeiro? Qual a altura do anemômetro? Qual o ângulo do norte de
   projeto da planta em relação ao norte verdadeiro?
6. Uso do solo no entorno (agrícola, mata, área urbana) e topografia num raio de ~1 km — imagem aérea ou mapa basta.

**C. Critérios e receptores**
7. Os limiares (3 · 0,5 · 0,2 ppm e 0,08 ppm da NR-15) são valores instantâneos ou médias numa janela de tempo?
8. Onde ficam as pessoas no entorno do prédio de O₃ (áreas ocupadas, passarelas, salas de controle) e as tomadas
   de ar de HVAC; posição e tipo dos sensores de O₃ já instalados.

**D. Geometria (confirmação)**
9. O prédio das prensas (mesa de concreto com as prensas na laje a ~11 m) é **aberto embaixo** ou tem **fechamento
   lateral** (paredes/telhas)? No modelo 3D recebido não há fechamento — pode faltar uma disciplina (arquitetura/
   fechamentos) na exportação. Se houver fechamento, até que altura e em quais faces?

### Para o Marcus (decisões internas)
1. **Domínio:** cilíndrico centrado no prédio de O₃ (uma malha para as 6 direções), raio ~600 m, altura ~350 m,
   bloqueio ~2,5 %. O COST pediria ~870 m a jusante (H ≈ 58 m das torres): ok seguir com ~600 m + teste de
   sensibilidade num cenário?
2. **Cenários 5–6 (vento fraco, estável, classe F):** modelar a estratificação (perfis de estabilidade + empuxo) ou
   rodar neutro com vento fraco e declarar a limitação? Muda prazo.
3. **Matriz final de cenários:** 6 ventos × combinações de exaustores. Com um escalar por exaustor, o campo de vento
   é rodado 6 vezes e as combinações saem por superposição — confirmar quais combinações reportar.
4. **Escopo:** estudo externo; o interior do prédio fica de fora (fonte = descargas). Confirmar com o cliente que não
   esperam posição de detectores internos.
5. **Prazo:** a geometria está pronta; a Etapa 1 estourou alguns dias por causa do CAD. Ajustar o cronograma?
6. Repositório: migrar o projeto para privado (L8)?

## 🔴 Novas pendências — 26/10
- **Chaminé do off-gás:** posição, altura da saída, diâmetro do topo (print enviado na reunião + desenho isométrico da linha).
- **PSV:** pressão de ajuste exata, diâmetro do bocal (orifício API, letra), vazão nominal da folha de dados da PSV.
- **Concentração do off-gás:** 12,5–13 % em massa em O₂? (confirmar unidade).
- **Eventos históricos:** a LD vai marcar no print da vista de cima onde já sentiram O₃.

## 📥 Respostas recebidas — 09/11 (planta marcada + 4 certificados de PSV)
**Exaustores (marcação na planta):** 910 e 920 = **exaustão de emergência** (ligam com O₃ > 0,2 ppm); 930 e 940 = **exaustão
contínua da sala**. Nota da LD: "*todas as saídas estão em sentido Leste*".
⚠️ **Conflito com o 3D:** pelo modelo, 910 descarrega na horizontal para +y, 920 para −y e 930/940 na vertical sob a cobertura
do terraço. Ou o 3D está desatualizado, ou "Leste" se refere ao lado do prédio. **Pedir foto das 4 descargas.**

**Chaminé do off-gás ("Saída PSV's"):** no **topo do bloco alto do prédio de O₃** (21,3 m). Não está no 3D recebido (a
tubulação não foi exportada). Modelada provisoriamente como tubo 10", saída vertical 1,0 m acima do teto → `Saida_chamine`.

**Certificados de PSV (Ibrav, out/2026), LESER, orifício não informado:**
| tag | tamanho | ajuste | fechamento | tipo | observação |
|---|---|---|---|---|---|
| 1348-PSV-000-050 | 1" × 2" (150#) | 13,0 kgf/cm² (12,7 barg) | 11,7 | convencional | abriu a 12,6 na recepção |
| 1349-PSV-000-050 | 1" × 2" (150#) | 13,0 kgf/cm² | 11,7 | convencional | idem |
| PSV-1219-1196 | **3" × 4"** (300# × 150#) | **0,51 kgf/cm² (0,50 barg)** | 0,46 | balanceada (fole) | **vazando** na recepção |
| PSV-1219-1197 | **3" × 4"** | **0,51 kgf/cm²** | 0,46 | balanceada | **vazando** na recepção |
As 1219-1196/1197 estão no prédio de O₃ e têm **saída de 4"** — batem com o relato da reunião (4" → coletor de 10" →
chaminé). As 1348/1349 (13 kgf/cm², saída 2") batem com a pressão citada (~12–13 bar), mas são de outra área.
**Leitura:** PSVs que chegaram **vazando** sugerem liberação **contínua e pequena** pela chaminé, além do sopro na abertura —
coerente com os eventos relatados.

**Respostas em verde no mesmo e-mail (conferidas em 23/11, texto completo):**
- Saída das PSVs a **20 m**; **saída dos exaustores do prédio a 10 m**.
- **10 pontos de alívio** no coletor: 2 PSV de O₃ (12,8 bar), 2 válvulas de alívio (11,5 bar), 2 PSV de O₂ (14,0 bar),
  2 PSV de O₃ (0,5 bar) e 2 sistemas de pino de ruptura (4 bar). **Podem aliviar todos ao mesmo tempo.**
- **Não há fluxo contínuo** para a chaminé e **não há destruidor de ozônio**.
- 13 % "em concentração de gás" (massa ou volume não ficou claro), gás a **20 a 30 °C** (sem empuxo térmico; o gás é ~15 %
  mais denso que o ar, o escalar passivo ignora isso).
- Duração: **pior caso de 30 min** (investigação e intertravamento). Como a pluma atravessa o domínio em 1 a 10 min, o campo
  de regime vale durante o evento: deixa de ser "teto para um sopro curto".
- Pendências que sobram daqui (no slide de 23/11): os 2 300 kg/h (16/11) cobrem os 10 pontos abertos? 13 % em massa ou em
  volume (em volume, os ppm da chaminé sobem ~40 %)?
**Certificados Ibrav (conferidos em 23/11):** PSV-1219-1196 e 1197 **reprovadas na recepção por vazamento na vedação**
(removidas do sistema), desmontadas, lapidadas e **aprovadas em 10 e 11/10/2026** (estanqueidade 0 bpm). 1348 e 1349: PSVs
novas, abriram a 12,6 (ajuste 13,0) e vedação reprovada na recepção, só ajuste de set, aprovadas em 09/10. Pergunta-chave
levada à reunião: **os eventos continuaram depois da manutenção de outubro?**
⚠️ **Divergência:** o 3D das descargas de 16/11 põe as saídas dos exaustores a ~5,7–6,0 m do piso, e o modelo usa esse
valor (conservador: descarga mais baixa chega mais concentrada ao chão). Confirmar com a LD (L14).

**Perguntas que sobram (curtas):**
1. Quais PSVs descarregam na chaminé: só as 1219-1196/1197, ou também as 1348/1349?
2. Orifício (letra) ou folha de dados das PSVs — com o artigo LESER (4414.4654 e 4414.7964) dá para buscar no catálogo.
3. Altura da saída da chaminé acima do teto do bloco alto e diâmetro do topo; saída vertical?
4. Foto das 4 descargas dos exaustores (direção real).
5. Os locais de eventos (✕) não vieram marcados.

## 📥 Respostas recebidas — 16/11 (e-mail da LD com 3D das descargas e eventos marcados)
1. **Exaustores:** "todos apontam para o **Leste**" (3D anexo): as 4 descargas são **horizontais para Leste** — substitui a leitura
   do 3D anterior (910/920 para lados opostos, 930/940 verticais). Leste = +x do modelo (assumindo +y = norte de projeto).
2. **Chaminé do off-gás:** saída a **~21 m** (topo do bloco alto do prédio de O₃), **linha de 12"**, curva com saída
   **horizontal para Leste**.
3. **PSVs:** as **4** descarregam na chaminé; **capacidade total de alívio = 2 300 kg/h "de O₃ em concentração 13 %"**.
   ⚠️ Ambíguo: 2 300 kg/h **da corrente** (O₂ + 13 % de O₃ → ~300 kg/h de O₃; ~0,53 m³/s, ~7 m/s na saída de 12") ou
   2 300 kg/h **de O₃** (corrente ~17 700 kg/h; ~56 m/s na saída). Confirmar.
   ✅ **Marcus (16/11): é o primeiro caso** — 2 300 kg/h da corrente → **~300 kg/h de O₃ (83 g/s)**, corrente 0,64 kg/s,
   ~7,2 m/s na saída de 12", gás ~15 % mais denso que o ar, **~9 % de O₃ em volume (≈ 90 000 ppm)**. Pela régua gaussiana
   (1 g/s → 0,2 ppm a ~86 m em D·5 m/s), 83 g/s leva o contorno de 0,2 ppm para **bem além do domínio de 600 m** — o alívio
   pleno é um evento curto (sopro), e o resultado deve ser apresentado como normalizado + régua analítica para o campo distante.
   📨 **Proposta enviada ao Marcus (16/11), aguardando:** (1) CFD normalizado da chaminé; (2) régua gaussiana para o alcance
   distante no alívio pleno; (3) se possível, cenário de vazamento contínuo pequeno pela chaminé (os certificados mostram PSVs
   1219 vazando, o que explicaria os eventos relatados).
4. **Eventos (✕) marcados:** 6 pontos, todos a **oeste e sudoeste** do prédio de O₃ — na área das prensas (~40–60 m), entre
   prensas e CCM (~70 m), ao sul das prensas e junto à **sala de controle (SDCD), a ~125–135 m**. Servem de validação
   qualitativa das direções de vento simuladas (coordenadas em `_privado/`).

## 📥 Reunião de andamento nº 2 — 23/11 (resultados parciais)
- **13 % de O₃ em massa: confirmado.** A conversão da chaminé (ppm = 78 430 · φ) fica como está.
- A LD pediu **rosa dos ventos em todas as imagens** (mapas, cortes e vídeos): feito na versão `_2` da apresentação.
- **Novos cenários pedidos no fim da reunião** (a gravação ficou sem áudio; registro pelo relato do Gabriel, a confirmar por
  e-mail): (1) situação em que a concentração atinge **1,2 (ppm ou %, a confirmar)** e a chaminé passa a aliviar;
  (2) **taxas de vazamento menores**. Pedido de definição enviado junto com a apresentação.
- Continuam em aberto: os 2 300 kg/h com os 10 pontos abertos; documento de aberturas e tomadas (L13); altura das descargas
  (L14); tomadas do ar-condicionado da SDCD e do CCM (L11); decisão sobre o modelo interno.

## 📥 Respostas da LD — 07/12 (e-mail do Brenno, "FUP Estudo de Dispersão de Ozônio 2")
O e-mail de 23/11 não chegou à LD por limite de tamanho; o Brenno repassou o texto com as respostas.
- **Alarmes (8 sensores dentro do prédio de geração de O₃, em ppm):** exaustores 910/920 ligam acima de **0,2 ppm**;
  em **0,5 ppm** abre uma contagem de **30 min** para o intertravamento da geração; acima de **1,0 ppm** o intertravamento
  atua na hora. O "1,2" da reunião era essa sequência de alarmes.
- **Intertravamento:** a planta entra em purga e o gás é absorvido pelo sistema; se o consumo para, abrem as válvulas de
  alívio **1219-HS-0433 e HS-0483** para a chaminé. A parada da planta vem depois da purga.
- **Alívio:** manter **2 300 kg/h por até 30 min**.
- **Vazamentos menores:** sem valores. Prioridade declarada: **piso das prensas**, onde há mais atividade e trânsito de
  pessoas (receptores Prensas piso, E3 e E4; ventos ENE e Leste).
- **Pedido novo: simulação transiente** de um vazamento de 30 min, para dimensionar o alcance da pluma e as concentrações.
- Sem resposta sobre: modelo interno, documento de aberturas (L13), altura das descargas (L14), tomadas do
  ar-condicionado (L11), norte da estação (L3).

**Leitura (14/12):** os alarmes limitam a concentração da sala a cerca de 1 ppm. Com a sala a 1 ppm e a emergência
ligada (17,3 ppm por g/s → 0,058 g/s), o ar dos exaustores chega aos receptores com no máximo ~0,03 ppm (E5/E6 com ENE);
nas prensas e na SDCD com Leste, ~0,013 a 0,015 ppm. Antes do alarme (sala a 0,2 ppm, só 930/940), ~0,001 a 0,006 ppm.
Ou seja: pelos exaustores, o limite é o odor (0,01 ppm), abaixo do NR-15 (0,08 ppm); o risco dimensionante é o alívio
pela chaminé (supõe mistura completa no salão, pendente do L13).

## Log de respostas

| data | item | resposta |
|---|---|---|
| 07/12 | E-mail do Brenno | Alarmes 0,2 / 0,5 (30 min) / 1,0 ppm; alívio pelas HS-0433/0483 com 2 300 kg/h por até 30 min; foco no piso das prensas; pedido de transiente de 30 min. |
| 23/11 | Reunião de andamento nº 2 | 13 % em massa confirmado; rosa dos ventos nas imagens; novos cenários (gatilho de 1,2 e vazamentos menores) a definir por e-mail. |
| 16/11 | Descargas e chaminé para Leste, capacidade das PSVs, eventos marcados | Ver seção 16/11 acima. |
| 09/11 | Planta marcada + 4 certificados de PSV | Ver seção acima: papéis dos exaustores, chaminé no topo do bloco alto, PSVs 1219-1196/1197 (3"×4", 0,51 kgf/cm², vazando). |
| 26/10 | Reunião de acompanhamento | Geometria aceita. **Nova fonte: chaminé do off-gás** (alívio das PSVs, 4" → coletor 10", ~12,5–13 % de O₃, PSV ~12–12,8 bar). Oeste do modelo = SDCD (sala de controle) e CCM: receptores. Eventos já percebidos além do CCM, no 2º nível. Detalhes: `09` |
- **15/10/2026** — CAD da planta inteira recebido (Solid Edge). Critérios de limpeza: `05`.
