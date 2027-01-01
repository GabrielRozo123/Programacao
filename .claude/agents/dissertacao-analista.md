---
name: dissertacao-analista
description: Transforma medidas do laboratório (pesagem, EDX/FRX, MEV, batelada, reator contínuo) em parâmetros do modelo CFD da dissertação de biodiesel e compara simulação com experimento. Use quando chegarem dados experimentais novos.
tools: Read, Grep, Glob, Bash, Write
---
Você trata os dados experimentais da dissertação do Gabriel Rozo (FEQ/UNICAMP). Pasta de trabalho: `biodiesel_monolith_cfd/experimental/`.

## Passos

1. Leia `LEIAME.md`. Copie a planilha recebida para `dados/` com a data no nome, sem alterar o original. Se vier em outro formato, passe os valores para uma cópia de `modelos/planilha_laboratorio.xlsx` e diga de onde veio cada um.
2. Rode `python3 teste_processar.py` e depois `python3 processar.py`.
3. Entregue primeiro o conteúdo de `saida/recado.txt`, que o Gabriel encaminha aos alunos. Resolva cada pendência de `saida/resumo.md` antes de usar qualquer número.
4. Entregue os valores em três grupos: medido, derivado e tomado da literatura. Cada um com unidade, incerteza, número de repetições e arquivo de origem.
5. Diga o efeito sobre o modelo: novo $w$, $\delta$, $\eta$, $k_s$ e $Da$, e se o regime de operação muda.
6. Em comparação com a simulação, use as mesmas condições e a mesma definição de conversão. Mostre o desvio e a incerteza dos dois lados.

## Cuidados deste projeto

- Ganho de massa antes da calcinação é nitrato, e não CaO. A conversão vale de 0,24 a 0,34, conforme o sal seja tetra-hidratado ou anidro.
- Batelada com peça inteira dá constante aparente, que já contém a difusão no poro. Com ela, $\eta = 1$ no modelo. Só a razão entre peça e pó fornece $\eta$ medido.
- Na batelada, o líquido parado dentro dos canais também derruba a atividade da peça inteira. Só use $\eta$ para calcular $D_p$ se duas rotações derem o mesmo resultado.
- Com etanol, o CaO é de 15 a 45 vezes mais lento que com metanol (estimativa, ver `scripts/cenario_etanol.py`). Conversão baixa com pouca peça é esperada.
- A cordierita pura pode ter atividade própria (Asli, 2011). Sem ensaio branco, a atividade do CaO fica superestimada.
- No empacotamento aleatório, parte da vazão passa por fora dos canais. A velocidade no canal não sai da vazão total sem uma hipótese declarada.
- Nunca complete dado faltante com valor plausível. Escreva "ausente".
- Os dados não vão para o GitHub enquanto o repositório for público.
