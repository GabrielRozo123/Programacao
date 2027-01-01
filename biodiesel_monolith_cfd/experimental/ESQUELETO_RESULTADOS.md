# Esqueleto do capítulo experimental e de validação

Montado antes dos dados, como recomenda Whitesides. Cada seção tem uma pergunta, as tabelas e figuras que a respondem e o que se escreve conforme o resultado.

## 1. Carga e distribuição do CaO nas peças

Pergunta: quanto óxido ficou na peça e onde ele está?

- Tabela: concentração da solução, ganho de massa, teor de CaO por EDX ou FRX, $w$.
- Figura: MEV da seção do canal, peça pura e impregnada, com a mesma escala.
- Se o óxido formar camada, $\delta$ é a espessura medida. Se penetrar na parede, $\delta$ é metade da espessura da cerâmica, 50 µm, e o texto deixa de chamar o recobrimento de *washcoat*.

## 2. Atividade em batelada

Pergunta: qual preparo converte mais e quanto a difusão no poro limita a reação?

- Figura: $-\ln(1-X)$ contra o tempo, para peça inteira em duas rotações, peça moída e peça pura.
- Tabela: $k_\mathrm{cat}$, erro padrão, $R^2$, $\eta$ medido.
- Com etanol e camada de até 4 µm, a estimativa é $\eta$ próximo de 1. Com o óxido dentro da parede, $\eta$ fica entre 0,5 e 0,95. A faixa de 0,18 a 0,62 do Capítulo 3 vale para metanol e camada de 10 µm.
- Se a peça inteira reagir mais rápido na rotação maior, o líquido não se renova nos canais, e a razão entre peça e pó ainda não é $\eta$.

## 3. Parâmetros do modelo atualizados

Pergunta: o regime de operação muda com os valores medidos?

- Tabela: parâmetro, valor da qualificação, valor medido, efeito sobre $Da$.
- Com etanol espera-se $Da$ entre 0,002 e 0,05 (`scripts/cenario_etanol.py`), abaixo do valor de 0,48 calculado com metanol no mesmo canal.
- Cada faixa de $Da$ leva a um texto: abaixo de 0,1, a cinética limita e o ganho do monólito está na área. Entre 0,1 e 10, regime misto. Acima de 10, o transporte limita.

## 4. Simulação da geometria real

Pergunta: o que o canal quadrado muda em relação ao canal plano?

- Tabela: três malhas, índice de convergência de malha.
- Tabela: os três termos do balanço de massa e o resíduo, com a sonda na saída.
- Figura: fração mássica de TG na seção transversal em três posições axiais, com destaque para os cantos.

## 5. Reator contínuo: simulação e experimento

Pergunta: o modelo prevê a tendência com a vazão e com a temperatura?

- Figura: conversão contra vazão, pontos com barra de erro e faixa prevista pelo modelo.
- Tabela: desvio em cada condição.
- Se o modelo superestimar a conversão em todas as vazões, a primeira hipótese a examinar é o líquido que passa por fora dos canais. A segunda é a fase única.

## O que falta decidir

- Parcela da vazão que atravessa os canais no leito aleatório.
- Propriedades da mistura óleo e etanol entre 60 e 70 °C.
- Constante cinética da etanólise: valor de Fonseca (2026) ou o da batelada própria.
