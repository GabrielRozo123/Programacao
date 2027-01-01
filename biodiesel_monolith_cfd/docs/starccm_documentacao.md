# Documentação do STAR-CCM+

O manual completo está instalado com o programa e abre no navegador, sem licença. A versão instalada é a 21.02.007-R8. O sufixo R8 indica precisão dupla.

Pasta das páginas:

```
C:\Program Files\Siemens\21.02.007-R8\STAR-CCM+21.02.007-R8\doc\en\online\STARCCMP
```

Cada página é um arquivo `GUID-....html` dessa pasta. Os PDFs são da Siemens e não entram neste repositório. Aqui ficam só as anotações.

## Páginas lidas

| Página | Arquivo | O que interessa ao modelo |
|---|---|---|
| Setting Reference Values | `GUID-513DCC21-0F1F-46E0-9F6D-ED06D98978DC` | Com gravidade, é preciso informar o vetor e a altitude de referência, que é o ponto em que a pressão estática e a piezométrica são iguais. A página não cita a densidade de referência. Com densidade constante, a pressão de referência não altera o cálculo. |
| Pressure Outlet | `GUID-7C0F3556-28E1-405B-A48F-1FA59B255CAF` | O programa não impede que o fluido entre por esse contorno. Não pode existir no mesmo contínuo que um `Outlet`. |
| Outlet | `GUID-C55C08A2-0FC1-4B31-A612-185B0EF8E319` | Supõe saída sem refluxo e extrapola os valores da célula vizinha. Pede escoamento desenvolvido. Com refluxo, o resultado pode perder exatidão. |
| Directed Meshing | `GUID-F690A30D-1F4A-4893-8CE2-AFA1F81A9C4D` | Exige três superfícies ou mais na peça e a peça atribuída a uma região antes de executar. Malha por `Patch` só com uma origem e um destino. A suavização da malha de destino vem ligada e é dispensável em cubos e cilindros. |
| Preparing CAD Parts for Directed Meshing | `GUID-87342EB3-96AD-4EA5-9938-B47A3D2B2947` | A seção precisa ser regular ao longo da peça. As faces podem ser separadas por `Split by Angle`. Mudar a geometria depois pode invalidar a operação. |
| Gravity Model Reference | `GUID-C080F5C5-E5F8-404F-A660-F0F91720BF24` | Ligar a gravidade cria três valores de referência: `Gravity`, `Reference Altitude` e `Reference Density`. A densidade de referência é exigida quando a densidade do fluido é variável. A pressão informada nos contornos precisa ser coerente com os três. A página não traz o valor padrão. |
| Pressure Outlet, teoria | `GUID-B52EEA73-AA46-4E60-9F85-4779E3C7397D` | Com gravidade, a pressão informada é a piezométrica. No refluxo, a direção pode ser `Extrapolated` ou `Boundary-Normal`, e na opção `Environmental` a pressão perde a parcela dinâmica, calculada com a velocidade normal à face (Equações 685 a 693). |
| Creating a Source Mesh Using Patches | `GUID-E128A751-D8F1-4132-A714-321B157D862D` | Passos do painel. As superfícies de origem e destino são definidas antes. As curvas do patch precisam ficar verdes. |
| Directed Meshing Reference | `GUID-25E4CBF8-DBC8-4D22-8045-663ED7E211E1` | Nomes dos campos usados na Etapa 3 do roteiro da Fase 4. |

## Páginas que faltam, sem pressa

1. `Gravity`, a página de teoria: equações 749 a 751, para citar no texto se a hipótese for confirmada.

   ```
   file:///C:/Program Files/Siemens/21.02.007-R8/STAR-CCM+21.02.007-R8/doc/en/online/STARCCMP/GUID-D55CCD77-E722-49FC-A7FD-0BE83B3239D2.html
   ```

2. `Defining the quadrilateral mesh`: onde se informam as divisões e o espaçamento dentro do patch. Só será usada no canal quadrado.

   ```
   file:///C:/Program Files/Siemens/21.02.007-R8/STAR-CCM+21.02.007-R8/doc/en/online/STARCCMP/GUID-685835FB-5F61-4012-90D4-62446AC21F5A.html
   ```

3. Em `Theory`, transporte de espécies e solver segregado: citar no texto as equações e o esquema de discretização. Podem esperar a revisão do Capítulo 2.

Os endereços 1 e 2 foram tirados dos links das páginas já lidas.

## Consultar uma simulação sem licença

Desde a versão 2021.1 há um modo somente leitura, que mostra toda a configuração sem consumir licença. O servidor de licença ainda precisa responder na abertura. Passos na Etapa 0A de `starccm_fase4_canal_quadrado_procedimento.md`.

Fontes: [Siemens, 3 things you can now do without a license](https://blogs.sw.siemens.com/simcenter/read-only-cfd/), [Siemens, artigo de suporte KB000048848](https://support.sw.siemens.com/zh-CN/okba/KB000048848_ZH_CN/) e [Siemens, artigo de suporte KB000033094](https://support.sw.siemens.com/en-US/okba/KB000033094_EN_US/Could-I-check-the-architecture-used-in-creating-a-STAR-CCM-file-without-opening-it/index.html).
