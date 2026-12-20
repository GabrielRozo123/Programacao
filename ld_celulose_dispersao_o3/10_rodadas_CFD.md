# 10 — Inventário das rodadas de CFD

> Lista única de tudo o que foi rodado, com a configuração, a situação e onde estão os dados. Os valores de concentração e
> as coordenadas ficam em `_privado/rodadas_resultados.md` e `_privado/notas_interior_O3.md` (fora do git).
> Setup comum: Standard k-ε (Cμ 0,09, σε 1,225), High y⁺, modelo ABL do STAR nas entradas e no Topo, solo com rugosidade em
> duas zonas (`r_solo`), rampa de 300 it. nas vazões, média nas iterações a partir da it. 1500 (`08` §V1).

## Calibração
| rodada | o que testou | situação |
|---|---|---|
| Domínio vazio 1–4 | homogeneidade do perfil de vento (Richards & Hoxey) | ✅ aprovado na rodada 4 (16/11); `resultados/dominio_vazio_r4/` |

## Casos com os prédios (malha de 7,06 M células, salvo indicação)
| caso | vento de | velocidade a 10 m | exaustão | iterações (média) | situação | arquivo STAR |
|---|---|---|---|---|---|---|
| V1a | NNE 22,5° | 1,9 m/s (típico) | emergência (910–940 + chaminé) | 2500 (1442–2500) | ✅ | `LD_V1_oficial` |
| V1b | NNE | 1,9 m/s | normal (930/940 + chaminé) | 2500 (1500–2500) | ✅ | `LD_V1b_normal` |
| ENE | ENE 67,5° | 2,9 m/s (média do setor) | normal | 2500 | ✅ | `LD_ENE_normal` |
| ENE emergência | ENE | 2,9 m/s | emergência | 2500 | ✅ | `LD_ENE_emergencia` |
| Leste | E 90° | 1,7 m/s (média do setor) | normal | 3500 (1500–3500) | ✅ | `LD_E_normal` |
| Leste emergência | E | 1,7 m/s | emergência | 3500 | ✅ (910/920/940 pelo campo instantâneo, validado) | `LD_E_emergencia` |
| NE | NE 45° | 3,2 m/s (média do setor) | normal | 2500 | ✅ | `LD_NE_normal` |
| V2 | NNE | 13,6 m/s (rajada máxima medida) | normal | 2500 | ✅ | `LD_V2_normal` |
| V3 (rodou em emergência) | NNE | 1,1 m/s (fraco; perfil neutro) | emergência | 3500 | ✅ | `LD_V3_emergencia` |
| **V3 normal** | NNE | 1,1 m/s | normal | 3500 | ✅ (recomeçado em 23/11 depois da queda da WS3) | `LD_V3_normal_v2` |
| **Leste fraco** | E | 1,1 m/s | normal | 2500 (1500–2500) | ✅ médias estáveis em ±1 % | `LD_E_fraco_normal` |
| Malha fina | ENE | 2,9 m/s | emergência | 2500 | ✅ 16,3 M células; independência de malha (`08`) | `LD_ENE_normal_malhafina` (é emergência) |
| **ENE fuga pequena na chaminé** | ENE | 2,9 m/s | normal; chaminé com **10 kg/h** de corrente (`mdot_ch = 0.002778*$rampa`, ~0,03 m/s na saída, sem jato) | 2500 | ❌ 15/12: rodou com **S14 e S15 como entrada** (erro herdado do arquivo salvo de 18/11), escoamento errado; **refazer a partir do `LD_ENE_emergencia`** (910/920 → parede); ppm para uma fuga L em kg/h = 78 430 · φ · L/10 | `LD_ENE_fuga_chamine` |
| **ENE normal, repetição** | ENE | 2,9 m/s | normal | 2500 | ✅ 16/12 (2606, 16 processos). Reproduziu a fuga, não o 19/11. **Causa (17/12): no `LD_ENE_normal` salvo em 18/11 17:57, S14 e S15 ficaram como Velocity Inlet (herança do NNE); para ENE são saída.** A fuga e a repetição herdaram o erro; **confirmado em 17/12: no `LD_ENE_emergencia` (sessão de 19/11) S14 e S15 estão como Pressure Outlet**, então o ENE de 19/11, o ENE emergência e a malha fina estão certos | `LD_ENE_normal_repeticao` |
| **ENE fuga pequena na chaminé, v2** | ENE | 2,9 m/s | normal; chaminé com 10 kg/h nominais; montada a partir do `LD_ENE_emergencia` (910/920 → parede), contornos conferidos | 2500 (1500–2500) | ✅ 16/12 23:36 → 1500 (WS3); retomada em 18/12 às 15h → 2500. Escoamento igual ao ENE de 19/11 (pluma dos exaustores 1,78 ha a 233,6°, contra 1,79 ha e 233,6°). **Fonte efetiva 121,5 kg/h** (12,2× a nominal; plano x = −150, exaustores fechando 99,5 %); resultados reescalados | `LD_ENE_fuga_chamine_v2` |
| **Leste fraco fuga pequena na chaminé** | E | 1,1 m/s | normal; chaminé com 10 kg/h; contornos (S01–S09 entrada), `Vel_ABL`, `ustar` e `mdot_ch` conferidos | 2500 | ✅ terminou em 17/12 à noite (solta às 10:09, máquina do Gabriel). Escoamento igual ao Leste fraco original (exaustores na SDCD idênticos), médias convergidas. O modelo soltou **55 kg/h efetivos** (5,5× os 10 nominais; saída quase parada, ~0,03 m/s, de frente para o vento: o contorno mantém concentração 1 na face e a difusão turbulenta puxa gás a mais). Medido em 17/12 por *Surface Integral* de `ρ·u·φ` no plano x = −150, validado com os exaustores (98,7 % dos 8,9 kg/s). **Resultados reescalados por 55 kg/h** | `LD_E_fraco_fuga_chamine` |
| **Leste fraco transiente de 30 min (alívio pleno)** | E | 1,1 m/s | normal; escoamento congelado do `LD_E_fraco_normal_1@02500` (Segregated Flow, k-ε e μt *Frozen*); Implicit Unsteady 2 s, 1ª ordem, 5 iterações internas; chaminé com `[1, 0, 0, 0, 1]` (O3_910 = alívio no tempo, O3_chamine = regime permanente de referência); monitores `t_` nas 8 sondas por passo de tempo | 1 800 s (900 passos) + lavagem até 2 700 s | ✅ 0 a 1 800 s: 18/12 19:45 → 19/12; patamar igual ao regime permanente em todos os receptores (4 a 12 min para chegar). ✅ Lavagem (chaminé `[0, 0, 0, 0, 1]`, 1 800 → 2 700 s): 19/12 9:16 → 13:16; receptores abaixo da NR-15 em até ~15 min, bolsão no chão ainda acima de 1 ppm aos 15 min | `LD_E_fraco_transiente_30min` (pasta `Rodadas de dezembro - Resultados`) |
| **ENE transiente de 30 min (alívio pleno)** | ENE | 2,9 m/s | normal; escoamento congelado do `LD_ENE_emergencia` (campo do ENE normal de 19/11) com 910/920 → parede; mesmo método do Leste fraco; monitores `t_` em E3, E4, E5, E6, prensas piso e nível 2, CCM | 1 800 s + lavagem até 2 700 s | ✅ 0 a 1 800 s: 19/12 14:18 → 20/12 (reiniciado do autosave da 450); receptores em patamar em 1,5 a 3 min, iguais ao regime; máximo no chão ainda subindo aos 30 min (80 % do regime). ✅ Lavagem 20/12 14:57 → 17:11: receptores limpos em 2 a 5 min; bolsão entre as torres junto à chaminé ainda acima de 1 ppm aos 15 min | `LD_ENE_transiente_30min` |

Para cada caso concluído existem em `_privado/`: CSV dos máximos médios no Plano_z1.5 (`<caso>_medias_…csv`), grade de 2 m
dos campos médios a 1,5 m (`<caso>_grade_2m.npz`), mapas (`<caso>_chamine_ppm_1.5m.png`, `<caso>_930_diluicao_1.5m.png`,
e `<caso>_910_…` nos casos de emergência) e, quando exportada, a tabela dos 10 receptores. As tabelas XYZ completas do
plano (25–55 MB cada) ficam com o Gabriel; os mapas e áreas se refazem a partir delas com
`_privado/inventarios/analise_plano.py <tabela> <pasta> <caso>` e `mapas_V1a.py <pasta> <caso>`.

## Vídeos
| vídeo | situação |
|---|---|
| V1a, linhas de corrente (exaustores e chaminé) | ✅ `_privado/V1a_linhas_de_corrente.mp4` |
| Leste em emergência, linhas de corrente (redemoinho a barlavento) | ✅ `_privado/Leste_emergencia.mp4` (23/11) |
| Leste fraco, linhas de corrente (operação normal) | ✅ `_privado/E_fraco_linhas_de_corrente.mp4` (23/11) |

## Cortes verticais (pedido do Marcus, 23/11)
Leste fraco, planos normais a y, mesma escala (0,2 a 10 ppm, log, corte abaixo do mínimo): pela chaminé (y = 5,5), pela SDCD
(y = 14,5), pelo CCM (y = −20), vista 3D dos três e corte de velocidade com LIC pela boca da 930 (y = 14,13, 0 a 3 m/s).
Prints e versões anotadas em `_privado/cortes_verticais/`; anotação com `_privado/inventarios/slides_FUP2/anota_planos*.py`.
O ENE fica para o relatório (normal [0.3827, −0.9239, 0]; origens na chaminé, em E5 e na SDCD).

## Apresentações
| reunião | arquivo | como refazer |
|---|---|---|
| Andamento nº 2, resultados parciais (23/11, 14h) | `_privado/LD_O3_FUP2_23-11.pptx` (23 slides, 3 vídeos, cortes verticais do Leste fraco) | `_privado/inventarios/slides_FUP2/`: `mapas_slides.py` (mapas de slide, exaustores 930+940 somados), `figs_extra.py`, `build_deck.py` (modelo CAEXPERTS) |
| Andamento nº 3, fuga pela chaminé e alívio de 30 min (montada em 20/12, data da reunião a definir) | `_privado/apresentacao_FUP3/LD_O3_FUP3.pptx` (18 slides, 2 vídeos anotados, foco em orientação: rosa, norte, nomes) | `_privado/inventarios/fup3_*.py`: `fup3_orientacao.py`, `fup3_mapa_fuga.py`, `fup3_curvas.py`, `fup3_corte_prensas.py`, `fup3_video.py` (quadros do STAR), `fup3_deck.py` (preenche a estrutura duplicada do andamento nº 2) |

## Arquivo de partida para os cenários novos (aguardando os dados da LD, 30/11)
| cenário pedido | precisa rodar? | partir de |
|---|---|---|
| Vazamentos menores no salão | não: concentração da sala × diluição dos casos já rodados | grades `_privado/<caso>_grade_2m.npz` |
| Fuga pequena pela chaminé (sem jato) | sim, uma rodada por direção | `LD_E_fraco_normal` (Leste) e `LD_ENE_normal` (ENE), só trocando a vazão da `Saida_chamine` |
| Gatilho de 1,2 com emergência ligada e alívio pleno | não, se for isso: já existe | `LD_E_emergencia`, `LD_ENE_emergencia` |
| Gatilho de 1,2 com outra vazão de alívio | escala linear se o jato for parecido; rodada nova se a velocidade de saída mudar muito | o caso da mesma direção |
| Transiente de 30 min do alívio pleno (pedido de 07/12) | sim, só o O₃ no tempo sobre o escoamento congelado (2 s por passo, 5 iterações internas, 1 800 s de alívio + 900 s depois de fechar, opcional) | Leste fraco: `LD_E_fraco_normal` (alívio pleno, it. 2500). ENE: `LD_ENE_emergencia` (campo do ENE normal de 19/11) com 910/920 → parede. *Save As* antes de mexer. O escalar `O3_910` (zero no caso normal) vira a chaminé no tempo; o `O3_chamine` fica como referência do regime permanente |
| Modelo interno do prédio | sim, modelo e malha novos | civil F-C-1219 e mecânico F-M-1219 já lidos; falta o documento de aberturas (L13) |
O `LD_V3_normal_v2` (NNE fraco) está concluído e salvo na it. 3500; não é base para nenhum dos cenários novos.

## Checklist até o relatório (atualizado em 17/12)
**Conferência de contornos** (depois do erro do arquivo salvo do ENE; entradas por direção em "Lições de operação")
- ✅ `LD_ENE_emergencia` (sessão do ENE de 19/11): S14/S15 como saída. Vale para o ENE normal, o ENE emergência e a malha fina.
- ✅ `LD_E_fraco_normal`: S01–S09 entrada, S10–S16 saída, `Vel_ABL` e `ustar` (1,1 m/s) certos.
- ⬜ `LD_E_normal` e `LD_E_emergencia`: S01–S09 entrada, S10–S16 saída.
- ⬜ `LD_NE_normal`: S15, S16, S01–S07 entrada, S08–S14 saída.
- NNE (V1a, V1b, V2, V3, V3 normal): orientação original do V1, risco baixo; conferir se der.

**Rodadas**
- ✅ ENE, fuga pequena na chaminé (v2): terminou em 18/12; fonte efetiva 121,5 kg/h; resultados reescalados.
- ✅ Leste fraco, fuga pequena na chaminé (17/12). Análise preliminar em `_privado/notas_interior_O3.md`.
- ✅ Fluxo real da fuga com Leste fraco: 55 kg/h efetivos (17/12); resultados reescalados.
- ✅ Conferência da fonte na fuga ENE v2 (18/12): 121,5 kg/h efetivos, exaustores 99,5 %.
- ✅ Fonte do alívio pleno conferida no `LD_E_fraco_normal` (18/12): 99,7 % dos 0,639 kg/s, exaustores 98,8 %. Os resultados do alívio valem sem correção.
- ✅ Transiente de 30 min do alívio pleno com lavagem: Leste fraco (18 → 19/12) e ENE (19 → 20/12), WS3.
- ⬜ Opcional: sensibilidade ao Sc_t.

**Pós-processamento sem rodada nova**
- ⬜ Intertravamento: emergência ligada + alívio pleno, com a sala limitada a ~1 ppm pelos alarmes.
- ⬜ Curva "ppm no piso das prensas por vazão vazada" no salão (normal e emergência) e pela chaminé (ENE e Leste fraco).
- ⬜ Cortes verticais do ENE (o `LD_ENE_emergencia` guarda o campo do ENE normal de 19/11; abrir na 2606 e não salvar por cima).
- ⬜ Proposta de posição dos sensores de O₃.
- ⬜ Relatório final.

**Com a LD** (não travam): norte da estação (L3), tomadas do ar-condicionado (L11), documento de aberturas (L13, só se
houver modelo interno), altura das descargas (L14).

**Migração WS3 → WS7 (pedido do Barros, 17/12):** levar da pasta `D:\Valgroup Gabriel\LD celulose` os arquivos que
guardam resultados ou montagens certas: `LD_ENE_emergencia` (sessão do ENE de 19/11, base do ENE), `LD_ENE_emergencia_1@02500`,
`LD_ENE_normal_malhafina_1@02500`, `LD_V1_oficial`, `LD_V1b_normal_1@02500`, `LD_V3_normal_1@03500` (V3 em emergência),
`LD_V3_normal_v2_1@03500`, a fuga v2 em andamento e a pasta `CAD Importante`. Não precisam ir: os `.sim~`, o
`LD_ENE_normal` (salvo com S14/S15 errados), a fuga e a repetição de 14 e 15/12 (erradas). Na WS7, instalar a **2606**
para terminar a LD na mesma versão.

**Administrativo:** registro de horas em `_privado/registro_atividades.md` (raiz do repositório); backup da pasta privada
enviado ao Gabriel em 17/12 à noite (`_privado_backup_LD_2026-12-18.zip`); outro em 18/12 com as duas fugas (`_privado_backup_LD_2026-12-19.zip`). Os nomes dos zips ficaram com a data do dia seguinte.

## Pendentes
- Sensibilidade ao Sc_t (0,5 / 0,9, escoamento congelado) — para o relatório final.
- Fuga pequena pela chaminé (confirmar a conta inversa dos eventos) — sugestão, sem aval (L9).
- V3 com atmosfera estável completa — decisão do Marcus.
- Sensibilidade ao gás mais denso (~15 % na saída da chaminé) no Leste fraco: energia + gravidade com a chaminé numa
  temperatura equivalente; hoje é limitação declarada do escalar passivo — decisão do Marcus.
- Modelo interno do prédio de O₃ — aguardando o documento da LD com aberturas e tomadas dos exaustores (L13).

## Lições de operação (para não repetir)
- **Conferir entradas e saídas em todo caso novo, pelos ícones da árvore** (entrada: chevron vermelho; saída: barras
  azuis). Entradas por direção: NNE S14–S16 e S01–S06; NE S15, S16, S01–S07; ENE S16, S01–S08; Leste S01–S09.
  As demais são saída. O `LD_ENE_normal` foi salvo antes de S14/S15 virarem saída, e a fuga e a repetição de dezembro
  saíram dele com o erro.
- Conferir o `Vel_ABL` e a `ustar` em todo *Save As* antes de inicializar (Leste fraco começou com vetor constante).
- Fonte com vazão muito pequena num contorno de entrada (velocidade de saída de cm/s): o escalar fixo em 1 na face soma
  um fluxo difusivo turbulento ao convectivo, e a fonte efetiva fica maior que a nominal. Medir o fluxo que sai num plano
  a jusante e reescalar, ou usar fonte volumétrica.
- Médias: criar cada *Field Mean Monitor* pelo menu, não por cópia (a cópia cria "Mean of O3_930 2" com nome errado).
- Os monitores que fazem a média (ícone fx) começam na 1500; os "… Monitor" de report começam em 0.
- Conferir no arquivo de partida se a 910/920 estão como parede (normal) ou entrada (emergência): a malha fina e o V3
  rodaram em emergência por causa disso.
- Rodar sempre na **2606 com 16 processos** e a máquina só para o caso. O ENE assentou em outro estado com 19 processos
  dividindo a WS3 com outra simulação. Abrir o arquivo pelo atalho da 2606 (dois cliques pode abrir na 2612, e um arquivo
  salvo na 2612 não volta para a 2606).
