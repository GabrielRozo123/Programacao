# Fase 4: canal quadrado da peça real

Ponto de partida: `Fase3_CaO_4a1.sim` (27/11/2026), que contém a corrida C.

Muda-se uma coisa por vez. Primeiro a correção da saída, depois a geometria, com a mesma física da corrida C. Só depois a rota etílica. Assim, se algo destoar, a causa é uma só.

## Etapa 0. Conferir se há recirculação na saída

Os dados da Fase 3 indicam que o fluido volta pela saída, por causa da gravidade. Ver `recirculacao_na_saida.md`.

### 0A. Sem licença, em modo somente leitura

Esse modo mostra toda a configuração sem consumir licença, mas o servidor de licença ainda precisa responder na abertura. Nada pode ser alterado nem salvo.

1. `File > Load`. No campo `File`, escolher `Fase3_CaO_4a1.sim` com `Browse`.
2. Clicar em `Query` e anotar o que aparece em `File Info`. Ali está a versão que gravou o arquivo.
3. Em `License`, escolher `Read-Only Mode` e clicar em `OK`. Se a janela `Output` mostrar `Asked for 1 license of ccmpsuite`, repetir com ` -power` no fim do campo `Command`.
4. Abrir os três nós abaixo e tirar um print de cada um:

   | Onde | O que a hipótese prevê |
   |---|---|
   | `Continua > Physics 1 > Models`, lista inteira | `Gravity` aparece e `Constant Density` não aparece |
   | `Continua > Physics 1 > Reference Values` | `Gravity` na direção y, como `[0.0, -9.81, 0.0]`, e `Reference Density` diferente de 868 kg/m³ |
   | `Regions > Canal > Boundaries > Outlet`, com `Physics Conditions` aberto | tipo `Pressure Outlet` |

   Se `Gravity` não aparecer em `Reference Values`, o modelo está desligado. Com `Constant Density`, o programa usa a densidade do próprio fluido como referência, e o efeito não existe. No terceiro print, as opções de refluxo (`Extrapolated` ou `Boundary-Normal`) dizem com qual coluna do cálculo comparar.

5. Comparar:
   - Tudo bate: a causa está confirmada. O tamanho do efeito se mede na 0B.
   - Alguma linha não bate: a hipótese está errada nessa forma. Parar e me mandar os prints.

### 0B. Com licença

1. Abrir `Fase3_CaO_4a1.sim`. Não rodar e não inicializar.
2. Ler dois relatórios, que identificam a corrida C:

   | Relatório | Valor esperado |
   |---|---|
   | Integral de superfície de `Flux_TG` em `Top_Wall` | -5,834040e-10 kg/s |
   | Média volumétrica de `Mass Fraction of TG` | 0,8480426 |

3. Criar o relatório `Minimum` de `Velocity[i]` em `Canal: Outlet` e executar.
   - Valor negativo, da ordem de -20 a -30 mm/s: há recirculação. Seguir.
   - Zero ou positivo: a hipótese está errada. Parar aqui e me mandar o número.
4. Se a 0A não foi feita, abrir agora os três nós dela e comparar.

## Etapa 1. Corrigir a corrida C

São cerca de 30 s de marcha, porque só os últimos 2 mm do canal mudam.

1. `File > Save As`: `Fase3_CaO_4a1_sem_gravidade.sim`.
2. Botão direito em `Physics 1 > Select Models` e desmarcar `Gravity`.
3. Descongelar o escoamento (`Freeze Flow` desmarcado) e congelar as espécies (`Solver Frozen` marcado). Rodar até a pressão estabilizar.
4. Conferir: a menor velocidade na saída não é negativa, e a diferença de pressão total fica perto de 5,3 Pa. Se ela continuar negativa, parar e me mandar os números.
5. Congelar o escoamento, descongelar as espécies e rodar mais 50 s.
6. Comparar com o esperado:

   | Relatório | Esperado |
   |---|---:|
   | Integral de `Flux_TG` em `Top_Wall` | -5,77e-10 kg/s |
   | Média volumétrica de TG | 0,8476 |
   | Média de TG na saída, ponderada pela vazão | 0,8598 |

   O relatório da saída passa a servir. Dele sai a conversão direta, 1 - 0,8598/0,8719 = 1,39%, igual à da parede, e com isso o balanço global fecha.

7. Exportar o perfil de `Velocity[i]` em x = 49 mm e o de TG na mesma linha.

## Etapa 2. Geometria

`File > Save As`: `Fase4_canal_quadrado_metanol.sim`, a partir do arquivo corrigido na Etapa 1. Daqui em diante, só nesse arquivo.

Arquivo: `geometry/canal_quadrado_quarto.step`, um quarto da seção, 29,15 × 0,275 × 0,275 mm.

Importar, separar as faces com `Split by Angle` e nomear:

| Face | Nome | Tipo |
|---|---|---|
| x = 0 | `Inlet` | Velocity Inlet |
| x = 29,15 mm | `Outlet` | Pressure Outlet |
| y = 0 e z = 0 | `Simetria` | Symmetry Plane |
| y = 0,275 mm e z = 0,275 mm | `Parede_cat` | Wall, as duas catalíticas |

Criar a região nova com `Assign Parts to Regions`, um contorno para cada superfície, usando a física que já existe (`Physics 1`). Depois, remover a região antiga. O `Directed Mesh` só executa com a peça já atribuída a uma região.

## Etapa 3. Malha

Usar `Directed Mesh` no lugar de Trimmer com prismas. O domínio é um bloco reto, a malha fica toda de hexaedros, o canto de 90° não precisa de tratamento especial e as três malhas do estudo de convergência saem da mesma receita.

1. Em `Geometry > Operations`, criar a operação `Directed Mesh` com a peça em `Input Parts`.
2. Em `Source Surfaces`, escolher `Inlet`. Em `Target Surfaces`, escolher `Outlet`. As duas precisam estar definidas antes do passo 3.
3. Botão direito em `Directed Mesh > Edit`. No painel, botão direito em `Source Meshes > New Source Mesh > Patch Mesh` e escolher a peça.
4. Em `Mode: Patch Topology`, formar um único patch com os quatro cantos do `Inlet`. As quatro curvas precisam ficar verdes. Vermelho ou amarelo indica patch incompleto.
5. Passar para o outro modo do painel, o da malha. Colocar o mesmo número de divisões em y e em z, com a primeira célula do lado da parede, conforme a tabela.
6. Em `Mesh Distributions`, criar a distribuição ao longo do canal. `Size Specification`: `Number of Layers`, com as divisões em x da tabela. `Stretching Method`: `Constant`.
7. Em `Connected Parts`, no nó com o nome da peça, desativar `Target Surface Mesh Smoothing`. O manual dispensa a suavização em cubos e cilindros, e sem ela a saída repete o espaçamento da entrada.
8. Botão direito em `Directed Mesh > Execute`.

Se a geometria mudar depois, revisar a operação, que pode ficar inválida.

| Malha | Divisões em y e z | Primeira célula na parede | Divisões em x | Células |
|---|---:|---:|---:|---:|
| Grossa | 16 | 6,0 µm | 145 | 37.120 |
| Média | 24 | 4,0 µm | 218 | 125.568 |
| Fina | 36 | 2,7 µm | 327 | 423.792 |

A razão de refinamento é 1,5 nas três direções. Começar pela média.

## Etapa 4. Física e contornos

Ficam como na corrida C: espécies, difusividades iguais, field functions, composição 4:1 e saída igual à entrada. Mudam quatro pontos.

1. Fluxo de espécies composto nas **duas** faces de `Parede_cat`.
2. Simetria nas duas faces internas.
3. `Gravity` fora da lista de modelos. Com gravidade, os planos de simetria deixam de valer.
4. Tempo: testar `Steady` com o escoamento congelado. O problema das espécies é linear, e o regime permanente direto evita esperar os tempos de trânsito junto à parede. Se não convergir, voltar ao transiente da Fase 3.

Criar todos os relatórios e a sonda de linha na saída **antes** de rodar.

## Etapa 5. O que esperar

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

## Etapa 6. Rota etílica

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

Os valores de `washcoat_factor`, `k_cat` e `eta_washcoat` saem de `experimental/saida/resumo.md`, calculados da planilha do laboratório. `washcoat_factor` recebe a carga medida direto, em kg/m², no lugar do produto de `rho_washcoat` por `delta_washcoat`.

Até os dados chegarem, a ordem de grandeza esperada a 1 mm/s é esta, com a constante estimada de três trabalhos publicados (`scripts/cenario_etanol.py`):

| Grandeza | Metanol | Etanol |
|---|---:|---:|
| Número de Damköhler | 0,483 | 0,002 a 0,052 |
| Conversão por passe | 7,11% | 0,04% a 1,16% |
| TG no canto sobre o meio da parede, na saída | 0,49 | 0,90 a 1,00 |

A reação passa a limitar o processo. Uma conversão dez vezes menor que a do metanol não é erro de configuração.

## O que o modelo de canal único não representa

A peça tem 2 × 2 canais e 1,40 mm de lado. Se foi mergulhada na solução, as faces externas também têm catalisador e respondem por **39% da área recoberta**. No leito aleatório, o líquido que passa entre as peças reage nelas. O modelo de canal descreve os outros 61%. Essa parcela precisa entrar na comparação com o reator contínuo.
