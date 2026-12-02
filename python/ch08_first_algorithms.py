"""Chapter 8. First Algorithms and Oracles.

1. Phase kickback: CNOT changes not the target qubit but the phase of the control.
2. Deutsch: constant or balanced function of one bit, in a single call.
3. Deutsch–Jozsa on 4 bits.
4. Bernstein–Vazirani: a secret string in one call instead of n.
5. Simon: the hidden period of a function.
"""
from itertools import product

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=8)


def run(qc: QuantumCircuit, shots: int = 1000) -> dict:
    return sim.run(qc, shots=shots).result().get_counts()


# --- 1. Phase kickback ---------------------------------------------------
qc = QuantumCircuit(2, 1)
qc.h(0)                 # control qubit in |+⟩
qc.x(1)
qc.h(1)                 # target qubit in |−⟩
qc.cx(0, 1)             # "flip the target if the control = 1"
qc.h(0)
qc.measure(0, 0)        # look at the CONTROL qubit
print("phase kickback, control qubit:", run(qc))


# --- 2. Deutsch ----------------------------------------------------------
# Oracle U_f: |x⟩|y⟩ → |x⟩|y ⊕ f(x)⟩. Qubit 0 is the input x, qubit 1 the answer y.
def deutsch_oracle(kind: str) -> QuantumCircuit:
    o = QuantumCircuit(2, name=kind)
    if kind == "f(x) = 1":
        o.x(1)
    elif kind == "f(x) = x":
        o.cx(0, 1)
    elif kind == "f(x) = NOT x":
        o.cx(0, 1)
        o.x(1)
    return o                                    # "f(x) = 0": do nothing


print()
for kind in ["f(x) = 0", "f(x) = 1", "f(x) = x", "f(x) = NOT x"]:
    qc = QuantumCircuit(2, 1)
    qc.x(1)
    qc.h([0, 1])
    qc.compose(deutsch_oracle(kind), inplace=True)   # ONE call to the function
    qc.h(0)
    qc.measure(0, 0)
    verdict = "constant" if run(qc) == {"0": 1000} else "balanced"
    print(f"Deutsch, {kind:<12} → {verdict}")


# --- 3. Deutsch–Jozsa ----------------------------------------------------
N = 4


def dj_oracle(kind: str) -> QuantumCircuit:
    o = QuantumCircuit(N + 1)
    if kind == "constant":
        o.x(N)                                  # f(x) = 1 for all x
    else:
        for i in (0, 2, 3):                     # f(x) = x0 ⊕ x2 ⊕ x3: exactly half are ones
            o.cx(i, N)
    return o


print()
for kind in ["constant", "balanced"]:
    qc = QuantumCircuit(N + 1, N)
    qc.x(N)
    qc.h(range(N + 1))
    qc.compose(dj_oracle(kind), inplace=True)
    qc.h(range(N))
    qc.measure(range(N), range(N))
    print(f"Deutsch–Jozsa, {kind}: {run(qc)}")


# --- 4. Bernstein–Vazirani -----------------------------------------------
SECRET = "101101"
n = len(SECRET)


def bv_oracle(secret: str) -> QuantumCircuit:
    """f(x) = s·x mod 2. From the outside it's a black box."""
    o = QuantumCircuit(len(secret) + 1, name="oracle")
    for i, bit in enumerate(reversed(secret)):
        if bit == "1":
            o.cx(i, len(secret))
    return o


qc = QuantumCircuit(n + 1, n)
qc.x(n)
qc.h(range(n + 1))
qc.compose(bv_oracle(SECRET), inplace=True)          # a single call
qc.h(range(n))
qc.measure(range(n), range(n))
print(f"\nBernstein–Vazirani, one call: {run(qc)}")


# --- 5. Simon ------------------------------------------------------------
# f(x) = f(x ⊕ s) for a hidden string s. Classically it takes ~2^(n/2) calls,
# on a quantum computer about n.
S = "110"
m = len(S)


def simon_oracle(s: str) -> QuantumCircuit:
    """Simon's oracle for a nonzero string s."""
    m = len(s)
    o = QuantumCircuit(2 * m, name="oracle")
    for i in range(m):
        o.cx(i, m + i)                          # copy x into the second register
    k = s[::-1].index("1")                      # the first qubit where s has a 1
    for i, bit in enumerate(reversed(s)):
        if bit == "1":
            o.cx(k, m + i)                      # glue x and x ⊕ s together
    return o


qc = QuantumCircuit(2 * m, m)
qc.h(range(m))
qc.compose(simon_oracle(S), inplace=True)
qc.h(range(m))
qc.measure(range(m), range(m))
counts = run(qc, shots=20)
ys = sorted(counts)
print(f"\nSimon, 20 runs, the y values we got: {ys}")


def dot(a: str, b: str) -> int:
    return sum(int(p) * int(q) for p, q in zip(a, b)) % 2


candidates = ["".join(bits) for bits in product("01", repeat=m) if "1" in bits]
found = [s for s in candidates if all(dot(s, y) == 0 for y in ys)]
print(f"strings s with y·s = 0 for every y: {found}")
