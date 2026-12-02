"""Chapter 7. Interference.

1. A one-qubit interferometer: H, phase, H. Probability of zero = cos²(φ/2).
2. The Elitzur–Vaidman bomb tester: learn that a bomb is live without setting it off.
3. Five qubits, 32 paths: well-placed phases leave a single answer.
4. The same 32 paths with random phases: noise.
5. A "which path" leak: interference vanishes even if nobody measured anything.
"""
import cmath
import random
from math import cos, pi

from qiskit import QuantumCircuit
from qiskit.circuit.library import DiagonalGate
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=7)


def run(qc: QuantumCircuit, shots: int = 1000) -> dict:
    return sim.run(qc, shots=shots).result().get_counts()


# --- 1. A one-qubit interferometer ---------------------------------------
print("phase φ  P(0) on simulator    theory cos²(φ/2)")
for k in range(5):
    phi = k * pi / 4
    qc = QuantumCircuit(1)
    qc.h(0)               # split the "beam" into two paths
    qc.p(phi, 0)          # delay one of the paths by phase φ
    qc.h(0)               # bring the paths back together
    qc.measure_all()
    p0 = run(qc, shots=4000).get("0", 0) / 4000
    print(f"{45 * k:>4}°   {p0:.3f}                {cos(phi / 2) ** 2:.3f}")

# --- 2. The Elitzur–Vaidman bomb -----------------------------------------
# Path 1 is blocked by the bomb: if the photon goes there, the bomb "measures" it and explodes.
# Bit c0: did the bomb go off; bit c1: which detector clicked at the output.
def bomb_test(live: bool) -> dict:
    qc = QuantumCircuit(1, 2)
    qc.h(0)
    if live:
        qc.measure(0, 0)  # a live bomb = a mid-circuit measurement
    qc.h(0)
    qc.measure(0, 1)
    return run(qc, shots=4000)

print("\ndud bomb: ", bomb_test(live=False))
print("live bomb:", bomb_test(live=True))

# --- 3. Five qubits, the right phases ------------------------------------
SECRET = "10110"
n = len(SECRET)
qc = QuantumCircuit(n)
qc.h(range(n))                         # 32 paths of equal amplitude
for i, bit in enumerate(reversed(SECRET)):
    if bit == "1":
        qc.z(i)                        # a minus on the paths where this qubit is 1
qc.h(range(n))                         # bring the paths together
qc.measure_all()
print("\nright phases:", run(qc))

# --- 4. The same 32 paths with random phases -----------------------------
random.seed(2026)
phases = [random.uniform(0, 2 * pi) for _ in range(2 ** n)]
qc = QuantumCircuit(n)
qc.h(range(n))
qc.append(DiagonalGate([cmath.exp(1j * t) for t in phases]), range(n))
qc.h(range(n))
qc.measure_all()
counts = run(qc)
top = sorted(counts.items(), key=lambda kv: -kv[1])[:3]
print(f"random phases: {len(counts)} different answers, most frequent {top}")

# --- 5. Leaking path information -----------------------------------------
# Qubit 1 is the "environment". If the photon takes path 1, the environment turns a little,
# by an angle θ. We do NOT measure the environment.
print("\nleak θ     P(0)    theory (1 + cos(θ/2)) / 2")
for k in (0, 1, 2, 4):
    theta = k * pi / 4
    qc = QuantumCircuit(2, 1)
    qc.h(0)
    qc.cry(theta, 0, 1)                # path 1 leaves a trace in the environment
    qc.h(0)
    qc.measure(0, 0)
    p0 = run(qc, shots=4000).get("0", 0) / 4000
    print(f"{45 * k:>6}°   {p0:.3f}   {(1 + cos(theta / 2)) / 2:.3f}")
