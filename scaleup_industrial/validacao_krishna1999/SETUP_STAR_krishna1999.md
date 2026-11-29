# Validação hidrodinâmica: Krishna et al. (1999), coluna ar–água de 0,38 m, no STAR-CCM+ 2602

Modelo de três fases (água, bolhas pequenas, bolhas grandes), Euler–Euler, regime heterogêneo.
Parâmetros por U em `parametros_krishna1999.json`; geometria em `coluna_krishna_D380_H2400.step`.

## Configuração que funcionou (U = 0,23 m/s, U_trans = 0,034 m/s)

| Item | Valor |
|---|---|
| Malha | **Poliédrica** 10 mm + 2 prismas (6 mm). A trimmed numa parede curva gerou células cortadas minúsculas que viraram fontes/sumidouros espúrios |
| Fases | Agua (998; 1e-3), Gas_P e Gas_G (ar, 1,2; 1,8e-5), densidade constante |
| Turbulência | Mixture, Realizable k-ε Two-Layer All y+ |
| Arrasto | C_D = max(Schiller–Naumann, C_D do artigo) por field function: 0,839 (pequenas, d = 4 mm) e 0,202 (grandes, d = 37,4 mm). **C_D constante puro diverge**: o arrasto ∝ \|u_r\| u_r perde o acoplamento quando u_r → 0 (fase ausente) |
| Outras forças | Massa virtual 0,5 e dispersão turbulenta (padrão) nas duas interações, por estabilidade do solver segregado |
| Entradas | Centro (r ≤ 95 mm): Agua 0,55/0; Gas_P 0,10 a 0,34 m/s; Gas_G 0,35 a 2,24 m/s. Anel: Agua 0,6499/0; Gas_P 0,35 a 0,097 m/s; Gas_G 1e-4 a 0,1 m/s |
| Topo | **Pressure Outlet** (p = 0), backflow Agua = 1. **Parede (degassing) diverge**: com 0,026 m³/s de gás entrando numa caixa fechada para a água, a equação de pressão não tem solução |
| Turbulência nas boundaries | **K + Epsilon explícitos** (k = ε = 1e-4) nas entradas e no backflow do topo; com intensidade × velocidade local (zero para a água) o k-ε divide por zero |
| Condição inicial | Água 0,9998; Gas_P e Gas_G 1e-4 (semeio, evita fase ausente); pressão hidrostática `998*9.81*(2.4 - $$Centroid[1])`; **Turbulent Velocity Scale = Specified 0,1 m/s** (Use Initial Velocity dá k = 0 com a água parada) |
| Referências | Gravidade [0, −9,81, 0]; Reference Density 1,2; Reference Altitude [0, 2,4, 0]; Reference Pressure 101325 |
| Tempo | Δt = `($Time < 0.05) ? 5e-4 : (($Time < 0.5) ? 1e-3 : (($Time < 2) ? 2e-3 : 5e-3))`; 1ª ordem e convecção de 1ª ordem até 2 s, depois 2ª ordem |
| Médias | Field Mean a partir do passo 8900 (t = 40 s); fim em 100 s |

Verificação da partida: a vazão de água no topo começa em ≈ ρ_L·Q_G ≈ 26 kg/s (água deslocada pelo gás) e cai a zero quando o holdup se estabelece.

## Comparações previstas
Holdup total, das grandes e das pequenas a 1,6 m (Fig. 5); perfil radial V_L(r) a 1,6 m (Fig. 6); V_L(0) × Riquarts ≈ 0,99 m/s.
