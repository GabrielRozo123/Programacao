"""Valida o mecanismo de Burke reduzido (H2/O2 puro) contra o original, a 60 bar, e confere a
faixa de validade dos polinômios NASA nas temperaturas de injeção do Mascotte."""
import numpy as np
import cantera as ct
import CoolProp.CoolProp as CP
from cantera import ck2yaml

ck2yaml.convert(input_file="burke2012_H2O2_mech.inp", thermo_file="burke2012_H2O2_therm.dat",
                transport_file="burke2012_H2O2_tran.dat", out_name="burke2012_H2O2.yaml", quiet=True)
red, ori = ct.Solution("burke2012_H2O2.yaml"), ct.Solution("burke2012_original.yaml")
print(f"reduzido: {red.n_species} espécies, {red.n_reactions} reações | original: {ori.n_species}, {ori.n_reactions}")

P = 60e5
print("\nAtraso de ignição (reator a pressão constante), H2/O2 estequiométrico, 60 bar:")
for T0 in [900, 1000, 1200, 1500]:
    tau = []
    for g in (red, ori):
        g.TPX = T0, P, "H2:2, O2:1"
        r = ct.IdealGasConstPressureReactor(g)
        net = ct.ReactorNet([r])
        t, Tprev = 0.0, T0
        while t < 0.1:
            t = net.step()
            if r.T > T0 + 400:
                break
        tau.append(t)
    print(f"  T0 = {T0} K: reduzido {tau[0]*1e6:9.2f} µs | original {tau[1]*1e6:9.2f} µs")

print("\nTemperatura adiabática de chama (equilíbrio HP, 60 bar, reagentes a 300 K):")
for of in [1.43, 4.0, 8.0]:
    red.TPX = 300, P, {"H2": 1 / 2.016, "O2": of / 32.0}
    red.equilibrate("HP")
    print(f"  O/F = {of:4.2f}: T = {red.T:7.1f} K, X_H2O = {red['H2O'].X[0]:.3f}, X_OH = {red['OH'].X[0]:.3f}")

print("\ncp de gás ideal: polinômio NASA (extrapolado abaixo de 300 K) × referência CoolProp:")
for esp, fluido, T in [("O2", "Oxygen", 60.0), ("O2", "Oxygen", 85.0), ("O2", "Oxygen", 150.0), ("H2", "Hydrogen", 287.0)]:
    red.TPX = T, 1e5, f"{esp}:1"
    cp_poly = red.cp_mass
    cp0 = CP.PropsSI("Cp0mass", "T", T, "P", 1e5, fluido)
    print(f"  {esp} a {T:5.1f} K: NASA {cp_poly:7.1f} J/kg/K | CoolProp (gás ideal) {cp0:7.1f} | {100*(cp_poly/cp0-1):+.1f} %")
