# Recirculação na saída do canal (Fase 3)

Janeiro de 2027. **Situação: hipótese com apoio quantitativo, ainda não conferida no arquivo do STAR-CCM+.**

## O que foi observado

Quatro anomalias das corridas B e C tinham explicações separadas. As quatro estão no texto da qualificação.

1. O perfil de velocidade em x = 49 mm difere do de Poiseuille. A velocidade está 38% acima junto à parede catalítica e 36% abaixo junto à parede inerte. O desvio foi atribuído a um deslocamento de 9 µm da sonda, mas a soma das vazões por célula, com as posições nominais da malha, reproduz a vazão imposta com erro de 0,002%. As posições estão certas.
2. A perda de carga ficou 4,9% acima da analítica.
3. O balanço de massa da corrida B fechava com resíduo de 17%.
4. O relatório de média na saída subestimava o déficit de triglicerídeo por um fator próximo de vinte, nas duas corridas.

## Hipótese

O modelo de gravidade está ativo, na direção -y, e a densidade de referência é diferente dos 868 kg/m³ do fluido. Com densidade variável, o STAR-CCM+ adota 1,0 kg/m³ como padrão. A pressão imposta na saída passa então a ser uniforme, enquanto dentro do canal existe a coluna hidrostática de 9,4 Pa. O fluido sai acelerado por baixo e volta por cima, pelo lado da parede catalítica, com a composição especificada no contorno.

## Teste fora do STAR-CCM+

`scripts/recirculacao_saida.py` resolve o escoamento e a espécie em 2D, sem ajustar nenhum parâmetro. A direção do fluido que volta não está registrada, por isso há duas colunas: refluxo normal é a opção `Boundary-Normal` do programa, e refluxo extrapolado é a `Extrapolated`.

| Grandeza | STAR-CCM+ | sem gravidade | gravidade, refluxo normal | gravidade, refluxo extrapolado |
|---|---:|---:|---:|---:|
| Diferença de pressão total (Pa) | 5,463 | 5,281 | 5,446 | 5,561 |
| TG na parede / alimentação | 0,5518 | 0,5455 | 0,5534 | 0,5523 |
| TG no domínio / alimentação | 0,97264 | 0,97209 | 0,97268 | 0,97263 |
| Conversão (%) | 1,402 | 1,386 | 1,406 | 1,403 |
| TG na saída, média pela vazão bruta | 0,99938 | 0,98614 | 0,99903 | 0,99926 |
| Vazão bruta / vazão líquida na saída | 22,7 | 1,0 | 14,6 | 19,0 |
| Menor velocidade axial na saída (mm/s) | não medida | 0,0 | -19,3 | -26,9 |

O valor de 22,7 foi deduzido do relatório de saída e é o mesmo nas corridas B e C, que têm o mesmo campo de velocidade e composições diferentes.

Com a direção extrapolada, o desvio do perfil em 49 mm tem a mesma forma do medido (correlação de 0,98, a uma célula da sonda) e 79% da amplitude.

O desvio é local. Comparado na mesma linha de corrente, o perfil de triglicerídeo do STAR-CCM+ em 49 mm coincide com a solução em Poiseuille dentro de 0,8% entre 24 e 182 µm da parede. O efeito ocupa os últimos 2 mm do canal.

## Balanço de massa da corrida B

O termo convectivo registrado, 4,17e-10 kg/s, usou a parábola analítica no lugar da velocidade calculada. Com a velocidade do próprio STAR-CCM+ na mesma sonda, ele vale 4,97e-10 kg/s e o resíduo cai de 17% para 2,7%. A reação no último milímetro, entre a sonda e a saída, responde por cerca de 3%. O balanço fecha.

## O que muda nos resultados

| | Corrida C | Esperado sem gravidade |
|---|---:|---:|
| Conversão por passe | 1,402% | 1,386% |
| Número de Damköhler | 0,763 | 0,782 |
| TG na parede | 0,4811 | 0,4757 |

O regime continua misto, e a conclusão sobre a limitação geométrica não muda.

## O que o manual confirma

Páginas do manual instalado, versão 21.02.007, listadas em `starccm_documentacao.md`.

- Com gravidade, a pressão informada na saída é a piezométrica. Ela e a estática só são iguais na altitude de referência.
- A densidade de referência é exigida quando a densidade do fluido é variável, e a pressão dos contornos precisa ser coerente com ela.
- O programa não impede que o fluido entre pelo contorno `Pressure Outlet`. Nesse caso ele aplica a direção escolhida e, na opção `Environmental`, desconta da pressão a parcela dinâmica. São as regras usadas em `scripts/recirculacao_saida.py`.

O mecanismo está de acordo com o manual. Falta saber se ele ocorre no nosso arquivo, e três itens decidem:

1. Se `Gravity` está ligado e em que direção.
2. Qual é o modelo de densidade. O manual só exige a densidade de referência quando a densidade é variável. Segundo a fonte abaixo, com o modelo `Constant Density` o programa usa a densidade do próprio fluido, e a hipótese cai. O procedimento da Fase 3 registra 868 kg/m³ constantes na mistura, mas não registra o modelo escolhido.
3. Qual é a densidade de referência. O valor padrão de 1,0 kg/m³ vem só da fonte abaixo.

## Como conferir e corrigir

A causa pode ser conferida sem licença, em modo somente leitura: Etapa 0A de `starccm_fase4_canal_quadrado_procedimento.md`. O tamanho do efeito e a correção estão nas Etapas 0B e 1.

## Fonte

Volupe, [Hydrostatic pressure considerations in Simcenter STAR-CCM+](https://volupe.com/simcenter-star-ccm/hydrostatic-pressure-considerations-in-simcenter-star-ccm/). Descreve o mesmo caso e a correção.
