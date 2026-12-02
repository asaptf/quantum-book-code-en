"""Chapter 11. Shor's algorithm.

1. The classical skeleton: factoring reduces to period finding.
2. The quantum part for N = 15, a = 7: phase estimation finds the period.
   The multiply-by-7-mod-15 circuit is hand-built for this one case — this is
   the very "cheating" of small demos that the text talks about.
3. The classical finish: continued fractions and GCD.
"""
from fractions import Fraction
from math import gcd

from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFTGate
from qiskit_aer import AerSimulator


# --- 1. The classical skeleton -------------------------------------------
def order_classically(a: int, n: int) -> int:
    """The smallest r > 0 such that a^r ≡ 1 (mod n). Brute force: exponentially slow."""
    assert gcd(a, n) == 1, "a and n already share a divisor, no period needed"
    r, x = 1, a % n
    while x != 1:
        x = x * a % n
        r += 1
    return r


def factor_from_order(a: int, r: int, n: int):
    if r % 2:
        return None                     # odd period: pick another a
    y = pow(a, r // 2, n)
    if y in (1, n - 1):
        return None                     # a^(r/2) ≡ ±1: also a miss
    p = gcd(y - 1, n)                   # now the divisor is guaranteed to be nontrivial
    return p, n // p


for n, a in [(15, 7), (21, 2), (1007, 3)]:
    r = order_classically(a, n)
    print(f"N = {n:<5} a = {a}: period {r:<3} → factors {factor_from_order(a, r, n)}")


# --- 2. The quantum part: N = 15, a = 7 ----------------------------------
N, A = 15, 7
T = 8                                   # counting qubits


def mult_7_mod_15() -> QuantumCircuit:
    """Multiplication by 7 modulo 15 on 4 qubits (correct for the numbers 1..14)."""
    u = QuantumCircuit(4, name="×7 mod 15")
    u.swap(0, 1)
    u.swap(1, 2)
    u.swap(2, 3)
    u.x(range(4))
    return u


qc = QuantumCircuit(T + 4, T)
qc.x(T)                                 # work register = 1
qc.h(range(T))
step = mult_7_mod_15().to_gate()
for j in range(T):
    power = QuantumCircuit(4, name=f"×7^{2 ** j}")
    for _ in range(2 ** j % 4 or 4):    # 7^4 ≡ 1, so the powers repeat
        power.append(step, range(4))
    qc.append(power.to_gate().control(), [j] + list(range(T, T + 4)))
qc.append(QFTGate(T).inverse(), range(T))
qc.measure(range(T), range(T))

sim = AerSimulator(seed_simulator=11)
counts = sim.run(transpile(qc, sim), shots=1000).result().get_counts()
print(f"\nphase estimation, {T} qubits: {dict(sorted(counts.items()))}")

# --- 3. The classical finish ---------------------------------------------
print()
for bits, hits in sorted(counts.items()):
    k = int(bits, 2)
    frac = Fraction(k, 2 ** T).limit_denominator(N)
    r = frac.denominator
    ok = pow(A, r, N) == 1
    result = factor_from_order(A, r, N) if ok else None
    print(f"k = {k:>3}: {k}/{2 ** T} ≈ {str(frac):<4} → r = {r}  "
          f"{'7^r ≡ 1, factors ' + str(result) if result else 'no good, run it again'}")
