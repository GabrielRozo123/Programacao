# Etapa 3: DEM com areia, teoria do STAR-CCM+ aplicada à bomba

Resumo dos PDFs de teoria do Simcenter STAR-CCM+ 21.02 (Contact Force, Erosion,
Solution Methodology, Linear Cohesion, Passive Scalar Interactions). Para cada um,
o que importa para o caso base da bomba: areia de quartzo, d = 1 mm, Cv 5%, 1450 rpm.

Os números abaixo usam ρ = 2650 kg/m³, ν = 0,25 e m = 1,39e-6 kg por partícula, com
velocidade periférica U2 = 13,7 m/s. Estão em `pos/estimativas_dem.py`.

## 1. Força de contato

O DEM trata cada contato como um par mola-amortecedor:
- direção normal: mola e amortecedor em paralelo;
- direção tangencial: mola e amortecedor em paralelo, em série com um deslizador
  (atrito de Coulomb).

A mola devolve a parte elástica do choque. O amortecedor dissipa energia conforme o
coeficiente de restituição.

| Modelo | O que é | Uso na bomba |
|---|---|---|
| **Hertz-Mindlin** | mola não linear: Kn = 4/3 E_eq √(dn R_eq), Kt = 8 G_eq √(dn R_eq) | **escolhido** |
| Linear Spring | Cundall-Strack, Kn e Kt constantes (ou Hertz linearizado em δmax) | não |
| Walton-Braun | histerese plástica (carrega com K1, descarrega com K2 = K1/Ef) | não: areia não deforma plasticamente |

### Parâmetros do Hertz-Mindlin
- **Restituição.** O amortecimento vem de Cn_rest e Ct_rest:
  `N_damp = −ln(C) / √(π² + ln²C)`. Com C = 0, N_damp = 1.
- **Atrito.** Tangencial com atrito estático Cfs: se |Kt dt| ≥ |Kn dn| Cfs, a partícula
  desliza com Ft = |Kn dn| Cfs.
- **Parede.** No choque com a parede o STAR usa R_wall = ∞ e M_wall = ∞, logo
  R_eq = R_partícula e M_eq = M_partícula.
- **Propriedades equivalentes.** E_eq e G_eq combinam as propriedades da partícula com
  as da parede (Eq. 3245 e 3246). Portanto o material da parede entra no contato:
  - parede de aço real (E = 2e11 Pa): E_eq ≈ E_partícula / (1 − ν²);
  - parede com o mesmo E reduzido da areia: E_eq cai pela metade e a sobreposição
    aumenta ~30%.

### Módulo de Young reduzido: quanto custa e quanto erra
O passo de tempo do DEM segue o tempo de Rayleigh, t_R ∝ R √(ρ/G). Reduzir E acelera
a simulação, mas aumenta a sobreposição (overlap) no choque. A tabela é para choque
contra parede rígida.

| E (Pa) | t_R (s) | Subpassos DEM por passo de fluido (dt = 0,2 t_R) | Overlap a 5 / 10 / 14 m/s (% de d) | v_crit (m/s) |
|---|---|---|---|---|
| 7e10 (quartzo real) | 5,3e-7 | ~1100 | 0,3 / 0,6 / 0,7 | 2680 |
| **1e9** | 4,4e-6 | ~130 | 1,8 / 3,1 / 4,1 | 320 |
| 1e8 | 1,4e-5 | ~40 | 4,5 / 7,8 / 10,3 | 101 |

Como ler a tabela:
- **Velocidade crítica** (Eq. 3247: v_crit = √(4E / (5πρ(1 − ν²)))). Acima dela, a
  partícula atravessa a parede. Mesmo com 1e8 Pa, v_crit = 101 m/s, muito acima dos
  ~14 m/s da bomba.
- **Overlap.** Com 1e8 Pa, um choque na ponta da pá chega a ~10% de d. É aceitável para
  o escoamento, mas alto. A partícula "afunda" na parede, e o contato dura ~3× mais
  que com 1e9.
- **Desgaste.**
  - Impacto (Oka, DNV etc.): depende só da velocidade e do ângulo de chegada, não de
    E. Não é afetado.
  - Abrasão (Archard, F × s): num contato prolongado, a força normal vem do equilíbrio
    (empuxo centrífugo, arrasto) e também não depende de E.
- **Decisão.**
  - Caso base com **E = 1e8 Pa**, como na proposta (~40 subpassos).
  - Teste de sensibilidade com 1e9 Pa num trecho curto (1 a 2 voltas), comparando
    torque das partículas e mapa de desgaste. Se mudarem menos de ~5%, fica 1e8.

### Restituição e atrito (de Tang et al. 2021)

| Par | C_rest | Atrito estático | Rolamento |
|---|---|---|---|
| partícula-partícula | 0,5 | 0,3 | 0,01 |
| partícula-parede | 0,7 | 0,15 | 0,01 |

### Resistência ao rolamento
Para partículas DEM, o STAR oferece três métodos:

| Método | Momento | Padrão |
|---|---|---|
| Force Proportional | M = −μr \|Fn\| \|rc\| ω_p/\|ω_p\|, contra a rotação da própria partícula | 0,001 |
| **Constant Torque** | M = −μr R_eq Fn ω_rel/\|ω_rel\|, contra a rotação relativa, com limitador de momento | 0,1 |
| Displacement Damping | mola de rotação até θr_max, mais amortecimento viscoso opcional | 0,1 |

- **Decisão:** usar Constant Torque com μr = 0,01 (Tang et al. 2021). É preciso trocar o
  valor, porque o padrão é 0,1, 10× maior.
- **Por que esse método:** o limitador de momento evita giros espúrios quando há muitos
  contatos, como num leito de areia parado na voluta, na partida.

## 1b. Forma das partículas (Clustering and Breakup)

| Modelo | O que é | Uso |
|---|---|---|
| **Composite particle** | várias esferas formando um corpo rígido, que não se separa | **caso de forma** (grão anguloso) |
| Particle clumps (bonded) | esferas ligadas por "vigas" elásticas que podem quebrar (Simple Failure, Impact Cutting, Constant Rate Damage) | não: o quartzo não fratura na bomba |
| Agglomeration | ligações que se formam durante a simulação (aglomeração, compactação) | não |

O composite é mais barato e representa um grão que não quebra. Ligações só fariam
sentido para estudar a quebra do grão, e isso não está no escopo.

## 2. Coesão linear (JKR / DMT)

A força é F = R_min W π F, com F = 3/2 (JKR) ou F = 2 (DMT). Serve para forças de van
der Waals em **pó seco**.

**Na bomba: desligado.** A areia está submersa em água, não há ponte capilar, e a
energia de superfície W cai muito na água. Como ordem de grandeza: com W = 0,05 J/m²
(valor de pó seco), a força seria 1,2e-4 N, ~14× o peso submerso da partícula
(8,5e-6 N). Esse valor seria fisicamente errado aqui.

## 3. Erosão

A taxa de erosão é a massa de parede removida por área e por tempo, em kg/(m² s).
Para partículas DEM, ela é a soma de duas parcelas.

- **Impacto** (Eq. 3292): E_f = (1/A_f) Σ ṁ_π e_r. A soma é sobre as parcelas que batem
  na face naquele passo.
- **Abrasão** (Eq. 3293, só DEM): E_f = (1/(A_f Δt)) Σ e_r, com Δt o passo do fluido e e_r
  dado pelo Archard.

| Correlação | Tipo | Padrão (default) do STAR | Comentário |
|---|---|---|---|
| Ahlert | impacto | areia semi-arredondada **em líquido** sobre **alumínio** | material errado |
| DNV | impacto | areia **no ar** sobre aço carbono; K = 2e-9, n = 2,6, d de referência 225 µm | sem efeito do diâmetro |
| Neilson-Gilchrist | impacto | areia **em líquido** sobre aço AISI 4130 | default mais próximo do nosso caso |
| **Oka** | impacto | areia no ar sobre aço 0,25% C; e90 calibrado pelo DNV | separa a dureza da parede (Hv em GPa) e o diâmetro (k3) |
| **Archard** | abrasão | a = 0,01 kg/J | **trocar o valor** |

**Impacto: Oka.** Ele leva em conta a dureza da parede: Hv ≈ 2 GPa para ferro fundido
ou aço carbono. Também leva em conta o diâmetro, (D_p / D_ref)^k3, o que importa para a
varredura de 0,5 / 1 / 2 mm. Neilson-Gilchrist fica como verificação, porque o default
dele já é "areia em líquido sobre aço".

### Archard: o padrão de 0,01 kg/J é ~10⁶ vezes alto demais para aço
Pela lei de Archard, V = k F s / H, então a massa removida é m = (k ρ_parede / H) F s.
Logo **a = k ρ_parede / H**.

| k (adimensional) | Regime | a (kg/J), ferro fundido ρ = 7200, H = 2 GPa |
|---|---|---|
| 1e-4 | abrasão de 3 corpos, branda | 3,6e-10 |
| 1e-3 | abrasão típica | **3,6e-9** |
| 1e-2 | 2 corpos, severa | 3,6e-8 |

- **Mapas:** o mapa relativo (onde desgasta mais) é linear em a, então não muda com o
  valor escolhido.
- **Vida em mm/ano:** depende diretamente de a. Usar **a = 3,6e-9 kg/J** no caso base.
- **Conversão:** mm/ano = E_f / ρ_parede × 1000 × 3,156e7.

## 4. Metodologia de solução (Lagrangiano / DEM)

**Transiente.** A cada iteração do solver transiente:
1. recupera o estado das partículas no instante t;
2. avança as partículas até t + Δt, cada uma com seu passo local;
3. só então roda o fluido.

Com acoplamento de duas vias, as fontes (momento e fração volumétrica) ficam guardadas
e entram nas equações do fluido. Num caso explícito, as partículas veem o fluido do
passo anterior.

**Passo local das partículas.** Ele é limitado por:
- δt_p ≤ Δt do fluido (1,15e-4 s);
- o Courant máximo: δt_p ≤ Co_max Δx / max(|v|, |v_p|);
- o Courant mínimo;
- as escalas dos modelos, como o tempo de relaxação do arrasto.

No DEM, quem manda é o contato (t_R, seção 1).

**Two-Grid Procedure: resolve uma pendência da proposta.**
- *Problema:* o CFD-DEM não resolvido supõe célula muito maior que a partícula. Nas
  camadas de prisma junto à parede, a célula é mais fina que 1 mm, e a fração de vazio
  e as fontes ficam ruins ali.
- *Solução:* o two-grid agrupa células contíguas numa malha virtual mais grossa. A
  interação partícula-fluido é calculada nela e depois distribuída por igual nas
  células originais.
- **Decisão:** ligar o two-grid no caso com areia.
  - A malha M1 fica como está; não é preciso remalhar para "célula > 3 d".
  - Escolher o tamanho da célula virtual em ~3 a 4 mm (3 a 4 d).
  - Os nomes exatos das propriedades dependem do PDF de setup, ainda a receber.

## 5. Escalar passivo entre partículas

Escalares passivos não alteram a física. São "corantes" carregados pelas partículas.
Para a bomba:

| Uso | Como |
|---|---|
| Contar choques partícula-partícula | Passive Scalar Transfer, método **Increment**: soma um valor fixo a cada contato |
| Tempo de exposição / residência | escalar na partícula com fonte constante (método **Source**: C(t+dt) = C(t) + k ρ_p dt) |

- Os dois são opcionais. O tempo de residência já existe como field function da
  partícula.
- Contar choques dá um número bom para o post ("cada grão bate N vezes antes de sair").

## 5b. PDFs lidos que não se aplicam

| PDF | Por quê |
|---|---|
| **Modeling Particulate Flows** | é o **Euleriano granular** (Euler-Euler com Granular Pressure), não o DEM. **Não seguir** para a areia de 1 mm. Fica para a extensão com lama fina (d < 0,1 mm), que não cabe em DEM. Nele a erosão só existe com Granular Pressure. |
| Heat Transfer | condução partícula-partícula e partícula-parede, mais calor de atrito no impacto. A bomba é isotérmica. |
| Liquid Component Transfer | troca de líquido entre partículas "molhadas" (mistura sólido-líquido-gás dentro da partícula). Não se aplica. |

## 6. O que ainda falta da documentação

Para montar o caso no STAR, faltam os PDFs de **setup** (não de teoria):
1. modelo DEM e Lagrangian Multiphase: seleção de modelos e o passo de tempo do DEM
   (fator do Rayleigh);
2. injetores: Part Injector / Random Injector com vazão mássica, para Cv 5% na entrada;
3. acoplamento CFD-DEM: arrasto (Schiller-Naumann, Di Felice ou Gidaspow), força de
   gradiente de pressão, dispersão turbulenta e as propriedades do two-grid;
4. interações partícula-parede (Phase Interaction): onde entram restituição, atrito e
   rolamento. A teoria do rolamento já foi lida;
5. erosão: onde ligar Oka e Archard, e os nomes das propriedades;
6. setup da partícula composite (a teoria já foi lida);
7. DEM com Rigid Body Motion: como as partículas veem a parede que gira.
