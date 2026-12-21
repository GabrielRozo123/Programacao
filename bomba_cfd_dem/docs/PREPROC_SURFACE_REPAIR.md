# Pré-processamento: Surface Repair (STAR-CCM+ 2612)

Resumo próprio da documentação do Simcenter STAR-CCM+ 21.06 sobre a ferramenta
Surface Repair, com o que importa para o projeto da bomba.

## Quando usar

- A ferramenta trabalha na **superfície discretizada** (triângulos), não no CAD.
- O que se corrige nela **se perde se o CAD for reimportado ou alterado**.
- Regra do projeto: **corrigir a geometria no script Python** (CAD) sempre que
  possível. Usar o Surface Repair só para:
  - diagnosticar a superfície antes de malhar;
  - reorganizar/renomear superfícies (part surfaces) e curvas;
  - imprint entre partes (interfaces conformes rotor ↔ voluta), quando não der
    para fazer no CAD/booleanas;
  - leak detection antes de um wrapper.

## Como abrir

Qualquer uma das opções:
- Barra *Mesh Generation* → **Launch Surface Repair**;
- clique direito numa geometry part → **Repair Surface...**;
- clique direito numa operação (*Geometry > Operations > [op]*) →
  **Repair Input Surface...** (não vale para Replace Part).

Na janela **Surface Repair Options**:
- **Part Source = Description**: escolhe as partes direto da descrição de geometria;
- **Part Source = Mesh Operation**: pega as partes de entrada de uma operação
  (as operações anteriores precisam estar atualizadas);
- **Faces to Show on Start Up**: *No Faces* é o mais leve para modelos grandes.

Ao abrir, o STAR orienta todas as faces no mesmo sentido (o da maioria).

## Fluxo de trabalho

1. **Classificar** faces em novas part surfaces, se preciso.
2. **Organizar**: a busca por atributos (com lógica booleana) encontra feições e
   permite reatribuir faces/arestas a superfícies ou curvas novas ou existentes.
3. **Diagnosticar e reparar** (faces que se cruzam, arestas compartilhadas por
   mais de duas faces, etc.):
   - cada *problem area* agrupa diagnósticos ligados por vértices;
   - clique nas caixas coloridas para destacar um tipo de erro (Ctrl para vários);
     Browse navega erro a erro;
   - com mais de 100 problem areas, o STAR para de fundir áreas vizinhas e a seleção
     inteligente fica limitada: desligue diagnósticos ou entre e saia de
     *Manage Thresholds* para recalcular.
4. **Leak detection** antes de wrapper: fechar furos que não são da geometria.
5. **Merge / Imprint** de superfícies tesseladas para malha conforme entre partes.
   Para CAD, preferir booleanas no 3D-CAD ou no nível de parts.
6. **Undo/Redo** valem só durante a sessão; ao fechar (**Close**), as mudanças
   ficam permanentes e o histórico é apagado.

Enquanto o Surface Repair está aberto, não mexa na árvore da simulação nem use
Replace Part na parte ativa. Sistemas de coordenadas podem ser criados na aba
*Simulation* sem fechar a ferramenta.

## Modos de seleção

- **Individual**: triângulo a triângulo, para detalhes.
- **Patch**: pelos patches da superfície, para mudanças grandes.
- Dá para alternar e combinar as seleções.
- **Duplo clique** = seleção inteligente: cresce até uma quebra natural.

## Repair User Settings (ícone no rodapé)

Configuração **global da máquina** (vale para todas as simulações e versões futuras):
- **Break at Feature Edges / Non-manifold Edges / Sharp Angles**: onde a seleção
  inteligente para. Padrão: tudo ligado, ângulo 45°. Non-manifold inclui arestas
  livres.
- **Source/Target colors**: cores dos grupos usados em Imprinter, Boolean Faces,
  Intersect Faces e Find Leak Path.
- **Enable Restore Previous Tool**: guarda a cena anterior, mas gasta memória e
  deixa a cena mais lenta. Desligar em modelos grandes.
- **Contact Color** (modo de cor Part Surface): pinta superfícies coincidentes
  entre partes. Útil para conferir as interfaces rotor ↔ voluta antes do imprint:
  - *Specified Color*: uma cor para todos os contatos;
  - *Patch Based*: cor por patch;
  - *Contact Based*: cor por contato.

## Trocar as partes em reparo (Reset Parts / Reset Regions)

Permite trabalhar em grupos menores de partes. Ao trocar, o STAR **limpa**:
seleções, resultados de diagnóstico, conjuntos do usuário, **Undo/Redo**, pares
de Merge/Imprint, faces escolhidas para Intersect/Boolean e Find Leak Path.
Termine e confirme um reparo antes de trocar o conjunto de partes. Não disponível
durante o Project Vertices.

## Interface da ferramenta

- **Painel da esquerda:** os modos de reparo. As opções de cada ferramenta aparecem na
  metade de baixo ao clicar nos **três pontinhos** ao lado do ícone; clicar no ícone
  em si **executa** a ferramenta. Os pontinhos ficam brancos quando as opções estão
  abertas.
- **Janela gráfica:** ferramentas embutidas de exibição, seleção e cor, que valem
  igual nos modos Individual e Patch.
- **Painel deslizante da direita** (não fecha, só reduz ou minimiza), com 4 modos:
  - **Surface**: diagnósticos das superfícies tesseladas;
  - **Feature**: diagnósticos das part curves;
  - **Search**: filtros por predicados para achar e marcar (tag) feições;
  - **Shapes**: seleção por formas geométricas simples (caixas etc.).
- O botão **Close** fica desativado enquanto uma operação de reparo está rodando.
  Espere terminar ou aborte.

### Diagnósticos (Surface)

Por padrão não rodam: clique **Execute All** uma vez. Depois disso, os resultados se
atualizam sozinhos a cada mudança. **Manage** escolhe quais limites aparecem.
Há três modos de interação:
- **Combined** (padrão): diagnósticos de cada parte mais os entre partes;
- **Per-part / Per-region**: só os problemas de cada parte isolada (por exemplo,
  a parte que fura a si mesma);
- **Part to part / Region to region**: só *Pierced faces*, *Close proximity faces*
  e *Duplicate faces* entre partes diferentes.

**Na bomba:** no modo Part to part, as interfaces `if_succao` e `if_voluta`
aparecem como **Duplicate faces**. É esperado, porque são as faces coincidentes que
formam as interfaces. **Não apague.** *Close proximity* perto da lingueta (folga de
4,5 mm) também é esperado.

**Onde os resultados são contados** (menu de entrada de cada limite no slide-out):
- **Active Model** (padrão): as partes que entraram no reparo;
- **Specified Part/Regions**: só as partes ou regiões escolhidas. Os contadores
  zeram até você escolher no *Select Object* e dar OK;
- **Displayed Set**: só o que está visível na cena. Com tudo visível, dá o mesmo
  que Active Model. Com muitas faces, mostre menos coisas: cada mudança de exibição
  (inclusive navegar pelos erros com *Browse*) recalcula.

### Rodar e ajustar os diagnósticos (Manage)

1. No slide-out *Diagnostics*, escolha **Surface** e clique em **Manage**. Abre o
   painel *Create/Modify Thresholds*.
2. No painel:
   - a primeira coluna liga/desliga cada limite. *Enable All Thresholds*, no
     cabeçalho, liga ou desliga todos;
   - ajuste os valores de cada limite;
   - **New Table Entry** cria um limite próprio. O tipo não muda depois de criado;
   - **Delete Selected** apaga só limites próprios.
3. **OK** roda o diagnóstico. Só rodam de novo os itens cujas entradas mudaram.

Os erros aparecem em caixas coloridas com a contagem, e as mesmas cores marcam faces
e arestas na cena. Enquanto você conserta, um tipo de erro pode subir quando outro
desce. Exemplo: apagar faces que se furam aumenta, por um tempo, as arestas livres.

Um diagnóstico fica **desatualizado** quando:
- você muda as propriedades dele;
- outro diagnóstico roda enquanto ele está desligado, mesmo que o outro esteja em dia;
- você o desliga e clica OK.

**Associação com o CAD:** toda operação de reparo que **cria faces novas** corta a
associação com o CAD dessas faces, e às vezes das vizinhas. Com *CAD projection*
ligado, essas faces não são projetadas no CAD. Na bomba isso pesa nas `pas` e na
`lingueta`, que são B-splines: repare o mínimo possível e prefira corrigir no script.

### Limites próprios (New Table Entry)

| Campo | O que é |
|---|---|
| Name / Color | Nome e cor do limite |
| Type | Ver tabela abaixo |
| Operator | Above, Below, Between, Not Between |
| Value/Min, Max | Valores do operador |
| Use distance based intersection | Só para *Pierced Faces* (ver abaixo) |

| Type | Seleciona |
|---|---|
| Global Free Edges | Arestas que pertencem a uma única face em qualquer contexto. Ao contrário da *Free Edges* comum (sempre por parte), **não** marca os contornos compartilhados entre partes. Também acha arestas de baffle que não imprimiram. |
| Face Quality | Faces por qualidade |
| Face Proximity | Faces por proximidade |
| Face Area | Faces por área |
| Edge Length | Arestas por comprimento |
| Edge Dihedral Angle | Arestas (manifold e non-manifold) pelo ângulo entre normais. Nas non-manifold, usa as faces vizinhas mais próximas. |
| Duplicate Faces | Triângulos com os 3 vértices iguais aos de outro, mesmo de outra parte. É um caso particular de *Face Proximity*. O par entra em *Part to part* se as faces são de partes diferentes ou estão num contato. Conserta-se com *Merge Duplicate Faces*. |

**Use distance based intersection:** troca o cálculo exato de *Pierced Faces* por um
critério de distância, que também pega faces **quase** se cruzando. Essas faces
passam a se cruzar mais adiante no pipeline, e o mesher de volume usa esse mesmo
critério. Ligue quando o mesher de volume reclamar de interseção e o diagnóstico
exato não mostrar nada. O reparo automático passa a considerar os dois resultados.

**Limites úteis para a bomba:**
- *Edge Length* *Below* 0,5 mm: deve dar **zero**, porque a menor aresta do CAD é
  1,06 mm.
- *Global Free Edges*: deve dar zero. Na *Free Edges* comum, os contornos das
  interfaces não devem aparecer, porque cada corpo do STEP é fechado.

### Diagnóstico com várias partes (o caso da bomba)

Os diagnósticos valem para o **modelo ativo** inteiro, exceto *Free Edges*, que é
sempre por parte. Por isso, ponha as 3 partes no *Surface Repair Options* antes de
abrir a ferramenta. Com uma parte só, erros na fronteira com a vizinha não aparecem.

O manual mostra o exemplo de dois cubos encostados:

| Situação | Diagnóstico | Mesher de volume | Correção |
|---|---|---|---|
| Dois corpos fechados, **sem** interface | Faces próximas e se furando no plano comum | Erro de superfícies que se cruzam (a menos que use malha **por parte**) | Criar interface entre as duas fronteiras |
| Dois corpos fechados, **com** interface | Nada | Funciona (malha conforme, se o modelo suportar) | Caso ideal |
| Um corpo aberto no plano comum | Arestas livres na parte aberta | Erro de parte aberta | Fechar o furo (*Fill*) e criar a interface. Se as partes compartilham arestas, fechar troca arestas livres por non-manifold, e a interface resolve. |
| Os dois corpos abertos | Arestas livres nas duas | Erro | Fechar cada parte separadamente (uma por vez no modelo ativo) e criar a interface |

**Na bomba** são 3 corpos fechados que se encostam em `if_succao` e `if_voluta`,
o 1º caso da tabela. Por isso:
- *Pierced/Close proximity/Duplicate* nas interfaces **é esperado** no modo
  Combined e no Part to part;
- usamos **malha por parte** (*Automated Mesh* em cada parte, interface não
  conforme por causa do rotor que gira), então o mesher de volume não reclama;
- as interfaces são criadas nas **regiões**, depois de *Assign Parts to Regions*.

### Unir vértices (Merge adjacent vertices)

Serve para fechar uma "costura" aberta (arestas livres entre dois pedaços de
superfície que deviam estar ligados).

1. Clique na caixa verde (*Free Edges*) do slide-out para selecionar as arestas livres.
2. **Select Attached Vertices** para pegar os vértices delas, ou selecione-os com
   *Select Zone*.
3. Nas opções (três pontinhos ao lado de *Merge adjacent vertices/duplicate faces*):
   - **Merge Tolerance**: a maior distância entre vértices dos dois lados da
     costura (meça) mais 10–20%;
   - desligue **Merge Duplicate Faces**;
   - **Operate On = Selected Set Only**. É o modo seguro: com o modelo ativo
     inteiro e tolerância alta, vértices vizinhos que não deviam se unir acabam
     unidos.
4. Clique em **Merge adjacent vertices/duplicate faces**. O Output informa quantos
   vértices foram unidos.

Com tolerância baixa demais, a união sai parcial, mas os vértices que sobram
continuam selecionados: aumente a tolerância e repita. Regra da união: o vértice de
número maior vai para o de número menor.

**Na bomba:** não deve ser necessário. Se aparecer costura aberta, o problema está
no STEP; corrija no script. **Nunca** una vértices nas interfaces: isso costuraria
o rotor à voluta.

## Categorias de erro

> Esta seção e as duas seguintes vêm do manual da versão 21.02 (caminho dos PDFs).
> Os nomes podem diferir um pouco na 2612.

### Erros de superfície

| Cor | Erro | O que é | Como se conserta | Pode ignorar quando |
|---|---|---|---|---|
| Vermelho | **Pierced Faces** | Face cortada por aresta de outra face. A face fica vermelha, e a aresta que fura também. | Surface wrapper, ou apagar um dos conjuntos de faces. Apagar deixa arestas livres, que também precisam ser fechadas. | — |
| Amarelo | **Face Quality** | 2·r_inscrito/r_circunscrito: 1 = triângulo equilátero, 0 = triângulo degenerado (uma linha). Ruim abaixo de **0,01** (padrão). | Remesh local das faces ruins | A superfície vai passar por wrapper ou surface remesher. Só pesa se a superfície for direto para a malha de volume. |
| Laranja | **Face Proximity** | Faces muito próximas (0 a 1). Abaixo de **0,05** (padrão): dobras em V ou Z, ou duas superfícies quase encostadas (os dois lados de um baffle fino). | Afastar as faces ou suavizar a malha localmente | A proximidade é da própria geometria. Mesmo assim, olhe essas regiões na malha de superfície e de volume. |
| Verde | **Free Edges** | Aresta com uma face só (contorno de furo). Duplo clique numa aresta livre seleciona todas as ligadas a ela, o que ajuda no *Fill holes*. | Fechar o furo (*Fill holes* ou remendo) | Baffle solto, até virar interface antes da malha |
| Azul | **Non-Manifold Edges** | Aresta com três ou mais faces (superfície interna encostando na externa) | Apagar as faces que sobram | Baffle preso ao corpo, até virar interface |
| Azul | **Non-Manifold Vertices** | Vértice onde dois grupos de faces só se tocam naquele ponto | Para superfícies que devem estar ligadas: *Fill holes* ou *Zip*. Para superfícies que devem ficar separadas: desconectar as faces. | — |

**Duplicate Faces** é um caso particular de *Face Proximity*: um triângulo com os 3
vértices iguais aos de outro, mesmo que seja de outra parte. Para ver só elas, crie
um limite próprio do tipo *Duplicate Faces*.

**Bi-Directional Proximity** (no slide-out): por padrão, a proximidade só olha faces
com normais opostas apontando para dentro. Faces quase coladas com as normais no
outro sentido escapam do teste e depois derrubam o mesher de volume. Ligue a opção
se o mesher reclamar e o diagnóstico comum não mostrar nada. Confira as normais no
modo de cor *Face Normal*.

**Por parte ou entre partes** (modos de interação):
- *Pierced*: é **per-part** se a aresta que fura e a face furada são da mesma
  parte; é **part-to-part** se a aresta é de outra parte. Uma face furada que está
  num contato conta como part-to-part.
- *Proximity*: compara a face "original" com a "oposta". É per-part se as duas têm
  uma parte em comum, e part-to-part se são de partes diferentes ou se alguma está
  num contato.
- *Non-manifold* (arestas e vértices): é per-part quando as faces presas à aresta
  ou ao vértice são da mesma parte.

**Na bomba:** as faces coincidentes de `if_succao` e `if_voluta` ficam num contato
entre duas partes. Por isso caem em **Part to part** como *Duplicate*, *Close
proximity* e, às vezes, *Pierced*, porque as triangulações dos dois lados não são
idênticas. É esperado. O que **precisa dar zero** está no modo **Per-part**:
*Pierced*, *Free Edges*, *Non-manifold Edges* e *Non-manifold Vertices*.

### Erros de feature (part curves)

| Cor | Erro | O que é |
|---|---|---|
| Ciano | **Explicit Feature Error Edges** | Part curves indesejadas entre as part curves explícitas, que vêm da importação ou do *Mark features*: muitas curvas chegando no mesmo ponto, curvas soltas ou isoladas, curvas próximas demais (que travam a malha) ou curvas que faltam. |
| Vermelho | **Implicit Feature Error Edges** | Problemas nas curvas que o mesher cria sozinho no início do pipeline, a partir de perímetros de fronteira, arestas livres e non-manifold. O diagnóstico mostra esses erros antes de malhar. |

## Reparar features (part curves)

Fluxo do manual, para fazer **antes** do surface remesher:

1. Na aba *Repair*, seção *Feature Repair*: **Mark features** (marca por ângulo,
   arestas livres, non-manifold, perímetros de patch e de fronteira).
2. No slide-out *Diagnostics*: escolha **Feature** e clique em **Execute**.
3. **Not a feature error** nas curvas certas que foram marcadas como erro.
4. **Fix all feature errors** para tentar consertar o resto automaticamente.
5. **Flag edges as feature** para preservar um detalhe e **Unflag feature edges**
   para ignorar outro. Selecionar com o mouse na cena é mais preciso que pelos
   botões de busca.

As contagens se atualizam ao marcar e desmarcar curvas. Às vezes sobem por um tempo,
quando você adiciona curvas para resolver um erro maior. Se a topologia ou a
geometria mudar, clique **Execute** de novo.

**Na bomba:** as part curves vêm das arestas do CAD, então não rode *Mark features*.
Rode só o diagnóstico **Feature**.
- Se aparecer erro **ciano** onde várias arestas reais se encontram (pontas das pás
  no cubo e no disco, lingueta, bordas das interfaces), é geometria de verdade: use
  **Not a feature error**. Esse estado vale **só para a sessão**.
- **Não** use *Fix all* nem *Unflag* nas curvas das `pas`, da `lingueta` ou nos
  contornos das interfaces. Sem elas, o remesher arredonda o bordo de fuga e a ponta
  da lingueta, e os dois lados da interface deixam de casar.

## Ferramentas de reparo (referência)

### Superfície

| Ferramenta | O que faz | Observações |
|---|---|---|
| **Delete selected faces** | Apaga as faces selecionadas | Deixa arestas livres |
| **Create face from selected vertices** | Cria um triângulo com 3 vértices | Fecha furos pequenos |
| **Collapse selected vertices** | Leva um vértice até outro. Uma aresta ou face selecionada sozinha colapsa no ponto médio; com um vértice ligado a ela, colapsa nesse vértice. | Remove faces finas sem criar arestas livres |
| **Split selected edges/faces** | Divide as faces presas a uma aresta pelo ponto médio dela | Não funciona em quads |
| **Swap selected edge** | Troca a diagonal entre dois triângulos | Melhora a qualidade (menos skew). Uma aresta por vez, sem quads. |
| **Fill sketch-based polygonal patch** | Você desenha o contorno em volta de um furo e ele vira um remendo | Teclas: clique esquerdo marca um ponto, clique direito fecha o remendo, botão do meio desfaz, Ctrl + botão do meio refaz, ESC limpa. *Part surface*: *Default* (a da primeira face selecionada) ou *Specify*. Se o remendo não fechar o furo exatamente, aparecem erros; para o wrapper não importa, porque ele só precisa de uma superfície aproximadamente fechada. |
| **Auto-repair surface errors** | Conserta *Face quality*, *Face proximity* e *Self-intersections*: primeiro tenta um **Remesh** local, e se não resolver faz um **Patch** (apaga a região e fecha o furo) | Só conserta os tipos de erro cujo diagnóstico já rodou. Não conserta erros de topologia (arestas livres, non-manifold). Foi feito para modelos de uma região ou por região que passaram por wrapper. **Não reconhece interfaces** e pode estragar faces de interface do modelo ativo. |
| **Fill holes using selected edges** | Fecha um furo pelos laços de arestas | Ver *Fechar furos*, abaixo |
| **Zip selected edges** | Costura uma rachadura: projeta os vértices de um lado na aresta do outro e une os vértices próximos | Mínimo de 2 arestas. Quads viram triângulos. Pode deixar faces finas; para resolver: *Collapse* na aresta curta, *Merge* com tolerância, ou selecionar as arestas livres, clicar *Grow selected* 1 ou 2 vezes e então *Zip* (faz remesh local; é a opção automática). |
| **Remesh selected faces** | Refaz a malha local para melhorar a qualidade, mantendo as part curves | Opções: *Create Quad Faces*; *Modify Free Edges* (deixa mudar a discretização das arestas livres; desligue para preservá-la); *Specify target size*; *Do Curvature Refinement* (*#Pts/Circle* e tamanho mínimo). |
| **Smooth selected/attached vertices** | Suaviza vértices | **Unconstrained**: com *Preserve Feature Edges* e *Reproject to initial surface*. **Constrained**: só nas direções X/Y/Z escolhidas, num sistema de coordenadas; ao menos uma direção ligada; não tem *Preserve* nem *Reproject*. |
| **Merge adjacent vertices/duplicate faces** | Une vértices dentro de uma tolerância e, depois, faces duplicadas | Padrão: as duas opções ligadas, com **tolerância de 0,0001 m = 0,1 mm**. *Operate On*: *Selected set* (padrão) ou *Active Model*. Com *Active Model*, depois da união ficam selecionados o vértice principal e a face principal de cada união, o que mostra onde ela aconteceu. |

### Features e vértices

| Ferramenta | O que faz |
|---|---|
| **Flag edges as feature** | Cria part curves a partir das arestas selecionadas. Elas vão para *Geometry > Parts > [parte] > Curves > Surface Repair Edges*. |
| **Unflag feature edges** | Apaga as part curves selecionadas |
| **Mark features** | Cria curvas por ângulo (*Sharp Edge Angle*, padrão **31°**) e, se ligado, por arestas livres, non-manifold, perímetros de patch e de fronteira. *Operate On*: modelo ativo (padrão) ou seleção. |
| **Toggle Chase Edge Selection Mode** | Seleciona arestas pelo caminho mais curto entre dois vértices (com o filtro *Edges*) |
| **Toggle Select Curve Mode** | Seleciona arestas que já são part curves (com o filtro *Edges*) |
| **Fix all feature errors** | Analisa cadeias de curvas e conserta erros **explícitos**: curvas curtas, curvas cercando áreas minúsculas, triângulos com as 3 arestas marcadas. Precisa do diagnóstico *Feature* rodado. Se erros implícitos continuarem, a causa está na superfície. |
| **Not a feature error** | Tira a curva selecionada da lista de erros, só durante a sessão |
| **Flag / Unflag feature vertices** | Cria ou apaga part points (*Surface Repair Points*). Precisa de part points ativos na árvore. |
| **Mark feature vertices** | Marca pontos por ângulo entre curvas, pontas soltas de curvas, junções com 3 ou mais curvas e encontros de tipos de curva diferentes |

### Quads

- **Create face from selected vertices**: cria um quad com 4 vértices quaisquer.
  Não deixa criar um quad em cima de outro.
- **Create a quad face from two selected triangles**: os dois triângulos precisam
  dividir uma aresta.
- **Split selected quad faces into triangles**: divide quads em triângulos.

### Fechar furos (Fill holes)

**Furos abertos (Open Loop Closure):**
- **Fill Each Open Loop Separately**: fecha cada laço por conta própria, vários de
  uma vez. Pula laços retos (arestas colineares) e laços de uma aresta só.
- **Fill Between an Open Loop Pair**: fecha o espaço **entre** exatamente 2 laços
  abertos. Com mais ou menos de 2 laços, cancela.

Nos dois modos, o comando cancela se encontrar uma junção em Y.

**Laços um dentro do outro (Loop Interaction):**
- **Fill All Holes Together**: preenche a coroa **entre** os dois laços. Não mantém a
  curvatura local.
- **Fill Each Hole Separately**: fecha cada laço como um disco, sem preencher entre
  eles. Mantém a curvatura local.

**Na bomba**, se uma face anular sumir na importação (por exemplo, a parede plana da
câmara traseira, entre o eixo em r = 20 mm e r = 90,5 mm), use **Fill All Holes
Together**. "Separately" taparia o furo do eixo. Para uma tampa circular (`entrada`,
`saida`), use **Each Separately**. Depois:
- ponha a face nova na part surface certa;
- passe **Remesh selected faces**, porque o preenchimento sai em leque de triângulos
  finos.

Mesmo assim, a regra continua: o certo é corrigir o STEP no script.

**Cuidados na bomba com essas ferramentas:**
- **Auto-repair:** não use com as 3 partes no modelo ativo, porque ele não reconhece
  as interfaces.
- **Merge com Operate On = Active Model:** não use. Com *Merge Duplicate Faces*
  ligado (o padrão), ele une as faces duplicadas de `if_succao`/`if_voluta` entre as
  partes, e as interfaces somem.
- **Remesh, Swap, Collapse ou Smooth em `pas`, `lingueta` e interfaces:** cada um
  corta a associação com o CAD das faces criadas, e com isso a projeção no CAD na
  hora de malhar.

## Seleção

**Filtros no rodapé da janela gráfica:**
- modo Individual/Patch;
- ligar/desligar a seleção de **faces**, **arestas** e **vértices**. Cada ícone
  mostra quantos itens estão selecionados.

**Para selecionar e limpar:**
- Ctrl + clique seleciona vários itens.
- O X pequeno ao lado de cada filtro limpa aquele tipo; o X grande limpa tudo,
  assim como clicar no fundo branco.
- Clicar de novo em um item tira só ele da seleção.

**Modos Individual e Patch:**
- **Individual**: triângulos/quads da tesselação. O clique direito oferece opções
  para crescer a seleção a partir dela.
- **Patch**: patches com contorno vindo do CAD. A malha some, os contornos dos patches
  aparecem em cinza fino e as part curves em preto fino. Para ver a malha:
  *Show All Meshes*.
- Para **arestas**, o modo Patch é mais preciso: duplo clique numa aresta segue o
  contorno certo, enquanto no modo Individual o caminho pode desviar.
- **Truque útil:** selecione um triângulo no modo Individual, troque para Patch e
  use **Grow Selected**. A seleção cresce até o contorno do patch que contém o
  triângulo.

**Duplo clique (seleção inteligente):**
- numa aresta: segue uma linha contínua de arestas com normais parecidas;
- numa face: pega a superfície contínua limitada por part curves ou cantos vivos;
- numa aresta livre (depois dos diagnósticos): pega todas as arestas livres ligadas.

### Ferramentas de seleção embutidas

- **Select Zone**: polígono na tela. Pega a face se os 3 vértices estiverem dentro.
  Clique direito ou clique no ponto inicial para fechar.
- **Select Specified Threshold**: seleção por limite (mínimo/máximo) de uma grandeza.
- **Select on Part Surfaces/Curves**: seletor de objetos por part surface, curva,
  ponto ou contato (contatos periódicos não aparecem).
- **Grow / Shrink Selected**: cresce ou encolhe um anel de vizinhos.
- **Multiple Grow Selected**: cresce N passos ou até o fim (Infinite).
  - Crescimento **por aresta** (só vizinhos por aresta) ou **por vértice**
    (mais rápido; atravessa para superfícies ligadas por um único vértice).
  - Quebras: feature edges, arestas non-manifold, ângulo vivo.
- **Select Attached Edges / Vertices**: pega arestas (todas, só o perímetro ou só as
  feature edges) e vértices das faces selecionadas.
- **Invert Selection**: inverte sobre o **modelo ativo** inteiro, respeitando os
  filtros ligados. Sem nada selecionado, o resultado é vazio.

### Seleção por limite (Select Specified Threshold)

Escolha a grandeza no menu *Select Threshold*. A janela *Threshold Selection* pede
mínimo e máximo, e o menu *Select* define a faixa. As unidades podem ser diferentes
nos dois campos.

| Opção do menu *Select* | Seleciona | Campo desligado |
|---|---|---|
| Between Min and Max | entre mínimo e máximo | nenhum |
| Above Min | acima do mínimo | máximo |
| Below Max | abaixo do máximo | mínimo |
| Below Min and Above Max | fora da faixa (abaixo do mínimo **ou** acima do máximo) | nenhum |

Grandezas disponíveis:
- **Dihedral Angle** (seleciona **arestas**): ângulo entre as normais das faces que
  compartilham a aresta. Pega também arestas com 3 ou mais faces (non-manifold).
  - Uso na bomba: *Above Min* = 30° marca as quinas vivas. Exemplos: bordo de fuga
    das pás, ponta da lingueta, encontro do flanco da voluta com o anel.
- **Face Area** (seleciona **faces**): área da face.
  - Uso: *Below Max* bem pequeno acha triângulos degenerados. Na bomba, eles
    aparecem no bordo de ataque das pás e na lingueta.
- **Face Quality** (seleciona **faces**): qualidade da face.
  - Uso: *Below Max* acha as faces ruins antes de gerar a malha de volume. Depois,
    confira se elas estão só nas pás e na lingueta.
- **CAD Association**: três opções.
  - *Faces on CAD Face*: faces ligadas a uma face do CAD.
  - *Edges on CAD Edge*: arestas no contorno de faces do CAD. São essas arestas que
    o surface remesher usa para *aligned meshing* e *geometric features*.
  - *Vertices on CAD Vertex*: vértices nos cantos do CAD.
  - A caixa **Select NOT Associated with CAD** inverte a busca. Exemplo de uso:
    depois de um reparo manual, ela mostra o que perdeu o vínculo com o CAD e,
    portanto, não acompanha mais os nomes do STEP.

### Seleção pelos controles (Select on Part Surfaces/Curves)

1. Ligue os filtros de entidade (faces, arestas, vértices). Para *part curves* não
   precisa, porque elas só têm arestas.
2. Clique em **Select Face/Edges on Part Surfaces/Part Curves**, ou na seta abaixo do
   ícone para escolher a variante.
3. Na janela *Select Part Surface/Curves*, marque os itens e clique em **Apply**.

Resultado: só as entidades dos filtros ligados são selecionadas. Por exemplo, com
apenas o filtro de vértices ligado, escolher a part surface `saida` seleciona só os
vértices dela. Uso na bomba: escolher `pas` com o filtro de faces ligado e depois
usar *Show Selected* para inspecionar as 6 pás isoladas.

### Exibição

- **Show/Hide All**, **Show/Hide Selected**, **Show/Hide por part surface**,
  **Grow/Shrink Displayed** (um anel de vizinhos).
- **Depth control**: esconde as seleções que estão atrás de outras superfícies.
  Com transparência ligada, deixa de valer.
- **View snapshots**:
  - *por face*: temporários, somem ao fechar ou no Reset Parts;
  - *por patch*: persistem entre sessões e podem ser salvos no .sim.

### Modos de cor (os mais úteis para a bomba)

- **Part Surface**: confere se cada nome do STEP chegou certo (`pas`, `lingueta` etc.).
- **Face Normal**: verde = normal positiva, vermelho = negativa. Num corpo fechado o
  verde aponta para fora. Use para conferir se os 3 corpos de fluido estão orientados
  de forma consistente.
- **Contact/Interface**: pinta as faces das interfaces. Se aparecer cinza ou outra cor
  no meio de `if_succao`/`if_voluta`, o contato está incompleto.
- **CAD Association**: bege = tem CAD por trás (projeção na malha); cinza escuro =
  sem CAD.
- Qualquer modo diferente do *Default Color* **desliga as cores dos diagnósticos**.

## Checklist para a bomba

- [ ] Importar o STEP com faces nomeadas (gerado em Python).
- [ ] Surface Repair com as **3 partes** no modelo ativo, só para diagnóstico:
      **Execute All** e conferir zero faces que se cruzam, zero non-manifold e zero
      arestas livres (modo *Per-part*).
- [ ] Limites próprios: *Edge Length* < 0,5 mm = 0 e *Global Free Edges* = 0.
- [ ] Modo *Part to part*: só *Duplicate*, *Close proximity* e, às vezes, *Pierced*
      nas duas interfaces (esperado).
- [ ] Diagnóstico **Feature** (sem *Mark features*): ciano em junções reais (pontas
      das pás, lingueta) → *Not a feature error*. Nada de *Fix all*/*Unflag* nas
      `pas`, na `lingueta` e nas interfaces.
- [ ] **Não** usar *Auto-repair* nem *Merge* com *Operate On = Active Model* com as
      3 partes. Os dois estragam as interfaces.
- [ ] Cor *Part Surface*: 19 nomes, conferindo `lingueta`, `porca` e as paredes girantes
      das câmaras (`aro`, `disco_ext`, `cubo_ext`, `eixo`).
- [ ] Cor *Face Normal*: os 3 corpos com verde para fora.
- [ ] Contact Color ligado para conferir as superfícies coincidentes das
      interfaces (entrada e saída do rotor).
- [ ] Se aparecer erro, corrigir no script Python e reimportar, em vez de
      remendar no Surface Repair.
