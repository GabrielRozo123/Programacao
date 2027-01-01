# Propostas de 1º de janeiro de 2027

Cada item traz o arquivo, o trecho a localizar e o texto para colocar no lugar. A parte A pode entrar na próxima versão. A parte B espera a conferência no STAR-CCM+, porque os números vão mudar.

# Parte A. Podem entrar já

## A1. Faixa de espessura recomendada

Arquivo: `tex/cap2_modelagem.tex`
Motivo: a faixa de 10 a 15 µm só vale para o maior valor de $D_p$ da literatura e para a constante cinética adotada.

LOCALIZAR
```latex
retorno é inferior a três pontos percentuais. Essa recomendação foi repassada à
equipe responsável pelas impregnações.
```
SUBSTITUIR
```latex
retorno é inferior a três pontos percentuais. Essa recomendação foi repassada à
equipe responsável pelas impregnações.

Essa faixa depende da difusividade no poro, pois a espessura correspondente a uma
dada fração da taxa máxima é proporcional a $\sqrt{D_p/k_v}$. Mantida a constante
cinética adotada, o extremo inferior dos valores de \textcite{Fonseca2026} leva às
mesmas frações entre \SI{2.6}{\micro\meter} e \SI{3.9}{\micro\meter}, de modo que
o intervalo de \SIrange{10}{15}{\micro\meter} corresponde à maior difusividade
relatada. A microscopia eletrônica das peças impregnadas indicará ainda se o óxido
forma uma camada sobre a parede ou se penetra na cerâmica, caso em que a espessura
relevante para a difusão é metade da parede do canal, \SI{50}{\micro\meter}.
```

## A2. Hipótese da solução de Lévêque

Arquivo: `tex/cap1_revisao.tex`
Motivo: a dedução exige concentração de parede uniforme, e o texto dizia não haver hipótese adicional. O desvio foi calculado em `scripts/verificacao_independente_canal.py`.

LOCALIZAR
```latex
Com ela, a Equação~\eqref{eq:cdleveque} reduz-se à equação diferencial ordinária
```
SUBSTITUIR
```latex
Com ela, e supondo $C_w$ uniforme ao longo de $x$, a
Equação~\eqref{eq:cdleveque} reduz-se à equação diferencial ordinária
```

LOCALIZAR
```latex
e~\ref{cap:cronograma}, decorre portanto diretamente do balanço entre convecção
e difusão na camada, sem nenhuma hipótese adicional.
```
SUBSTITUIR
```latex
e~\ref{cap:cronograma}, decorre portanto diretamente do balanço entre convecção
e difusão na camada.

No canal catalítico, entretanto, a concentração de parede diminui ao longo de $x$,
situação intermediária entre a de parede com concentração uniforme e a de parede
com fluxo uniforme. Nesse segundo caso o expoente é o mesmo, e o coeficiente é
maior pelo fator $\Gamma(2/3)\,\Gamma(4/3) \approx \num{1.21}$. Com a cinética
adotada neste trabalho, a solução numérica do problema fornece coeficiente local
\SI{17}{\percent} superior ao da Equação~\eqref{eq:kmleveque} a
\SI{1}{\milli\meter} da entrada e \SI{9}{\percent} superior na saída.
```

## A3. Rota alcoólica

Arquivo: `tex/cap4_cronograma.tex`
Motivo: a rota foi definida na reunião de dezembro. Falta uma referência para a saponificação, marcada no texto.

LOCALIZAR
```latex
\subsection{Decisão quanto à rota alcoólica}

Permanece em aberto a definição da rota a ser modelada em definitivo. A rota
metílica, à qual correspondem os parâmetros de \textcite{Melo2023} empregados
até aqui, opera a \SI{65}{\celsius} com razão molar de \num{4}:\num{1}. A rota
etílica, estudada por \textcite{Fonseca2026} a \SI{70}{\celsius} e razão de
\num{1}:\num{9}, apresenta vantagens de origem da matéria-prima no contexto
brasileiro, mas cinética mais lenta e separação mais difícil. A decisão será
tomada em conjunto com a orientação, e o modelo está estruturado de modo a
acomodar qualquer das duas sem alteração de sua formulação.
```
SUBSTITUIR
```latex
\subsection{Rota alcoólica}

Os ensaios serão conduzidos com óleo de soja e etanol, entre
\SI{60}{\celsius} e \SI{70}{\celsius}, faixa limitada pela evaporação do álcool e
próxima da condição de \SI{70}{\celsius} e razão molar óleo:etanol de
\num{1}:\num{9} estudada por \textcite{Fonseca2026}. Na etanólise, os
catalisadores homogêneos alcalinos favorecem a saponificação
\pendente{incluir referência}, o que reforça o interesse pelo catalisador sólido.

Com a mudança de álcool, a estequiometria passa a envolver etanol e ésteres
etílicos, a composição de entrada acompanha a nova razão molar, e a constante
cinética de \textcite{Melo2023}, obtida com metanol, será substituída por valor
determinado na etanólise. A formulação do Capítulo~\ref{cap:modelagem} permanece a
mesma, e os resultados do Capítulo~\ref{cap:resultados}, obtidos com metanol,
servem de verificação do método.
```

LOCALIZAR
```latex
A temperatura será varrida na faixa compatível com a operação em metanol à
pressão atmosférica.
```
SUBSTITUIR
```latex
A temperatura será varrida na faixa compatível com a operação em etanol à
pressão atmosférica.
```

## A4. Arranjo das peças no reator

Arquivo: `tex/cap4_cronograma.tex`
Motivo: o laboratório adotou o empacotamento aleatório.

LOCALIZAR
```latex
A verificação dessas estimativas por simulação da geometria real consta das
atividades previstas.
```
SUBSTITUIR
```latex
A verificação dessas estimativas por simulação da geometria real consta das
atividades previstas.

No reator contínuo do laboratório as peças serão dispostas ao acaso, o que desfaz
o alinhamento dos canais e favorece o reinício da camada-limite, porém permite que
parte do líquido escoe entre as peças, fora dos canais. A parcela da vazão que
atravessa os canais precisará ser medida ou estimada para que a velocidade do
modelo corresponda à do ensaio.
```

## A5. Cronograma

Arquivo: `tex/cap4_cronograma.tex`
Motivo: o exame será em 2027, as peças foram preparadas no fim de 2026, e os ensaios começam em janeiro.

LOCALIZAR
```latex
Exame de qualificação           &  & \cellcolor{gray!55} &  &  \\
\hline
Caracterização do catalisador   &  & \cellcolor{gray!55} & \cellcolor{gray!55} &  \\
\hline
Ensaios experimentais           &  & \cellcolor{gray!55} & \cellcolor{gray!55} &  \\
\hline
```
SUBSTITUIR
```latex
Preparo e impregnação das peças &  & \cellcolor{gray!55} &  &  \\
\hline
Exame de qualificação           &  &  & \cellcolor{gray!55} &  \\
\hline
Caracterização do catalisador   &  &  & \cellcolor{gray!55} &  \\
\hline
Ensaios em batelada             &  &  & \cellcolor{gray!55} &  \\
\hline
Ensaios em reator contínuo      &  &  & \cellcolor{gray!55} &  \\
\hline
```

## A6. Damköhler no início do canal

Arquivo: `tex/cap3_resultados.tex`
Motivo: pela própria Equação de Lévêque, o Damköhler local é menor que 0,3 nos primeiros 0,65 mm.

LOCALIZAR
```latex
Em nenhuma posição do canal o Damköhler local cai abaixo de \num{0.3} ou
ultrapassa \num{1.3}. Não há trecho sob controle cinético estrito, nem trecho
sob controle por transporte: a faixa inteira é de regime misto.
```
SUBSTITUIR
```latex
A partir de \SI{0.65}{\milli\meter} da entrada, o Damköhler local permanece entre
\num{0.3} e \num{1.3}, faixa de regime misto. Não há trecho sob controle por
transporte, e o controle cinético fica restrito ao início do canal, em pouco mais
de \SI{1}{\percent} do comprimento.
```

## A7. Português

Arquivo: `tex/cap3_resultados.tex`

LOCALIZAR
```latex
Seção~\ref{sec:refino}, é praticamente inalterável à esse teste.
```
SUBSTITUIR
```latex
Seção~\ref{sec:refino}, praticamente não altera o resultado desse teste.
```

LOCALIZAR
```latex
contorno sobre a qual a solução, por construção, deveria ser linear.
```
SUBSTITUIR
```latex
contorno em relação à qual a solução, por construção, deveria ser linear.
```

LOCALIZAR
```latex
espécies. Comparar o resultado obtido nela com o de uma malha adequada mede,
quando muito,
```
SUBSTITUIR
```latex
espécies. Comparar o resultado obtido nela com o de uma malha adequada mostra,
quando muito,
```

LOCALIZAR
```latex
\caption{Número de Damköhler local ao longo do canal, calculado da
```
SUBSTITUIR
```latex
\caption{Número de Damköhler local ao longo do canal, calculado a partir da
```

LOCALIZAR
```latex
exige atuar sobre $\Pec$ ou sobre $L$, seja por meio de canais mais longos, de
```
SUBSTITUIR
```latex
exige atuar sobre $\Pec$ ou sobre $L$, por meio de canais mais longos, de
```

Arquivo: `tex/cap2_modelagem.tex`
Motivo: a frase ficou truncada na revisão.

LOCALIZAR
```latex
Para a viscosidade a justificativa seria tentar argumentar em função da
conversão por passe de \SI{1.4}{\percent}, mas esse é um número integral, ao
passo que a viscosidade que importa é a local junto à parede, e ali a composição
não percorre faixa estreita: o Capítulo~\ref{cap:resultados} mostra
```
SUBSTITUIR
```latex
Para a viscosidade, a baixa conversão por passe, de \SI{1.4}{\percent}, não serve
de justificativa. Trata-se de um valor integral, e a viscosidade relevante é a
local, junto à parede, onde a composição varia em faixa ampla. O
Capítulo~\ref{cap:resultados} mostra
```

Conferir também a data na folha de rosto, hoje "Dezembro de 2026".

## A8. Versão do STAR-CCM+

Arquivo: `referencias.bib`
Motivo: a referência cita o manual da versão 2406, que é a 19.04. O manual instalado é o da 21.02.007-R8, que pela numeração da Siemens corresponde à 2602. Antes de trocar, confirmar com o botão `Query` qual versão gravou a simulação e se ela é de precisão dupla (Etapa 0A do roteiro da Fase 4).

LOCALIZAR
```latex
  title        = {Simcenter {STAR-CCM+} User Guide, vers\~{a}o 2406},
  organization = {Siemens},
  year         = {2024}
```
SUBSTITUIR
```latex
  title        = {Simcenter {STAR-CCM+} User Guide, vers\~{a}o 2602},
  organization = {Siemens},
  year         = {2026}
```

Arquivo: `tex/cap2_modelagem.tex`
Motivo: o texto não informa a versão nem a precisão numérica, e quem quiser repetir o cálculo precisa das duas. O sufixo R8 indica precisão dupla.

LOCALIZAR
```latex
simulações foram conduzidas no código comercial Simcenter STAR-CCM+
\parencite{StarCCMUserGuide}.
```
SUBSTITUIR
```latex
simulações foram conduzidas no código comercial Simcenter STAR-CCM+, versão 2602
(21.02.007), em precisão dupla \parencite{StarCCMUserGuide}.
```

# Parte B. Esperar a conferência no STAR-CCM+

Os dados indicam que o fluido volta pela saída do canal, por causa da gravidade. A análise está em `docs/recirculacao_na_saida.md` e a conferência, no roteiro da Fase 4. As explicações abaixo entraram no texto por sugestão minha e precisam ser refeitas com a corrida corrigida.

| Trecho | O que está no texto | O que os dados mostram |
|---|---|---|
| `cap3`, "Ponto a ponto, os valores junto às paredes" | dispersão de 20%, atribuída a um deslocamento de 9 µm da sonda | desvio real, de até 38%, restrito aos últimos 2 mm do canal |
| `cap3`, "A perda de carga foi a única grandeza" até "esse teste" | 4,9% de excesso atribuídos à leitura na fronteira | recirculação na saída e velocidade uniforme na entrada |
| `cap3`, Seção "Balanço global de massa" e sua tabela | resíduo de 17% | a conta usou a parábola analítica. Com a velocidade calculada, o resíduo é de 2,7%, e o último milímetro explica o restante |
| `cap3`, espessura da camada-limite | concordância de 0,1% com Lévêque | diferença de 10%, dentro da resolução da malha, em seção afetada pela saída |
| `cap3`, "A consistência desse valor foi confirmada por uma verificação independente" | fluxo e fração de parede tratados como medidas independentes | os dois saem da mesma face |
| `cap3`, Seção de relatórios, e `cap2`, "Uma observação de ordem prática" | média na saída tratada como relatório defeituoso | o relatório pondera pela vazão bruta, cerca de vinte vezes a líquida |
| `cap2`, "Fixar as propriedades desacopla o escoamento" | as propriedades constantes eliminariam o refluxo | o refluxo continuou |

## Se a conferência der negativa

Estes três blocos corrigem os erros sem depender da causa.

Arquivo: `tex/cap3_resultados.tex`

LOCALIZAR
```latex
O perfil apresentado foi extraído da corrida B a \SI{150}{\second} de marcha. A
camada empobrecida tem espessura de \SI{324}{\micro\meter}, medida sobre os
centroides de célula com limiar $Y_{\mathrm{ent}} - Y > \num{1e-4}$, ao passo que
a escala de similaridade de Lévêque, Equação~\eqref{eq:leveque}, vale
\SI{179}{\micro\meter} nessa seção.
```
SUBSTITUIR
```latex
O perfil apresentado foi extraído da corrida B a \SI{150}{\second} de marcha. A
espessura da camada empobrecida foi definida pela posição em que
$Y_{\mathrm{ent}} - Y$ cai a \num{1e-4}, limiar cruzado entre os centroides
situados a \SI{324}{\micro\meter} e a \SI{374}{\micro\meter} da parede. A
interpolação logarítmica entre eles fornece \SI{356}{\micro\meter}, ao passo que a
escala de similaridade de Lévêque, Equação~\eqref{eq:leveque}, vale
\SI{178}{\micro\meter} nessa seção.
```

LOCALIZAR
```latex
$1{,}81 \times \SI{179}{\micro\meter} = \SI{324}{\micro\meter}$, contra os
\SI{324}{\micro\meter} medidos. A concordância é de \SI{0.1}{\percent}.

Não há, portanto, excesso de espessura a explicar: a camada-limite calculada
reproduz a solução de Lévêque dentro do erro de leitura, e essa é a verificação
mais direta de que o transporte de espécies no modelo está correto.
```
SUBSTITUIR
```latex
$1{,}81 \times \SI{178.2}{\micro\meter} = \SI{323}{\micro\meter}$. A espessura
obtida na simulação é \SI{10}{\percent} maior, mas a diferença de
\SI{33}{\micro\meter} é inferior ao espaçamento da malha, de cerca de
\SI{50}{\micro\meter} nessa região. A posição do limiar concorda, portanto, com a
solução de Lévêque dentro da resolução disponível.
```

LOCALIZAR
```latex
\num{0.481093}. A consistência desse valor foi confirmada por uma verificação
independente: a integral do fluxo de parede vale
\SI{5.834040e-10}{\kilogram\per\second} sobre
$A_p = \SI{2.5e-6}{\meter\squared}$, e como o fluxo imposto é
$J = \eta\,k_{\mathrm{cat}}\,w\,\rho\,Y_{\mathrm{TG}}|_{\mathrm{parede}}$,
inverter a relação devolve
$Y_{\mathrm{TG}}|_{\mathrm{parede}} = \num{0.481093}$, coincidindo em seis
algarismos. Assim, a integral de fluxo, avaliada sobre as células, serve como
referência para validar o relatório de parede. Monitor e relatório podem,
portanto, divergir, e a verificação cruzada da Equação~\eqref{eq:cruzada} deve
ser aplicada a ambos.
```
SUBSTITUIR
```latex
\num{0.481093}. A integral do fluxo de parede, de
\SI{5.834040e-10}{\kilogram\per\second} sobre
$A_p = \SI{2.5e-6}{\meter\squared}$, conduz ao mesmo valor quando se inverte a
relação
$J = \eta\,k_{\mathrm{cat}}\,w\,\rho\,Y_{\mathrm{TG}}|_{\mathrm{parede}}$. Essa
coincidência confirma apenas a leitura do relatório, pois o fluxo é calculado com
a fração mássica da própria face. Monitor e relatório podem, portanto, divergir, e
a verificação cruzada da Equação~\eqref{eq:cruzada} deve ser aplicada a ambos.

Para verificar o valor em si, o problema foi resolvido por um método numérico
independente do STAR-CCM+. A equação de convecção e difusão em regime permanente
foi integrada ao longo do canal por volumes finitos, com o perfil de Poiseuille, a
mesma cinética de parede e difusão axial desprezada. A solução, que varia menos de
\num{1e-4} entre as duas malhas mais finas, fornece fração mássica média na parede
igual a \num{0.5458} da alimentação, contra \num{0.5518} na corrida C. A diferença
é de \SI{1.1}{\percent} e se repete na conversão, calculada a partir do mesmo
fluxo.
```
