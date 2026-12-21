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

## Checklist para a bomba

- [ ] Importar o STEP com faces nomeadas (gerado em Python).
- [ ] Surface Repair só para diagnóstico: zero faces que se cruzam, zero
      non-manifold, zero arestas livres.
- [ ] Contact Color ligado para conferir as superfícies coincidentes das
      interfaces (entrada e saída do rotor).
- [ ] Se aparecer erro, corrigir no script Python e reimportar, em vez de
      remendar no Surface Repair.
