# Dissertação: reator monolítico para biodiesel

Mestrado de Gabriel Rozo, FEQ/UNICAMP. Simulação em STAR-CCM+ e, a partir de 2027, dados do laboratório.

## Regras que o Gabriel definiu

- Nenhum texto com cara de IA. Antes de redigir qualquer frase para o documento, leia `escrita/GUIA_DE_ESCRITA.md` e, depois de redigir, rode `escrita/medir_escrita.py`.
- A versão dele em `qualificacao/tex/` é a base. Não sobrescrever. Sugestões vão para `escrita/propostas/`.
- Mandar só os arquivos alterados, não o projeto inteiro.
- Economia de uso: um agente por vez, sobre trecho definido. Rodada em massa só se ele pedir.
- Sem travessão. Enumerações em lista, e não em negrito com ponto final. Títulos de figura sem ponto final.
- Resultado novo atualiza também `literatura_sync/`.

## Agentes, em `.claude/agents/`

`dissertacao-analista`, `dissertacao-redator`, `dissertacao-conferente`, `dissertacao-estilo`, `dissertacao-formato`, `dissertacao-banca`. A ordem de uso está na seção 8 do guia.

## Cuidado com dados

O repositório é público. Gravações, transcrições, medidas do laboratório e dados de terceiros não entram aqui. `experimental/dados/` já está fora do git.

## Estado em janeiro de 2027

- A qualificação revisada pelo Gabriel foi enviada ao orientador em 02/12/2026. Mudanças no texto entram na próxima versão e estão em `escrita/propostas/`.
- Último arquivo do STAR-CCM+: `Fase3_CaO_4a1.sim` (corrida C, 27/11/2026). Pela data, o `Fase3_escoamento_convergido.sim`, de 14/11, deve trazer a corrida B (confirmar ao abrir). Próximo roteiro: `docs/starccm_fase4_canal_quadrado_procedimento.md`.
- Hipótese a conferir antes de qualquer corrida nova: gravidade ativa causando recirculação na saída (`docs/recirculacao_na_saida.md`). A verificação hidrodinâmica, o balanço global e a tabela de relatórios do Capítulo 3 dependem dela e não devem ser reescritos antes.
- Rota definida: etanol, 60 a 70 °C. Os resultados do Capítulo 3 são com metanol e servem de verificação do método.
- Peças reais: canal quadrado de 0,55 mm, 29,15 mm de comprimento, quatro paredes ativas, empacotamento aleatório.
- A carga de CaO ainda não está medida. Ver `experimental/PERGUNTAS_LABORATORIO.md`.
- A difusividade no poro não será medida diretamente.
