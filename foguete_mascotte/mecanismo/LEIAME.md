# Mecanismo H2/O2 para o Mascotte RCM-3 (STAR-CCM+ 2612, FGM com gás real)

Base: Burke, Chaos, Ju, Dryer, Klippenstein (2012), *Comprehensive H2/O2 kinetic model for high-pressure
combustion*, Int. J. Chem. Kinet. 44, 444–474 (arquivo chem.inp, versão 6-10-2011, site do Burke Lab).

| Arquivo | Conteúdo | No STAR |
|---|---|---|
| `burke2012_H2O2_mech.inp` | 8 espécies (H, H2, O, OH, H2O, O2, HO2, H2O2), 23 reações | **Chemical Mechanism File** |
| `burke2012_H2O2_therm.dat` | polinômios NASA das 8 espécies; **O2 com faixa baixa reajustada para valer de 60 K** | **Thermodynamic Properties File** |
| `burke2012_H2O2_tran.dat` | parâmetros de Lennard-Jones das 8 espécies | *não importar na 1ª rodada* (como no tutorial do STAR) |
| `burke2012_original_chem.inp` | arquivo original completo (13 espécies, 27 reações) | referência |

Alterações em relação ao original:
1. Removidas as espécies inertes N2, Ar, He, CO e CO2 (ausentes no caso), as 4 reações com Ar e He como colisor
   explícito e as eficiências de terceiro corpo dessas espécies. Mantido o bloco H+O2(+M) com N2 como colisor de
   referência (padrão do arquivo); colisores presentes: H2 (2,0), H2O (14), O2 (0,78).
   `valida_mecanismo.py`: atrasos de ignição a 60 bar idênticos aos do original entre 900 e 1500 K.
2. O polinômio do O2 valia só de 300 a 1000 K; extrapolado a 85 K subestimava o cp de gás ideal em 5,6 %.
   `reajusta_O2_baixaT.py` ajusta a faixa baixa ao cp0 da equação de referência (CoolProp) entre 60 e 1000 K,
   com cp contínuo em 1000 K e h e s em 298,15 K preservados: erro < 1 % entre 60 e 1000 K.

Temperatura adiabática (equilíbrio, 60 bar, reagentes a 300 K): 3 655 K a O/F = 8 (estequiométrico);
1 647 K a O/F = 1,43 (vazões globais do RCM-3).

## Propriedades críticas para a equação de estado SRK (se o STAR pedir)

| Espécie | Tc (K) | Pc (MPa) | ω | Origem |
|---|---|---|---|---|
| H2 | 33,19 | 1,313 | −0,216 | Poling, Prausnitz e O'Connell |
| O2 | 154,58 | 5,043 | 0,022 | idem |
| H2O | 647,14 | 22,064 | 0,344 | idem |
| H2O2 | 728 | 22,0 | 0,358 | estimativa (confirmar) |
| H, O, OH, HO2 | as do H2, O2, H2O e H2O2, respectivamente | | | **hipótese**: radicais em fração mínima e a alta temperatura, onde a mistura é quase ideal |
