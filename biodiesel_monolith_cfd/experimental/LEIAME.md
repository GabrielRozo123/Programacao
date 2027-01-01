# Dados experimentais

Do laboratório ao modelo em quatro passos.

1. Os alunos seguem `guia/guia_de_coleta.pdf` e preenchem `modelos/planilha_laboratorio.xlsx`.
2. A planilha preenchida vai para `dados/`.
3. `python3 processar.py` lê a planilha mais nova e grava três arquivos em `saida/`.
4. O recado volta para os alunos, e os valores do resumo vão para o STAR-CCM+.

| Arquivo em `saida/` | Para quem | O que traz |
|---|---|---|
| `recado.txt` | alunos | o que corrigir, o que falta e a próxima medida, com aba e linha |
| `resumo.md` | Gabriel | situação de cada entrada do modelo e os valores para digitar no STAR-CCM+ |
| `parametros.json` | scripts | todas as contas |

`dados/` e `saida/` não vão para o GitHub, porque o repositório é público.

## Como o sistema se protege de erro

- A planilha confere cada linha enquanto é preenchida, na coluna Situação.
- O processador ignora as colunas calculadas e refaz todas as contas.
- Dado ausente fica ausente. Nada é completado por estimativa sem aviso.
- As colunas têm definição única, em `esquema.py`. Para mudar uma coluna, edite esse arquivo e rode `montar_planilha.py`.
- `teste_processar.py` monta planilhas com resposta conhecida e confere se ela é recuperada. Testa também os erros comuns de preenchimento e compara as fórmulas da planilha com o processador.

## Outros arquivos

- `PERGUNTAS_LABORATORIO.md`: o que decidir com o Prof. Suppino.
- `ESQUELETO_RESULTADOS.md`: tabelas e figuras que os dados vão preencher.
