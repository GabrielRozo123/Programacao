# Fase 4: canal quadrado da peça real

Ponto de partida: `Fase3_CaO_4a1.sim` (27/11/2026), que contém a corrida C.

Muda-se uma coisa por vez. Primeiro a geometria, com a mesma física da corrida C. Só depois a rota etílica. Assim, se algo destoar, a causa é uma só.

## Etapa 0. Conferir o arquivo e tirar uma dúvida antiga

1. Abrir `Fase3_CaO_4a1.sim`. Não rodar e não inicializar.
2. Ler dois relatórios, que servem de impressão digital da corrida C:

   | Relatório | Valor esperado |
   |---|---|
   | Integral de superfície de `Flux_TG` em `Top_Wall` | -5,834040e-10 kg/s |
   | Média volumétrica de `Mass Fraction of TG` | 0,8480426 |

   A média de superfície de TG na parede pode voltar errada depois de reabrir o arquivo. É o defeito conhecido, e não indica problema na solução.

3. Perda de carga. Criar dois planos (`Derived Parts > New > Section > Plane`), normais a x, em x = 10 mm e x = 40 mm. Ler a média de superfície da pressão em cada um.
   - Entre os planos, a solução analítica prevê **3,124 Pa**.
   - Se a leitura concordar, os 4,9% de excesso vêm da entrada com velocidade uniforme, e o texto da Seção 3.1 precisa ser corrigido.

4. `File > Save As`: `Fase4_canal_quadrado_metanol.sim`. Daqui em diante, só nesse arquivo.

## Etapa 1. Geometria

Arquivo: `geometry/canal_quadrado_quarto.step`, um quarto da seção, 29,15 × 0,275 × 0,275 mm.

Importar, separar as faces com `Split by Angle` e nomear:

| Face | Nome | Tipo |
|---|---|---|
| x = 0 | `Inlet` | Velocity Inlet |
| x = 29,15 mm | `Outlet` | Pressure Outlet |
| y = 0 e z = 0 | `Simetria` | Symmetry Plane |
| y = 0,275 mm e z = 0,275 mm | `Parede_cat` | Wall, as duas catalíticas |

Criar a região nova com a física que já existe (`Physics 1`) e remover a região antiga.

## Etapa 2. Malha

Usar `Directed Mesh` no lugar de Trimmer com prismas. O domínio é um bloco reto, a malha fica toda de hexaedros, o canto de 90° não precisa de tratamento especial e as três malhas do estudo de convergência saem da mesma receita.

- Superfície de origem: `Inlet`. Superfície de destino: `Outlet`.
- `Patch Mesh` na origem: o mesmo número de divisões em y e em z, com espaçamento concentrado do lado da parede.
- `Volume Distribution`: divisões uniformes em x.

| Malha | Divisões em y e z | Primeira célula na parede | Divisões em x | Células |
|---|---:|---:|---:|---:|
| Grossa | 16 | 6,0 µm | 145 | 37.120 |
| Média | 24 | 4,0 µm | 218 | 125.568 |
| Fina | 36 | 2,7 µm | 327 | 423.792 |

A razão de refinamento é 1,5 nas três direções. Começar pela média.

## Etapa 3. Física e contornos

Ficam como na corrida C: espécies, difusividades iguais, field functions, composição 4:1 e saída igual à entrada. Mudam três pontos.

1. Fluxo de espécies composto nas **duas** faces de `Parede_cat`.
2. Simetria nas duas faces internas.
3. Tempo: testar `Steady` com o escoamento congelado. O problema das espécies é linear, e o regime permanente direto evita esperar os tempos de trânsito junto à parede. Se não convergir, voltar ao transiente da Fase 3.

Criar todos os relatórios e a sonda de linha na saída **antes** de rodar.

## Etapa 4. O que esperar

Valores calculados fora do STAR-CCM+ por `scripts/referencia_canal_quadrado.py`, com a mesma física da corrida C e velocidade média de 1 mm/s. Essa velocidade serve à comparação com a Fase 3. A do ensaio depende da vazão que o laboratório vai usar.

| Grandeza | Esperado |
|---|---:|
| Velocidade máxima sobre a média | 2,096 |
| Perda de carga desenvolvida | 28,8 Pa, mais o efeito da entrada |
| Fração de TG na parede, sobre a alimentação | 0,600 |
| Fração de TG no domínio, sobre a alimentação | 0,890 |
| Número de Damköhler | 0,483 |
| Conversão por passe | 7,11% |
| Fração de TG no canto, na saída | 0,29 da alimentação |
| Fração de TG no meio da parede, na saída | 0,60 da alimentação |

Desvio de até 2% indica que o modelo está certo. Acima disso, parar e investigar antes de seguir.

No canto do canal, o triglicerídeo cai à metade do que há no meio da parede. O catalisador depositado ali trabalha menos, o que interessa à leitura das micrografias.

## Etapa 5. Rota etílica

Renomear as espécies existentes, sem apagar nem criar: MeOH passa a EtOH e FAME passa a FAEE. Os arranjos de composição são posicionais, e criar espécies novas os embaralha.

| Entrada | Valor |
|---|---|
| Massa molar do etanol | 46,069 |
| Massa molar do FAEE | 306,038 |
| `Flux_TG` | `-872.000*${r_wall}` |
| `Flux_EtOH` | `-138.207*${r_wall}` |
| `Flux_FAEE` | `918.113*${r_wall}` |
| `Flux_GL` | `92.094*${r_wall}` |
| Composição de entrada, 9:1 | TG 0,6777 e EtOH 0,3223 |

Faltam a constante cinética da etanólise, as propriedades da mistura e a carga real de CaO. Ver `experimental/PERGUNTAS_LABORATORIO.md`.

## O que o modelo de canal único não representa

A peça tem 2 × 2 canais e 1,40 mm de lado. Se foi mergulhada na solução, as faces externas também têm catalisador e respondem por **39% da área recoberta**. No leito aleatório, o líquido que passa entre as peças reage nelas. O modelo de canal descreve os outros 61%. Essa parcela precisa entrar na comparação com o reator contínuo.
