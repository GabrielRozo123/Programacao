# CaO com etanol: que velocidade esperar

Janeiro de 2027. **Situação: estimativa. A batelada do laboratório confirma ou corrige.**

## Pergunta

A constante usada na Fase 3 é de Melo (2023), com metanol. Com etanol, quanto muda?

## Como foi estimado

Nenhum dos trabalhos abaixo deu a constante por massa de CaO. Ela foi calculada do rendimento final, supondo primeira ordem em triglicerídeo:

k = -ln(1 - X) / t × V / m_CaO

Um ponto final não mostra a indução nem o equilíbrio. O valor serve para planejar ensaio e para saber a ordem de grandeza.

| Fonte | Condição | Resultado | k (m³/kg s) | Melo / este | O que foi lido |
|---|---|---:|---:|---:|---|
| Watcharathamrongkul et al. (2010) | soja, 9:1, 70 °C, 13,8% de catalisador, 10 h | 96,3% | 1,17e-6 | 45 | resumo |
| Guebara (2021) | soja, 20:1, 70 °C, 5% de CaO, 12 h | 80% | 1,90e-6 | 28 | tese completa |
| Đokić-Stojanović et al. (2019) | girassol, 12:1, 70 °C, 1,374 mol/L de CaO, 4 h | 89,7% | 2,05e-6 | 26 | resumo |

Faixa adotada: 1,2e-6 a 3,6e-6 m³/(kg s), de 15 a 45 vezes abaixo de Melo (2023). Conta em `scripts/cenario_etanol.py`, no repositório `Programacao`.

## O que muda no canal real

Canal quadrado de 0,55 mm e 29,15 mm de comprimento, a 1 mm/s.

| Grandeza | Metanol | Etanol |
|---|---:|---:|
| Número de Damköhler | 0,483 | 0,002 a 0,052 |
| Conversão por passe | 7,11% | 0,04% a 1,16% |
| Tempo de contato para converter metade | minutos | 0,5 a 15 h |

1. O regime deixa de ser misto e passa a ser limitado pela reação. A conclusão da Fase 3 sobre a limitação geométrica vale para o metanol e não pode ser estendida ao etanol sem medida.
2. Passam a contar a massa de CaO e o tempo de contato.
3. O reator contínuo precisa de vazão baixa ou de reciclo.

## Cuidados para os ensaios

- Guebara (2021) mostrou que só o cálcio dissolvido, sem o sólido, rendeu cerca de 19% em éster. O ensaio de retirada das peças é indispensável.
- Com poucas peças a conversão fica perto de zero em 8 h. A planilha do laboratório tem uma aba para planejar a massa de peças.

## A buscar

- Fonseca (2026): a dissertação do próprio grupo, a 70 °C e 9:1, deve trazer a constante com etanol. Reler com essa pergunta.
- Veličković et al. (2016), *Kinetics of the sunflower oil ethanolysis using CaO as catalyst*, CICEQ 22(4), 409-418, DOI 10.2298/CICEQ160106003V. Ajusta um modelo cinético completo e dá energia de ativação. Ainda não lido.

## Referências

- WATCHARATHAMRONGKUL, K. et al. *Calcium oxide based catalysts for ethanolysis of soybean oil*. 2010. [Registro AGRIS](https://agris.fao.org/search/en/records/6473a46e13d110e4e7a791bf)
- GUEBARA, P. F. *Síntese e caracterização de catalisadores à base de CaO dopados com diferentes metais para a produção de biodiesel etílico*. Tese, UNESP, São José do Rio Preto, 2021. [Repositório UNESP](https://repositorio.unesp.br/server/api/core/bitstreams/455aa802-6920-4af5-9524-a91e390b1d58/content)
- ĐOKIĆ-STOJANOVIĆ, D. et al. *Journal of the Serbian Chemical Society*, 2019. [Registro DOAJ](https://doaj.org/article/cc70877fcc35416890b590ce70aa01e4)
