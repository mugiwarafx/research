"""Recheck worked cases of the symmetry check, with their edge cases, in exact arithmetic."""
from fractions import Fraction as F

from symexit import Trap, centroid_exact, shared_axis


def tri(a, b, c):
    return Trap(F(a), F(b), F(b), F(c))


def show(label, active, lo=-10, hi=200, impl="min", agg="max"):
    print(f"{label:58s} {centroid_exact(active, F(lo), F(hi), impl, agg)}")


print("The four cases of the v2 note")
show("T(25,50,75)", [(tri(25, 50, 75), F(1))])
show("T(25,50,75) clipped at 0.85", [(tri(25, 50, 75), F(85, 100))])
show("T(0,1,3)", [(tri(0, 1, 3), F(1))])
show("T(0,1,3) clipped at 0.5", [(tri(0, 1, 3), F(1, 2))])
show("T(0,1,3) scaled by 0.5", [(tri(0, 1, 3), F(1, 2))], impl="prod")
show("T(0,1,2) and T(3,4,5), max", [(tri(0, 1, 2), F(1)), (tri(3, 4, 5), F(1))])
show("T(0,1,2) and T(3,4,5) clipped at 0.5, max", [(tri(0, 1, 2), F(1)), (tri(3, 4, 5), F(1, 2))])

print("\nClaim M3: the universe [0, 100] cuts the term")
for term in (tri(80, 100, 120), tri(-20, 0, 20), tri(10, 30, 50)):
    active = [(term, F(1))]
    print(f"T({term.a},{term.b},{term.d}) on [0,100]: centroid {centroid_exact(active, F(0), F(100))}, "
          f"certified axis {shared_axis(active, F(0), F(100))}")

print("\nNot covered by the certificate: a mirrored pair with equal activation is symmetric about 50")
pair = [(tri(0, 20, 50), F(1, 3)), (tri(50, 80, 100), F(1, 3))]
print("centroid", centroid_exact(pair, F(0), F(100)), "certified axis", shared_axis(pair, F(0), F(100)))
