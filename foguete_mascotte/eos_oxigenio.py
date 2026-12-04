"""
eos_oxigenio.py
===============
Densidade e cp do O2 a 60 bar (condição do Mascotte A-60/RCM-3): Peng–Robinson e SRK
(as equações de estado disponíveis no STAR-CCM+) contra a referência de alta precisão
(equação de Schmidt–Wagner via CoolProp, equivalente ao NIST).
"""
import numpy as np
import CoolProp.CoolProp as CP

R = 8.314462618
O2 = dict(Tc=154.581, Pc=5.043e6, w=0.0222, M=31.9988e-3)
P = 6.0e6


def cubica(T, P, Tc, Pc, w, M, eos):
    Tr = T / Tc
    if eos == "PR":
        kappa = 0.37464 + 1.54226 * w - 0.26992 * w**2
        a = 0.45724 * R**2 * Tc**2 / Pc * (1 + kappa * (1 - np.sqrt(Tr))) ** 2
        b = 0.07780 * R * Tc / Pc
        u, wq = 2, -1
    else:  # SRK
        m = 0.480 + 1.574 * w - 0.176 * w**2
        a = 0.42748 * R**2 * Tc**2 / Pc * (1 + m * (1 - np.sqrt(Tr))) ** 2
        b = 0.08664 * R * Tc / Pc
        u, wq = 1, 0
    A, B = a * P / (R * T) ** 2, b * P / (R * T)
    coef = [1, -(1 + B - u * B), A + wq * B**2 - u * B - u * B**2, -(A * B + wq * B**2 + wq * B**3)]
    Z = np.real([z for z in np.roots(coef) if abs(z.imag) < 1e-10 and z.real > B])
    Z = Z.min() if T < Tc else Z.max()       # raiz de líquido abaixo de Tc
    return P * M / (Z * R * T)


if __name__ == "__main__":
    print(f"O2 a {P/1e5:.0f} bar: densidade (kg/m³)")
    print(f"{'T (K)':>6} {'referência':>11} {'PR':>8} {'erro':>7} {'SRK':>8} {'erro':>7}")
    for T in [85, 100, 120, 140, 150, 160, 200, 300]:
        ref = CP.PropsSI("D", "T", T, "P", P, "Oxygen")
        pr = cubica(T, P, **O2, eos="PR")
        srk = cubica(T, P, **O2, eos="SRK")
        print(f"{T:6.0f} {ref:11.1f} {pr:8.1f} {100*(pr/ref-1):+6.1f}% {srk:8.1f} {100*(srk/ref-1):+6.1f}%")
    Tpc = max(np.linspace(140, 170, 601), key=lambda T: CP.PropsSI("C", "T", T, "P", P, "Oxygen"))
    print(f"\nTemperatura pseudocrítica do O2 a 60 bar (pico de cp): {Tpc:.1f} K")
    print(f"H2 a 287 K e 60 bar: {CP.PropsSI('D','T',287,'P',P,'Hydrogen'):.2f} kg/m³ (Z = "
          f"{CP.PropsSI('Z','T',287,'P',P,'Hydrogen'):.3f})")
