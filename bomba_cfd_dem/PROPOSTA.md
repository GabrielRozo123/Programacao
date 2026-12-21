# Bomba centrífuga com sólidos (CFD-DEM) — proposta

Objetivo: simular uma bomba centrífuga industrial típica bombeando **água com areia**,
com as partículas resolvidas por DEM no Simcenter STAR-CCM+ 2612, e medir o que um
escoamento idealizado (só água) não mostra: perda de altura e eficiência, torque com
a parcela das partículas, flutuação de carga no eixo e mapas de desgaste.

## 1. Bomba

**Tipo:** centrífuga de sucção axial (end-suction), monoestágio, rotor fechado,
carcaça em voluta. É a classe de bomba de processo mais comum na indústria
(normas ISO 2858 / ISO 5199 / ASME B73.1).

**Geometria própria, gerada em Python** (mesmo fluxo do biorreator: STEP com faces
nomeadas). Motivo: não existe bomba com voluta aberta que tenha CAD e ensaio públicos
ao mesmo tempo; os artigos de CFD-DEM usam bombas de fabricantes sem tabela de
dimensões.

**Ponto de projeto proposto** (igual ao de Tang et al. 2021, que usaram STAR-CCM+
CFD-DEM, para permitir comparação qualitativa):

| Q | H | n | D2 | nq |
|---|---|---|---|---|
| 68,4 m³/h | 8,3 m | 1450 rpm | 180 mm (Tang: 190 mm) | 40,9 |

Dimensionamento do rotor por Gülich (*Centrifugal Pumps*) e da voluta por Stepanoff.
**Etapa 1 concluída:** ver `cad/README.md`. Rotor fechado com D2 = 180 mm, b2 = 21 mm e
6 pás 3D; voluta espiral com lingueta, bocal difusor e câmaras laterais.

## 2. Sólidos

**Areia de quartzo** (ρ = 2650 kg/m³): o sólido abrasivo mais comum em bombas
(mineração, dragagem, água produzida de petróleo, saneamento).

| Caso | d (mm) | Cv | Forma |
|---|---|---|---|
| Base | 1,0 | 0 (água) e 5% | esfera |
| Concentração | 1,0 | 2, 5, 10% | esfera |
| Tamanho | 0,5 / 1 / 2 | 5% | esfera |
| Forma | 1,0 (equivalente) | 5% | clump não esférico |

**Limite do DEM:** partículas finas não cabem em DEM. Número de partículas no
domínio (estimativa com ~6 L; o CAD final tem 7,94 L, ou seja, ~32% a mais):

| d | Cv 2% | Cv 5% | Cv 10% |
|---|---|---|---|
| 0,1 mm | 2,3e8 | 5,7e8 | 1,1e9 |
| 0,5 mm | 1,8e6 | 4,6e6 | 9,2e6 |
| **1 mm** | 2,3e5 | **5,7e5** | 1,1e6 |
| 2 mm | 2,9e4 | 7,2e4 | 1,4e5 |

Lama fina e densa (rejeito de mineração, d50 < 0,1 mm) fica para uma extensão com
modelo Euleriano granular, não DEM.

## 3. Modelagem

- **Acoplamento:** CFD-DEM não resolvido, duas vias (partícula ↔ fluido) e quatro vias
  (colisões partícula-partícula pelo próprio DEM).
- **Rotor:** malha deslizante (Rigid Body Motion), ~1° por passo (1,15e-4 s a 1450 rpm),
  10–15 rotações até o regime periódico (~5000 passos). Nada de MRF: o biorreator
  mostrou o viés de rotor congelado.
- **Turbulência:** k-ε Realizable two-layer, all y+ (alternativa: SST k-ω).
- **Contato:** Hertz-Mindlin. Módulo de Young reduzido para 1e8 Pa (prática comum):
  com o valor real do quartzo seriam ~1000 subpassos DEM por passo de fluido; com
  1e8 Pa, ~40.
- **Restituição/atrito** (Tang et al. 2021): e = 0,5 (p-p), 0,7 (p-parede);
  atrito estático 0,3 / 0,15; rolamento 0,01.
- **Desgaste:** Archard (abrasão por deslizamento) + Oka (impacto), ambos
  disponíveis para partículas DEM no STAR-CCM+.
- **Restrição de malha:** no CFD-DEM não resolvido a célula precisa ser maior que a
  partícula (~3 d). Com d = 1 mm, células ≥ 3 mm no miolo dos canais
  (b2 da ordem de 20–30 mm, então cabe). Verificar no 2612 o tratamento da fração
  de vazio nas células de prisma junto às paredes.

## 4. O que medir

1. Altura e eficiência: água × sólidos, em função de Cv, d e forma.
2. Torque no eixo: média, flutuação e espectro (frequência de passagem de pá), com
   a parcela devida ao contato das partículas separada da parcela do fluido.
3. Força radial no rotor (carga nos mancais).
4. Mapas de desgaste (voluta, lingueta, bordo de ataque, cubo, disco) e estimativa
   de vida em mm/ano.
5. Velocidade e ângulo de impacto, tempo de residência das partículas.

## 5. Validação

1. **Água:** curva H-Q em 5 vazões contra o projeto (Gülich).
2. **Efeito dos sólidos:** redução de H e η contra as correlações de derating
   (ANSI/HI 12.1–12.6; Engin & Gür, 2003).
3. **Desgaste:** padrão qualitativo contra Tang et al. 2021 (voluta concentra mais
   de 65% do desgaste por impacto; no rotor, bordo de ataque e cubo).

## 6. Etapas

| Etapa | Conteúdo |
|---|---|
| 1 | CAD em Python (rotor, voluta, tubos), STEP com faces nomeadas |
| 2 | Água: malha, RBM, curva H-Q |
| 3 | Caso base com areia (d = 1 mm, Cv 5%) |
| 4 | Varreduras de Cv, d e forma |
| 5 | Desgaste, vida estimada, material para o post |

## Referências

- Tang, Yang, Liu, Kim (2021). Prediction of abrasive and impact wear due to
  multi-shaped particles in a centrifugal pump via CFD-DEM coupling method.
  *Energies* 14(9), 2391. https://www.mdpi.com/1996-1073/14/9/2391
- Kang et al. (2024). Wear characteristics of a centrifugal pump transporting
  solid–liquid mixture: an experimental and numerical study. *Ain Shams Engineering
  Journal*. https://doaj.org/article/ef3bc213fe194c07884c68a27ed762cf
- Computational methods of erosion wear in centrifugal pump: a state-of-the-art
  review (2022). *Arch. Comput. Methods Eng.*
  https://link.springer.com/10.1007/s11831-022-09714-x
- Gülich, J. F. *Centrifugal Pumps*. Springer.
- ANSI/HI 12.1–12.6, *Rotodynamic Centrifugal Slurry Pumps*.
