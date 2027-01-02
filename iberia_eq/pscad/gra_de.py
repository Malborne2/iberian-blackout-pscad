"""Granada limits for backup chains D and E (paper 2027-01-02): Tt1 0.86 s, limit as far from 1.03141 as possible, at most 0.0001 pu,
offline trip within r 57.27 +-0.25, no operation before r 55. Same measured signal as gra_pick2.py. usage: python gra_de.py"""
exec(open(__file__.replace("gra_de", "gra_pick2"), encoding="utf-8").read().split("res = []")[0])
k = int(np.argmin(abs(TTs - 0.86)))
for d in range(-10, 11):
    i = int(np.argmin(abs(U - (1.03141 + d * 1e-5))))
    print(f"Vt1 {U[i]:.5f}: trip r {T[i, k]:.3f}" + ("   OK" if abs(T[i, k] - 57.27) <= 0.25 and T[i, k] > 55 else ""))
print(f"lagged maximum r 1-55: {early:.5f}")
