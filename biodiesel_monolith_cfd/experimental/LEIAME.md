# Dados experimentais

Área de entrada das medidas do laboratório. Cada arquivo de `modelos/` traz as colunas esperadas e uma explicação no alto.

1. Copie os arquivos de `modelos/` para `dados/` e preencha. Separador: ponto e vírgula. Vírgula decimal é aceita.
2. Rode `python3 processar.py`. O resultado sai em `saida/parametros.md`.
3. Resolva os avisos antes de levar qualquer número ao STAR-CCM+.

`dados/` e `saida/` não vão para o GitHub, porque o repositório é público.

| Arquivo | Ensaio | O que fornece ao modelo |
|---|---|---|
| `pesagem.csv` | massa crua, seca e calcinada | carga de CaO por área de parede, $w$ |
| `composicao.csv` | EDX ou FRX | teor real de CaO, para conferir a pesagem |
| `microscopia.csv` | MEV da seção do canal | espessura e local do óxido, $\delta$ |
| `batelada.csv` | conversão no tempo | constante cinética, $\eta$ medido e $D_p$ |
| `reator_continuo.csv` | conversão por vazão | curva de validação do modelo |

O que o laboratório precisa saber antes de medir está em `PERGUNTAS_LABORATORIO.md`. As tabelas e figuras que os dados vão preencher estão em `ESQUELETO_RESULTADOS.md`.
