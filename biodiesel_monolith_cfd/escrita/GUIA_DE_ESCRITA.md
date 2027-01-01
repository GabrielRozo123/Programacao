# Guia de escrita da dissertação

Vale para todo texto deste projeto: qualificação, dissertação, artigos e legendas.

## 1. De onde vem a voz

O texto é do Gabriel. Os capítulos de `qualificacao/tex/`, revisados por ele em dezembro de 2026, são o modelo de estilo. Antes de escrever, leia duas seções dele do mesmo tipo. O parágrafo novo precisa parecer continuação do dele.

Trecho que ele já revisou não se reescreve. Sugestões vão para `escrita/propostas/`, com o texto atual, o proposto e o motivo. Ele decide.

## 2. O que a medição mostrou

`medir_escrita.py` conta marcas por mil palavras e compara com 26 dissertações e teses de engenharia da UFSC e da UFU, de 2005 a 2021, anteriores aos geradores de texto. A lista está em `fontes_da_referencia.csv`.

| Marca, por mil palavras | Texto gerado por IA | Texto do Gabriel | Mediana humana | Limite (p90) |
|---|---:|---:|---:|---:|
| Anúncio vazio (*merece, convém, registre-se*) | 2,29 | 0,07 | 0,09 | 0,21 |
| *Não X, e sim Y* | 1,11 | 0,21 | 0,00 | 0,25 |
| Dois-pontos no meio da frase | 3,05 | 2,91 | 1,24 | 1,94 |
| Metáfora ou coloquialismo | 1,25 | 0,21 | 0,00 | 0,00 |
| Marcas fora da faixa, no total | 6 | 4 | 2 | 4 |

O texto gerado tinha cerca de 27 vezes mais anúncios vazios que o de uma pessoa. A revisão do Gabriel levou o documento para dentro da faixa humana. O que ainda sobra é o excesso de dois-pontos.

## 3. Como ele reescreve

Pares reais, tirados das edições dele.

| Antes | Depois | Mudança |
|---|---|---|
| O valor de $D_p$ merece escrutínio à parte, por ser o parâmetro mais incerto | Por ser o parâmetro mais incerto do modelo, $D_p$ foi submetido a uma análise de sensibilidade | O anúncio vira ação |
| Registre-se, por fim, que a configuração de reator responde | Além disso, a configuração do reator responde | Conectivo simples |
| Três consequências decorrem disso, e convém separá-las | (cortado, começa direto na primeira) | Nada de contar antes de dizer |
| A estequiometria global esconde o que de fato ocorre | A estequiometria global não explicita as etapas intermediárias da reação | Metáfora vira termo técnico |
| O escoamento enxerga um canal contínuo | O fluido escoa como em um canal contínuo | Sem personificação |
| Permaneceu cravado no valor da alimentação | Permaneceu constante no valor da alimentação | Registro formal |
| O excesso não é, entretanto, gratuito | O emprego de excesso de álcool, entretanto, eleva o custo energético a jusante | Diz o efeito |
| O refino junto à parede não é opcional | O refinamento da malha junto à parede é indispensável | Afirma em vez de negar |
| O valor baixo não constitui deficiência do catalisador, e sim consequência da relação | A baixa conversão por passe decorre diretamente da razão | Afirma em vez de negar |
| A incerteza dominante não é numérica, e sim de parâmetro | A incerteza paramétrica supera o erro numérico | Afirma em vez de negar |
| Diferem de forma apreciável da geometria | Essas dimensões diferem de forma apreciável da geometria | Sujeito explícito |
| Convém contrastar esse valor com o que se obtinha | Esse resultado difere da estimativa preliminar obtida | Compara em vez de anunciar |
| É inviável e, felizmente, desnecessária | Demanda alto custo computacional e pode ser evitada | Sem opinião do narrador |

## 4. Frase e parágrafo

- Sujeito e verbo próximos. A ação fica no verbo (*a malha foi refinada*, em vez de *realizou-se o refinamento*). [Gopen e Swan]
- O que o leitor já conhece abre a frase, e a informação nova fecha. O fim da frase é a posição de maior peso. [Gopen e Swan]
- Depois de *esse, essa, isso*, escreva o nome do que está sendo retomado. [Whitesides]
- Resultado experimental ou de simulação vai no passado. Fato estabelecido vai no presente. [Whitesides]
- O parágrafo de resultado abre com o achado ou com a pergunta que ele responde. A figura entra no meio ou entre parênteses. Em 30 artigos de Harvard, só 1% dos parágrafos de resultados abre citando figura. Nas teses brasileiras medidas são 11%, e no texto do Gabriel, 1%.
- Terceira pessoa e voz impessoal: *adotou-se, foi medido, observou-se*.
- Conectivos que ele usa: *porém, entretanto, além disso, assim, em contrapartida, embora, por outro lado*. Varie, sem abrir toda frase com um deles.
- Sem travessão. Use vírgula, parênteses ou ponto.
- Enumeração de limitações, hipóteses ou etapas vai em lista numerada, com cada item escrito em frase completa. Não usar negrito com ponto final no lugar da lista.
- Listas de três itens só quando forem de fato três.

## 5. O que cada parte precisa responder

- **Introdução.** O objetivo e por que ele importa aparecem logo. Depois, o que outros fizeram e a lacuna.
- **Método.** Outra pessoa da área reproduz o trabalho só com o que está escrito.
- **Resultados.** Títulos específicos. *Conversão por passe e limitação geométrica* informa mais que *Resultados da simulação*.
- **Conclusão.** Responde aos objetivos, um a um, e diz o que muda a partir deles. Não repete o resumo.
- **Resumo.** Até 500 palavras, com os números principais e a faixa de incerteza deles.

O esqueleto vem antes do texto: tabelas vazias, eixos das figuras e a pergunta de cada seção. Whitesides recomenda montá-lo antes de os dados chegarem, e o nosso está em `experimental/ESQUELETO_RESULTADOS.md`.

## 6. Números

- Valor, unidade, incerteza e condição em que foi obtido.
- Algarismos significativos compatíveis com a resolução da medida.
- Toda comparação diz contra o quê, e as duas grandezas têm a mesma definição.
- Número sem fonte no repositório não entra. Use `\pendente{...}`.
- `\num`, `\SI` e `\SIrange` do siunitx, com vírgula decimal.

## 7. Formato

**Qualificação.** A IN CPG/FEQ 01/2019 pede proposta escrita entregue à comissão com 8 dias de antecedência e apresentação pública de até 50 minutos. Ela não fixa margens nem extensão. O documento atual segue o modelo da qualificação do professor Suppino.

**Dissertação.** A IN CCPG 06/2025 é obrigatória. O que muda em relação ao `main.tex` atual:

| Item | Hoje | Exigido na dissertação |
|---|---|---|
| Margens (superior, esquerda, direita, inferior) | 2,5 / 3,0 / 2,5 / 2,5 cm | 3,0 / 3,0 / 2,0 / 2,0 cm |
| Recuo de parágrafo | 1,25 cm | 2,0 cm |
| Páginas pré-textuais | numeradas em romanos | contadas, sem número |
| Numeração do texto | recomeça em 1 | arábica, contínua desde a primeira folha, no alto à direita |
| Abstract | ausente | obrigatório |
| Ficha catalográfica e folha de aprovação | ausentes | obrigatórias |
| Agradecimento à agência | ausente | obrigatório se houver bolsa ou auxílio |
| Arquivo final | PDF | PDF/A, sem páginas em branco |

Fonte 12 e espaçamento 1,5 já atendem.

**Citações e referências.** Valem a NBR 10520:2023 e a NBR 6023:2025. O `biblatex-abnt` 5.0 atende às duas e exige `biblatex` 3.22 e `biber` 2.22. Confira a versão do TeX Live no Overleaf antes da entrega.

**Figuras.** Sem ponto final no título, sem travessão nas anotações e sem texto sobre as curvas. O título fica só na legenda do documento. Os símbolos são os mesmos do texto.

## 8. Ordem de trabalho

1. `dissertacao-analista` transforma as medidas em parâmetros.
2. `dissertacao-redator` escreve a partir do esqueleto.
3. `dissertacao-conferente` refaz as contas.
4. `dissertacao-estilo` passa o medidor e compara com a voz do Gabriel.
5. `dissertacao-formato` e `dissertacao-banca` entram só na véspera de entrega.

Um agente por vez, sobre um trecho definido. Sem rodadas em massa, que esgotam o limite de uso.

## Fontes

- WHITESIDES, G. M. Whitesides' Group: writing a paper. *Advanced Materials*, v. 16, n. 15, p. 1375-1377, 2004. Harvard.
- GOPEN, G. D.; SWAN, J. A. The science of scientific writing. *American Scientist*, v. 78, n. 6, p. 550-558, 1990.
- KOBAK, D. et al. Delving into LLM-assisted writing in biomedical publications through excess vocabulary. *Science Advances*, v. 11, n. 27, 2025.
- UNICAMP. Instrução Normativa CCPG 06/2025.
- FEQ/UNICAMP. Instrução Normativa CPG/FEQ 01/2019.
