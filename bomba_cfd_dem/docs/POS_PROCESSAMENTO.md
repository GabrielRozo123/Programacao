# Pós-processamento: dados transientes (STAR-CCM+ 2602/2612)

Resumo próprio da documentação (*Post-Processing > Transient Solution Data*), com a
receita aplicada à bomba. Os PDFs vieram do manual da 2602 (21.02).

## A ideia

- Num transiente, o `.sim` guarda **só o último passo**. Para animar ou reprocessar
  o que aconteceu ao longo do tempo, é preciso gravar os campos durante a rodada num
  **arquivo de histórico `.simh`**.
- **Planeje antes de rodar:** o que não foi gravado não volta.
- Um `.simh` só funciona com o `.sim` que o criou.
- Se você mover ou apagar o `.simh`, as cenas que usam esse arquivo deixam de
  aparecer. Para refazer a ligação: clique com o direito em *Solution Histories* e
  escolha **Load**. Dá para carregar vários `.simh` de uma vez, para comparar casos.
- **A malha só é gravada quando muda.** Com movimento de corpo rígido (o nosso
  rotor), só as coordenadas dos vértices são regravadas, não a conectividade.
- **Movimentos e sistemas de coordenadas são gravados sozinhos:** origem, eixo,
  rotação, ângulo e matrizes de transformação.
- **Atalho sem `.simh`:** mande a cena exportar um MP4 a cada passo (*Saving Scene
  Images to File*). Serve para acompanhar a rodada. Não dá para mudar a cena depois.

## Gravar (Solution History)

1. **Salve o `.sim` antes**, para o `.simh` ficar com caminho relativo a ele.
2. Clique com o direito em **Solution Histories > New...**, dê um nome e salve num
   disco com espaço. O STAR cria:
   - o nó em *Solution Histories*. O asterisco vermelho indica que ele vai gravar
     (propriedade **Auto-record**);
   - uma **Solution View** com o mesmo nome em *Solution Views*.
3. **O que gravar:**
   - **Inputs:** objetos avulsos, como boundaries, part surfaces e **derived parts**
     (planos, sondas). É o **recomendado**, porque gera arquivos pequenos;
   - **Regions:** grava todas as células da região. O arquivo fica grande e a
     gravação fica cara. Use só se precisar de dados de volume (streamlines 3D,
     isosuperfícies).
   - Crie os derived parts **antes** de rodar e ponha-os nos Inputs: interpolar
     depois, a partir do `.simh`, é menos preciso.
   - Não podem ser gravados: *cell surface*, *threshold* e *vortex core*, que são
     dados de volume. Um derived part com `/` no nome é ignorado, com aviso.
4. **Functions:** clique em "..." e escolha os escalares e vetores.
   - *Export for reporting* permite calcular relatórios a partir do `.simh`.
   - *Export inputs at non-native locations* também existe; veja as *Solution
     History Properties*.
5. **Compression mode:** *Lossless*, que é o padrão. Só a malha e os campos são
   comprimidos; as coordenadas não.
6. **Frequência:** *[histórico] > Update > Trigger*. Pode ser *Iteration*, *Time
   Step* ou *Delta Time* (com Start, Stop e Frequency), ou um *Update Event* criado
   em *Automation*.
7. Rode.

**Snapshot manual:** pare a rodada, clique com o direito no histórico e escolha
**Create Snapshot**, dê um nome e continue a rodada. O snapshot entra antes dos
estados gravados.

**Para limpar o histórico ao rodar de novo:** *Solution > Clear Solution*, com
**Recorded Solution History** marcado.

## Ler (Solution Views)

| Para | Como |
|---|---|
| Escolher o instante | Na Solution View: *State Name*, *State Index*, *Iteration*, *Time Step* ou *Solution Time* |
| Aplicar numa cena | Arrastar a Solution View (ou a *Representation* dela) para a cena, ou mudar a *Representation* do displayer |
| Animar | Com a cena aberta, clique com o direito na Solution View > **Animation > Play** |
| Fazer o rotor girar na animação | *Tools > Transforms > New Graphics Transform > Motion Transform*: Motion = `Rot1450`, *Recorded Representation* = a view. No displayer das peças do rotor: *Transform* = esse transform |
| Refazer um gráfico no tempo | No relatório, *Representation* = a view. Depois *Create Monitor and Plot from Report* e *Animation > Play* |
| Expression report | Não tem *Representation*. Faça um field function com a mesma expressão e um relatório *Maximum* dele |
| XY plot ou tabelas | *Representation* = a view |
| Comparar lado a lado | *Create Recorded Solution View* várias vezes, uma cena para cada view |

## Snapshots (casos permanentes)

Servem para comparar soluções permanentes no mesmo `.sim`. Na bomba, por exemplo,
para a curva H-Q no MRF:
1. histórico com **Auto-record desligado**;
2. rode até convergir e use **Create Snapshot** (por exemplo, `Q060`);
3. *Clear Solution*, mude a vazão, rode e use **Create Snapshot** de novo;
4. depois, uma Solution View por snapshot e cenas lado a lado.

## Receita da bomba: 1 volta gravada (a 11ª)

Depois das 10 voltas da M1 (exporte antes os CSV dos monitores):

1. **Derived parts** (todos com Input = as 3 regiões):
   - `Plane Section` em z = 10.5 mm, que já existe;
   - `Plano_meridional`: origem (0, 0, 0), normal (0, 1, 0). Mostra as câmaras
     laterais e o olho do rotor.
2. Clique com o direito em **Solution Histories > New...** e crie `bomba_volta11`:
   - **Inputs:**
     - os 2 planos;
     - Rotor: `pas`, `cubo`, `disco`;
     - Voluta: `voluta`, `lingueta`, `bocal`;
     - a sonda `sonda_lingueta`.
   - **Regions:** nenhuma.
   - **Functions:**
     - *Pressure*;
     - *Total Pressure > Lab Reference Frame*;
     - *Velocity > Lab Reference Frame* (vetor);
     - *Velocity > ReferenceFrame for Rot1450* (vetor relativo ao rotor);
     - *Turbulent Kinetic Energy*;
     - *Wall Shear Stress* (vetor).
   - **Update:** Trigger **Time Step**, Frequency **2**. São 180 quadros por volta,
     7.5 s de vídeo a 24 fps.
3. **Stopping Criteria > Maximum Physical Time:** **0.4552 s** (11 voltas). Rode
   mais uma volta, uns 16 min na M1.
4. **Na cena:** arraste a view `bomba_volta11` e crie o *Motion Transform* para as
   pás girarem. Depois *Animation > Play*, e o vídeo sai por exportação MP4 ou por
   Screenplay.

Tamanho esperado: alguns MB por quadro, ~1 GB por volta. Para streamlines 3D e
isosuperfícies, use a solução final do `.sim` (um instante só) e não o `.simh`.
