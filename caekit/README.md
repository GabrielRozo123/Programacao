# CAEKit: automação para Simcenter STAR-CCM+

Kit genérico para o fim de todo projeto de CFD: **extrair → checar convergência → montar o relatório**.
Funciona em qualquer `.sim`, sem configurar nada por projeto. Os critérios podem ser ajustados por cliente.

```
caso.sim ──(macro Java, batch)──► resumo.json + graficos/*.csv ──(Python)──► check-up + relatorio.pptx
```

## Instalação

```bash
cd caekit
pip install -e .            # ou: pip install -e .[teste]  para rodar os testes
```

Requisitos: Python 3.9+, `matplotlib`, `python-pptx`. O STAR-CCM+ só é necessário no passo de extração.

## Uso

### 0. Preparar o caso (padrão CAExperts de monitores)

`caekit/macros/PrepararCaso.java` aplica a **qualquer** `.sim` (inclusive os que chegam prontos do cliente)
os reports que o check-up e o relatório usam. Para cada contorno de entrada ou saída, identificado pelo tipo
(Velocity/Mass Flow/Stagnation Inlet, Pressure/Flow-Split Outlet), ele cria:

| Report | Tipo no STAR | Quando |
|---|---|---|
| `CAE Vazao <contorno>` | Mass Flow | sempre |
| `CAE Pressao <contorno>` | Surface Average de Pressure | sempre |
| `CAE Temperatura <contorno>` | Mass Flow Average de Temperature | se houver modelo de energia |

Cada report ganha monitor e gráfico. Rodar a macro de novo não duplica nada, e reports que já existem são
mantidos. Com dois ou mais `CAE Vazao *`, o check-up monta o **balanço de massa automaticamente**, sem
`criterios.json` (desligue com `"balanco_automatico": false`).

Fluxo: abra o caso → **Play Macro** `PrepararCaso.java` → rode as iterações → `ExtrairResumo.java`.
Os monitores só registram dali em diante; num caso já convergido, umas 100 iterações bastam.

### 1. Extrair (no STAR-CCM+)

Pela interface: **File > Macro > Play Macro...** e escolha `caekit/macros/ExtrairResumo.java`.
O resultado vai para `caekit_saida/`, ao lado da macro.

Em batch (o `caekit` monta o comando do manual *Running the Macro in Batch Mode*):

```bash
caekit rodar C:\projetos\tanque\tanque.sim --np 8 --relatorio tanque.pptx
caekit rodar tanque.sim --dry-run          # só mostra o comando, não executa
```

Equivale a `starccm+ -np 8 -batch <saida>\_macro\ExtrairResumo.java tanque.sim`. O `rodar` copia a macro
para `<saida>/_macro/` com um `caekit.properties` ao lado (pasta de saída, cenas, `-D` extras). Assim nenhum
parâmetro passa por `-jvmargs`, e caminhos com espaço ou acento (`Área de Trabalho`, OneDrive) não quebram
o comando no Windows. O log do STAR fica em `<saida>/starccm_batch.log`.

Pela interface não há `-jvmargs`. Nesse caso, as mesmas opções podem ir num arquivo `caekit.properties`
ao lado da macro (há um exemplo em `caekit/macros/caekit.properties`). O que vier por `-D` prevalece:

```properties
caekit.cenas=true
caekit.cena_largura=1600
caekit.cena_altura=900
```
Se o `starccm+` não estiver no PATH, defina `CAEKIT_STARCCM` com o caminho completo, ou use `--starccm`.

| Propriedade (`-D`) | Padrão | Efeito |
|---|---|---|
| `caekit.saida` | `caekit_saida` ao lado da macro | pasta de saída |
| `caekit.cenas` | `false` | grava PNG de todas as cenas (`--cenas` no `caekit rodar`) |
| `caekit.cena_largura` / `caekit.cena_altura` | 1600 / 900 | resolução dos PNG |

### 2. Check-up

```bash
caekit checkup tanque_caekit --criterios criterios.json --md checkup.md
```

O código de saída indica o veredito: `0` OK, `1` ATENÇÃO, `2` PROBLEMA, `3` falha ao rodar o STAR.
Isso permite encadear o check-up em scripts ou numa fila de jobs.

Regras atuais:

| Regra | O que avalia |
|---|---|
| `residuos` | queda em décadas; se não atingiu o critério, diz se está **estagnado**, **oscilando** ou **ainda caindo**. Em transiente, não cobra queda global. |
| `monitores` | variação (máx−mín)/média na janela final de cada monitor. É o critério principal. Também alerta quando não há monitores. |
| `balanco` | desbalanço entre reports (ex.: vazão de entrada × saída), configurado por projeto. |
| `contornos` | contorno `Default` esquecido numa região (superfícies que ficaram com a condição padrão). |
| (perfis) | XY plots não são avaliados: vão direto para os resultados. |
| `extracao` | o que a macro não conseguiu ler nesta versão do STAR. |

Critérios (todos opcionais; os padrões estão em `caekit/checkup.py`):

```json
{
  "queda_minima_ordens": 3.0,
  "variacao_monitor_max": 0.01,
  "regime": "auto",
  "balancos": [
    {"nome": "massa", "relatorios": ["Vazao Entrada", "Vazao Saida"], "tolerancia": 0.005}
  ]
}
```

### 3. Relatório

```bash
caekit relatorio tanque_caekit -o tanque.pptx --modelo PadraoCAExperts.pptx --titulo "Tanque - Estudo térmico"
```

O relatório contém: capa, regiões/contornos, física e malha, resíduos, um slide por monitor (com a janela de
avaliação destacada), tabela de resultados, um slide por XY plot (perfis ao longo de linhas/paredes), cenas
(se exportadas) e o check-up.

**O que entra é o que existe no `.sim`.** O kit não calcula grandezas: ele exporta os plots, reports e cenas
que o caso já tem. Cada gráfico é classificado pelo eixo x: iteração/tempo é histórico de convergência
(resíduos e monitores), e qualquer outro eixo (posição) é perfil, que vai para Resultados sem entrar no check-up.

Para deixar de fora o que o projeto não usa, sem mexer no `.sim`:

```bash
caekit relatorio saida -o rel.pptx --ignorar "Nusselt*" --ignorar "*Shear*"
```

ou, fixo para o projeto, no `criterios.json`: `{"ignorar": ["Nusselt*", "*Shear*"]}`. Os padrões aceitam `*`,
não diferenciam maiúsculas e valem para gráficos, curvas, reports e cenas.

Com `--modelo`, a identidade visual vem do `.pptx` da empresa:

- a **capa** usa o layout do 1º slide do modelo;
- o **conteúdo** usa o layout com título mais usado nos demais slides (contado pelo nome, porque o mesmo
  layout costuma existir em vários slide masters);
- uma faixa de texto logo abaixo do título, se o layout tiver, recebe o nome da seção (Setup, Convergência...);
- os slides do modelo são descartados, menos os de encerramento ("Obrigado!", "Dúvidas?"). Esses vão para o
  fim e ficam visíveis, mesmo que estejam ocultos no modelo.

Se a escolha automática não servir, indique os layouts pelo nome com `--layout-capa "1-CAPA"` e
`--layout-conteudo "1_Free Content"`. Um nome errado gera erro com a lista dos layouts disponíveis.
O modelo da empresa **não** fica no repositório: aponte para o arquivo na rede ou no SharePoint.

## Exemplos para demonstração

```bash
python exemplos/gerar_exemplos.py
caekit checkup exemplos/tanque_nao_convergido --criterios exemplos/tanque_nao_convergido/criterios.json
caekit relatorio exemplos/tanque_nao_convergido -o demo.pptx
```

São casos sintéticos, no mesmo formato que a macro gera: `tubo_convergido` (tudo OK) e `tanque_nao_convergido`
(resíduo estagnado, resíduo oscilando, monitor variando, `Default` esquecido e balanço de massa aberto).

## Como a macro foi feita (e o que falta validar)

A macro referencia diretamente só `StarMacro` e `Simulation`. Todo o resto da API é chamado **por reflexão**,
pelo nome do método. Consequências:

- **compila em qualquer versão** do STAR-CCM+, sem depender das mudanças de API de cada release
  (ex.: *Macro API Changes 2602*);
- o que não existir na versão instalada vira um item em `avisos_extracao` no JSON, e a extração continua;
- um report que falha, ou um plot que não exporta, também vira aviso.

`tests/test_macro_java.py` compila a macro com stubs e a roda contra uma simulação falsa. Isso valida a
lógica (reflexão, JSON, CSV), não os nomes da API. Os nomes foram validados no STAR-CCM+ 2602 com o tutorial
*Backward Facing Step* (0 avisos de extração); os formatos reais de CSV desse caso estão nos testes:

| Dado | Métodos tentados | Confiança |
|---|---|---|
| regiões, contornos, continuos, reports, plots | `getRegionManager/getRegions`, `getBoundaryManager/getBoundaries`, `getObjects`, `getPresentationName` | **validado na 2602** |
| valor e unidade de report | `getReportMonitorValue`, `getUnits` | **validado na 2602** (reports do PrepararCaso) |
| exportar plot | `export(String, String)` / `export(String)` | **validado na 2602** |
| iteração e tempo | `getSimulationIterator().getCurrentIteration()`, `getSolution().getPhysicalTime()` | **validado na 2602** |
| tipo de contorno | `getBoundaryType()` | **validado na 2602** |
| nº de células | `getRepresentationManager().getObject("Volume Mesh").getCellCount()` | **validado na 2602** |
| PNG de cena | `printAndWait(String, int, int, int, boolean, boolean)` / `(String, int, int, int)` | **validado na 2602** |
| reports do PrepararCaso | `MassFlowReport`, `AreaAverageReport`, `MassFlowAverageReport`, `setObjects`, `setFieldFunction` | **validado na 2602** |
| monitor + gráfico | `createMonitorAndPlot` (cria só o monitor) + `createMonitorPlot` | **validado na 2602** (gera *Legacy Monitor plot*: funciona e exporta CSV) |

### Primeira validação (roteiro)

1. Rode a macro num caso tutorial simples (sem dados de cliente) pela interface.
2. Veja `caekit_saida/resumo.json`: a lista `avisos_extracao` mostra exatamente o que não bateu.
3. Para cada aviso, consulte o nome certo em **Help > Java API** e ajuste a lista de métodos tentados
   (é só acrescentar um nome em `chamarPrimeiro(...)`).
4. Rode `caekit checkup` e `caekit relatorio` sobre a saída.
5. Abra um plot de resíduos e um monitor plot exportados (`graficos/*.csv`) e confira se o cabeçalho segue o
   formato esperado pelo leitor (`ler_csv_star` em `caekit/esquema.py`).

## Testes

```bash
pip install -e .[teste]
pytest
```

## Próximos passos (roadmap)

1. **Validar a macro numa instalação real**, seguindo o roteiro acima.
2. **Template `.sim` CAExperts**: monitores, reports e cenas padrão já configurados. Com isso, todo caso
   novo já sai com o que o check-up e o relatório precisam.
3. **Regras de malha e parede**: y+ e qualidade de células (exige exportar estatísticas de campo pela macro).
4. **Estudos paramétricos**: a mesma macro com `-D` para variar condições, e o Python orquestrando a matriz
   de casos e comparando os resultados.
5. **Simulation Assistant** (fluxo visual dentro do STAR, em Java/NetBeans) para casos recorrentes de
   cliente, usando este kit como motor.
