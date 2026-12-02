"""Chapter 9. Grover's algorithm.

1. Grover on three qubits: find the marked string among eight.
2. How many iterations: overdo it and the answer gets "overcooked".
3. What this buys you at large N: a square root, and that's all.
"""
from math import asin, floor, pi, sin, sqrt

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=9)
MARKED = "101"
n = len(MARKED)
assert n == 3, "the oracle and diffuser below are built on CCX and work for exactly three qubits"


def oracle() -> QuantumCircuit:
    """Puts a minus sign on the MARKED string and touches nothing else."""
    o = QuantumCircuit(n, name="oracle")
    zeros = [i for i, b in enumerate(reversed(MARKED)) if b == "0"]
    if zeros:
        o.x(zeros)                  # turn MARKED into 111
    o.h(n - 1)
    o.ccx(0, 1, n - 1)              # CCZ = a minus on 111
    o.h(n - 1)
    if zeros:
        o.x(zeros)                  # put things back
    return o


def diffuser() -> QuantumCircuit:
    """Reflection about the mean: 2|s⟩⟨s| − I.

    This circuit actually gives I − 2|s⟩⟨s|, the same thing up to an overall factor of −1.
    A global phase doesn't affect probabilities, so we don't bother fixing it.
    """
    d = QuantumCircuit(n, name="diffuser")
    d.h(range(n))
    d.x(range(n))
    d.h(n - 1)
    d.ccx(0, 1, n - 1)
    d.h(n - 1)
    d.x(range(n))
    d.h(range(n))
    return d


def grover(iterations: int) -> QuantumCircuit:
    qc = QuantumCircuit(n)
    qc.h(range(n))
    for _ in range(iterations):
        qc.compose(oracle(), inplace=True)
        qc.compose(diffuser(), inplace=True)
    return qc


# --- 1. One run with the optimal number of iterations ---------------------
qc = grover(2)
qc.measure_all()
print("Grover, 2 iterations:", sim.run(qc, shots=1000).result().get_counts())

# --- 2. Probability of finding the answer vs. number of iterations -------
print("\niterations P(find 101)")
for k in range(7):
    p = Statevector(grover(k)).probabilities_dict().get(MARKED, 0)
    print(f"{k:>5}      {p:.3f}  {'█' * round(p * 40)}")

# --- 3. Large N -----------------------------------------------------------
print("\n      N            classical ~N/2     Grover ~(π/4)√N")
for bits in (10, 20, 40, 64, 128):
    N = 2 ** bits
    k = floor(pi / 4 * sqrt(N))
    print(f"2^{bits:<4}   {N / 2:>18.3g}   {k:>18.3g}")

theta = asin(1 / sqrt(2 ** n))
print(f"\ntheory for N = 8: sin²(5θ) = {sin(5 * theta) ** 2:.3f} at 2 iterations")
