# Propostas de 1º de janeiro de 2027

Cada item traz o arquivo, o trecho a localizar e o texto para colocar no lugar. As propostas 1 a 4 corrigem erros que entraram no texto por sugestão minha. As 5 a 7 registram o que foi decidido na reunião de dezembro. A 8 corrige português.

## 1. Espessura da camada-limite

Arquivo: `tex/cap3_resultados.tex`
Motivo: a concordância de 0,1% não existe. Nessa região as células têm cerca de 50 µm, e o limiar é cruzado entre dois centroides.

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
$Y_{\mathrm{ent}} - Y$ cai a \num{1e-4}. Esse limiar é cruzado entre os
centroides situados a \SI{324}{\micro\meter} e a \SI{374}{\micro\meter} da
parede, e a interpolação logarítmica entre eles fornece
\SI{356}{\micro\meter}. A escala de similaridade de Lévêque,
Equação~\eqref{eq:leveque}, vale \SI{179}{\micro\meter} nessa seção.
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
$1{,}81 \times \SI{179}{\micro\meter} = \SI{324}{\micro\meter}$. A espessura
obtida na simulação é \SI{10}{\percent} maior. Nessa região as células têm cerca
de \SI{50}{\micro\meter}, e a diferença de \SI{32}{\micro\meter} é inferior ao
espaçamento da malha. A camada-limite calculada concorda, portanto, com a
solução de Lévêque dentro da resolução disponível.
```

## 2. Verificação do valor de parede

Arquivo: `tex/cap3_resultados.tex`
Motivo: o fluxo é calculado com a fração mássica da mesma face, então os dois números coincidem por construção. No lugar entra uma verificação independente de fato, calculada em `scripts/verificacao_independente_canal.py`.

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
```
SUBSTITUIR
```latex
\num{0.481093}. A integral do fluxo de parede, de
\SI{5.834040e-10}{\kilogram\per\second} sobre
$A_p = \SI{2.5e-6}{\meter\squared}$, conduz ao mesmo valor quando se inverte a
relação
$J = \eta\,k_{\mathrm{cat}}\,w\,\rho\,Y_{\mathrm{TG}}|_{\mathrm{parede}}$. Essa
coincidência confirma apenas a leitura do relatório, pois o fluxo é calculado
com a fração mássica da própria face.

Para verificar o valor em si, o problema foi resolvido por um método
independente do STAR-CCM+. A equação de convecção e difusão em regime permanente
foi integrada ao longo do canal por volumes finitos, com o perfil de Poiseuille,
a mesma cinética de parede e difusão axial desprezada. A solução, independente
da malha até a quarta casa decimal, fornece fração mássica média na parede igual
a \num{0.5458} da alimentação e conversão de \SI{1.386}{\percent}. Os valores da
corrida C são \num{0.5518} e \SI{1.402}{\percent}, ambos \SI{1.1}{\percent}
maiores. Monitor e relatório podem,
```

## 3. Faixa de espessura recomendada

Arquivo: `tex/cap2_modelagem.tex`
Motivo: a faixa de 10 a 15 µm só vale para o maior valor de $D_p$ da literatura. A própria Seção 2.4.1 trata esse valor como incerto.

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
dada fração da taxa máxima é proporcional a $\sqrt{D_p}$. Com o extremo inferior
dos valores de \textcite{Fonseca2026}, as mesmas frações são atingidas entre
\SI{2.6}{\micro\meter} e \SI{3.9}{\micro\meter}, de modo que o intervalo de
\SIrange{10}{15}{\micro\meter} representa um limite superior da espessura útil. A
microscopia eletrônica das peças impregnadas indicará ainda se o óxido forma uma
camada sobre a parede ou se penetra na cerâmica. No segundo caso, a espessura
relevante para a difusão é metade da parede do canal, \SI{50}{\micro\meter}.
```

## 4. Hipótese da solução de Lévêque

Arquivo: `tex/cap1_revisao.tex`
Motivo: a dedução exige concentração de parede uniforme, e o texto dizia não haver hipótese adicional. O desvio foi calculado para a cinética do trabalho.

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

No canal catalítico a concentração de parede diminui ao longo de $x$, situação
intermediária entre a de parede com concentração uniforme e a de parede com fluxo
uniforme. Nesse segundo caso o expoente é o mesmo, e o coeficiente é maior pelo
fator $\Gamma(2/3)\,\Gamma(4/3) \approx \num{1.21}$. Com a cinética adotada neste
trabalho, a solução numérica do problema indica coeficiente local entre
\SI{12}{\percent} e \SI{18}{\percent} superior ao da
Equação~\eqref{eq:kmleveque}.
```

## 5. Rota alcoólica

Arquivo: `tex/cap4_cronograma.tex`
Motivo: a rota foi definida. Falta uma referência para a saponificação, marcada no texto.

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
\SI{60}{\celsius} e \SI{70}{\celsius}, faixa limitada pela evaporação do álcool.
Na etanólise, os catalisadores homogêneos alcalinos favorecem a saponificação
\pendente{incluir referência}, o que reforça o interesse pelo catalisador sólido.

A mudança de álcool altera três entradas do modelo. A estequiometria passa a
envolver etanol e ésteres etílicos, a composição de entrada acompanha a nova razão
molar, e a constante cinética de \textcite{Melo2023}, obtida com metanol, será
substituída por valor determinado na etanólise. \textcite{Fonseca2026} estudou
essa rota a \SI{70}{\celsius} com razão molar óleo:etanol de \num{1}:\num{9}. A
formulação do Capítulo~\ref{cap:modelagem} permanece a mesma, e os resultados do
Capítulo~\ref{cap:resultados}, obtidos com metanol, servem de verificação do
método.
```

## 6. Arranjo das peças no reator

Arquivo: `tex/cap4_cronograma.tex`
Motivo: o laboratório adotou o empacotamento aleatório.

LOCALIZAR
```latex
peças é o empilhamento ordenado na seção com rotação entre camadas sucessivas.
```
SUBSTITUIR
```latex
peças é o empilhamento ordenado na seção com rotação entre camadas sucessivas.

No reator contínuo do laboratório as peças serão dispostas ao acaso. Essa
disposição desfaz o alinhamento dos canais e favorece o reinício da
camada-limite, porém permite que parte do líquido escoe entre as peças, fora dos
canais. A parcela da vazão que atravessa os canais precisará ser medida ou
estimada para que a velocidade do modelo corresponda à do ensaio.
```

## 7. Cronograma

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

## 8. Português

Arquivo: `tex/cap3_resultados.tex`
Motivo: não há crase antes de *esse*, e *inalterável* não é o sentido pretendido.

LOCALIZAR
```latex
Seção~\ref{sec:refino}, é praticamente inalterável à esse teste.
```
SUBSTITUIR
```latex
Seção~\ref{sec:refino}, praticamente não altera o resultado desse teste.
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
