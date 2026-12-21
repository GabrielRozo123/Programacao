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
   - **Export for reporting**: grava também os campos auxiliares de que os
     relatórios precisam, para recalcular relatórios a partir do `.simh`. Vem
     desligado.
   - **Export inputs at non-native locations**: além dos centros das faces, grava
     os valores interpolados nos **vértices** das superfícies. É o que permite cenas
     com **contorno suavizado** (*smooth*). Deixa o arquivo bem maior.
   - Um field function de valor único, como o de um relatório, gravado no `.simh`
     não pode ser usado também numa propriedade de valor único, como uma condição
     inicial. Isso gera um erro não fatal.
   - Ao gravar **Regions** que compartilham interface, selecione as **duas**
     regiões, senão dá erro de servidor. Na bomba, seriam as 3.
5. **Compression mode** (o arquivo comprimido é `.hdf5`):
   - *Off*: sem compressão;
   - **Lossless**: o padrão, sem perda de precisão;
   - *Lossy*: guarda só *Preserved Digits* dígitos significativos (de 1 a 8). Com
     compressão máxima, as streamlines podem sumir, porque as velocidades baixas se
     perdem.

   Só a malha e os campos são comprimidos; as coordenadas não.
6. **Frequência:** *[histórico] > Update > Trigger*. Pode ser *Iteration*, *Time
   Step* ou *Delta Time* (com Start, Stop e Frequency), ou um *Update Event* criado
   em *Automation*.
7. Rode.

**Snapshot manual:** pare a rodada, clique com o direito no histórico e escolha
**Create Snapshot**, dê um nome e continue a rodada. O snapshot entra antes dos
estados gravados.

**Ações no nó do histórico:**
- *Rescan*: lê estados novos;
- *Clear*: apaga os dados; o arquivo é recriado na próxima gravação;
- *Delete*: tira o nó da árvore, mas **não** apaga o arquivo;
- *Create Recorded Solution View*: cria outra view do mesmo arquivo.

No nó *Solution Histories*: *New*, *Load* e *Rescan All Files*. A propriedade
*State* mostra quantos estados já foram gravados, e *Auto-Rescan* mantém a view
sincronizada durante a rodada.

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

## Animar (Animating Solution Views)

Pode ser feito pelo **Screenplay** ou pelo nó **Animation** da Solution View.

- **Animation Mode:**
  - *State Index*: pela ordem dos estados;
  - *Iterations*: para casos permanentes;
  - *Time Steps*: para transientes;
  - *Solution Time*: pelo tempo físico.

  Cada modo cria um sub-nó, por exemplo *State Index Animation*, com estas
  propriedades:
  - **Cycle Time**: quanto tempo leva para percorrer todos os estados;
  - **Auto-Range**: preenche *Start* e *End* sozinho;
  - **Start** e **End**: o primeiro e o último estado.
- **Quadros por ciclo** = *Cycle Time* × *Target frame rate (fps)* da cena.
  - Com menos quadros que estados, alguns estados são pulados.
  - Com mais quadros, os estados se repetem.
  - Os estados **não são interpolados**: a troca de um estado para o outro é seca.
  - Só as varreduras de plano e as animações de vetores são interpoladas.
- **Vídeo** (*Write animation*): *Frame Rate*, *Start Time* e **Animation
  Length**. Para tocar **uma vez em velocidade normal**, use *Animation Length* =
  *Cycle Time*. Com o dobro do tempo, o vídeo repete duas vezes. Com o dobro de
  estados no mesmo tempo, sai mais fluido.
- **Streamlines animadas:**
  1. crie o derived part *Streamline* e ponha-o nos **Inputs** do histórico, com as
     funções desejadas;
  2. rode pelo menos 1 passo;
  3. no displayer de streamline, defina *Representation* = a view;
  4. em *Animations*, defina **Animation Mode = Tracers**.

  Os "tracers" correm ao longo das linhas.
- **Câmera seguindo o objeto que se move:** em *[cena] > Attributes > View*, defina
  *Coordinate System Representation* = a view e *Coordinate System* = o sistema
  gerenciado pelo movimento. Displayers e a anotação *Solution Time* recebem a
  mesma *Representation*. Na bomba, isso deixa a câmera "parada no rotor":
  vista no referencial do rotor, a voluta é que gira.

## Relatórios e monitores (Sampling Data Values)

- **Cada relatório cria um field function** chamado `Report: <nome>`, que pode ser
  usado em outros field functions e expressões. Renomear o relatório renomeia o
  field function.
- Com **várias parts** no mesmo relatório, ele dá o total e também o valor por
  part. O monitor pode mostrar os valores por part (*per-part basis*). Na bomba,
  isso dá o torque de cada componente no mesmo relatório (`pas`, `cubo`, `disco`).
- Force e Moment aceitam outro *Coordinate System* e divisão em **bandas**: por
  exemplo, o torque por faixa de raio da pá.
- Minimum e Maximum podem mostrar outros campos no mesmo local.
- **Run Report** (clique com o direito) imprime o valor no Output, em uma aba por
  relatório. **Run all reports** roda todos.
- **Create Annotation from Report**: põe o valor do relatório **na cena**. Por
  exemplo, `H` e `P_eixo` aparecendo ao vivo no vídeo.
- Monitores de field function com caracteres não alfanuméricos no nome precisam
  de chaves: `{MassFlow} * 2`.
- Um relatório usado por um monitor não pode ser apagado, e um monitor usado num
  gráfico também não.

## Histórico de campo (Field History)

É um monitor que guarda os **N últimos valores** de um campo em cada célula ou
face, numa janela deslizante. Ele cria os field functions *History of X Sample 0*
(o mais recente), *Sample 1* etc.
- Para criar: clique com o direito em *Monitors > New Field History*, ou num field
  function e escolha *Create Field History*. O campo não muda depois de criado.
- Com malha móvel, o valor é o da célula, onde quer que ela esteja no momento.
- Gasta memória: células × N amostras.
- Amostras ainda não coletadas aparecem cinza na cena. Use `alternateValue` para
  evitar isso.
- Na bomba, serve para **dp/dt** (o tutorial *Pressure Time Derivative*) ou para
  fazer um mapa de flutuação de pressão na voluta. É opcional.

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
   - `Plano_meridional`: origem (0, 0, 0), normal **(1, 0, 0)**, ou seja, o plano
     x = 0. Mostra as câmaras laterais, o olho do rotor e o tubo de sucção.
     **Não use y = 0:** a face `lingueta` está exatamente nesse plano, e o corte
     coincidiria com uma parede.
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
   - **Export inputs at non-native locations:** ligado, para os contornos
     suavizados no vídeo.
   - **Update:** Trigger **Time Step**, Frequency **2**. São 180 quadros por volta,
     7.5 s de vídeo a 24 fps.
   - (Opcional) Uma **Streamline** semeada na `entrada`, também nos Inputs, para os
     *tracers* animados atravessando a bomba.
3. **Stopping Criteria > Maximum Physical Time:** **0.4552 s** (11 voltas). Rode
   mais uma volta, uns 16 min na M1.
4. **Na cena:**
   - arraste a view `bomba_volta11`;
   - crie o *Motion Transform* (`Rot1450`) para as pás girarem;
   - no *Animation* da view, use *Time Steps*, **Cycle Time 7.5 s** e a cena a
     **24 fps**, ou seja, 1 quadro por estado;
   - *Write animation* com **Animation Length 7.5 s** e **24 fps**;
   - ponha `H` e `P_eixo` na cena com *Create Annotation from Report*.

Tamanho esperado: alguns MB por quadro, ~1 GB por volta. Para streamlines 3D e
isosuperfícies, use a solução final do `.sim` (um instante só) e não o `.simh`.

## Vídeo com gráficos andando junto (`pos/compor_video.py`)

O STAR grava o vídeo da cena; o script põe ao lado os gráficos dos monitores, com
a curva desenhada até o instante do quadro e o valor atual em destaque. O título
fica no topo, e a saída é um MP4 1920×1080 para o LinkedIn.

1. **Cena:**
   - no Geometry, **só as `pas`**: o `disco` fica na frente do plano e esconde o
     campo dentro do rotor quando a câmera olha de +z;
   - escala de cores fixa.
2. **Vídeo da cena no STAR:** *Write Animation*, com **1080×960** (o espaço
   reservado no quadro final), 24 fps e Animation Length = Cycle Time (7.5 s).
3. **CSV da 11ª volta:** exporte os monitores de novo; eles agora cobrem até
   0.4552 s.
4. Rode:
   ```
   python compor_video.py cena.mp4 pasta_csvs --t-ini 0.41379 --t-fim 0.45517 \
       --grandezas "Mz_rotor (N-m)" "p_lingueta (Pa)" -o bomba_linkedin.mp4
   ```
   - Grandezas aceitas: `H (m)`, `P_eixo (W)`, `eta` e `mdot_out (kg/s)`. O
     torque aparece positivo e a pressão em kPa.
   - Para uma gravação de tela, recorte a cena com `--crop W:H:X:Y`.
   - Os textos do topo mudam com `--titulo` e `--subtitulo`.

**Etapa 3 (DEM), gráficos "ao vivo" durante a rodada:**
1. Em *[cena] > Attributes > Update*, ligue **Save To File**, com Trigger Time
   Step, a frequência desejada e a resolução 1080×960. O STAR salva um PNG por
   atualização.
2. Passe a **pasta de PNGs** no lugar do MP4, com `--t-ini` e `--t-fim` iguais ao
   primeiro e ao último instante salvos.
