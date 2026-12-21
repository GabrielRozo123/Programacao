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
- [ ] Surface Repair só para diagnóstico: **Execute All** e conferir zero faces que se
      cruzam, zero non-manifold e zero arestas livres (modo *Per-part*).
- [ ] Modo *Part to part*: só as **faces duplicadas** das duas interfaces (esperado).
- [ ] Cor *Part Surface*: 19 nomes, conferindo `lingueta`, `porca` e as paredes girantes
      das câmaras (`aro`, `disco_ext`, `cubo_ext`, `eixo`).
- [ ] Cor *Face Normal*: os 3 corpos com verde para fora.
- [ ] Contact Color ligado para conferir as superfícies coincidentes das
      interfaces (entrada e saída do rotor).
- [ ] Se aparecer erro, corrigir no script Python e reimportar, em vez de
      remendar no Surface Repair.
