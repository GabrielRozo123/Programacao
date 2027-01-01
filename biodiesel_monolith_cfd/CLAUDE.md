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

- Decisão do Gabriel em 01/01/2027: esperar os dados experimentais e então fazer de uma vez o canal real, o etanol e a carga de CaO medida. A licença do STAR-CCM+ está em renovação.
- Qualificação prevista para março de 2027, segundo o orientador. Antes de o texto ir para a banca, conferir a gravidade (Etapas 0 e 1 do roteiro). Se a licença não voltar a tempo, reescrever os trechos da parte B das propostas com o cálculo de `scripts/recirculacao_saida.py`, declarado como hipótese.
- A qualificação revisada pelo Gabriel foi enviada ao orientador em 02/12/2026. Mudanças no texto entram na próxima versão e estão em `escrita/propostas/`.
- Último arquivo do STAR-CCM+: `Fase3_CaO_4a1.sim` (corrida C, 27/11/2026). Pela data, o `Fase3_escoamento_convergido.sim`, de 14/11, deve trazer a corrida B (confirmar ao abrir). Próximo roteiro: `docs/starccm_fase4_canal_quadrado_procedimento.md`.
- Quando o Gabriel mandar a planilha do laboratório: copiar para `experimental/dados/` com a data no nome, rodar `experimental/processar.py` e devolver o texto de `saida/recado.txt` pronto para ele encaminhar. O sistema foi montado para pedir o mínimo de tempo dele.
- Plano do ano em `docs/plano_2027.pdf`. Guia dos alunos em `experimental/guia/`. O Gabriel vai enviar guia e planilha ao orientador em 04/01/2027. Onde o laboratório faz diferente, vale o procedimento do laboratório: ajustar guia, planilha e processador.
- Com etanol, a literatura indica CaO de 15 a 45 vezes mais lento que a constante do Capítulo 3, o que levaria o canal real ao regime limitado pela reação. É estimativa, e a batelada do laboratório decide. Ver `literatura_sync/ETANOLISE_CaO.md`.
- Hipótese a conferir antes de qualquer corrida nova: gravidade ativa causando recirculação na saída (`docs/recirculacao_na_saida.md`). A verificação hidrodinâmica, o balanço global e a tabela de relatórios do Capítulo 3 dependem dela e não devem ser reescritos antes.
- A causa pode ser conferida sem licença, em modo somente leitura (Etapa 0A do roteiro da Fase 4). O mecanismo está de acordo com o manual, e falta ver o que está gravado no arquivo. O Gabriel ficou de abrir o arquivo e mandar três prints: modelos, valores de referência e contorno de saída.
- STAR-CCM+ instalado: 21.02.007-R8, precisão dupla. O manual abre no navegador sem licença. Páginas lidas e páginas a pedir em `docs/starccm_documentacao.md`. Os PDFs da Siemens não entram no repositório.
- Rota definida: etanol, 60 a 70 °C. Os resultados do Capítulo 3 são com metanol e servem de verificação do método.
- Peças reais: canal quadrado de 0,55 mm, 29,15 mm de comprimento, quatro paredes ativas, empacotamento aleatório.
- A carga de CaO ainda não está medida. Decisões pendentes com o orientador em `experimental/PERGUNTAS_LABORATORIO.md`.
- A difusividade no poro não será medida diretamente.
