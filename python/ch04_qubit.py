"""Chapter 4. Inside a qubit: amplitudes, probabilities and shots.

A simulator can do what a real quantum computer can't:
show the amplitudes directly. Let's enjoy it while we can.
"""
from math import degrees, pi, sin

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator


def show(name: str, qc: QuantumCircuit) -> None:
    sv = Statevector.from_instruction(qc)
    a0, a1 = sv.data           # in our examples the amplitudes are real,
                               # so we print only .real
    p0, p1 = sv.probabilities()
    print(f"{name:10} amplitudes: {a0.real:+.3f}, {a1.real:+.3f}   "
          f"probabilities: {p0:.3f}, {p1:.3f}")


zero = QuantumCircuit(1)                 # |0⟩ — where a qubit starts

plus = QuantumCircuit(1)
plus.h(0)                                # H|0⟩ — "plus"

minus = QuantumCircuit(1)
minus.x(0)
minus.h(0)                               # H|1⟩ — "minus"

THETA = 2 * pi / 3                       # 120° — a "biased coin"; try other angles
EXPECTED = sin(THETA / 2) ** 2           # theoretical probability of a 1
tilted = QuantumCircuit(1)
tilted.ry(THETA, 0)

for name, qc in [("|0⟩", zero), ("H|0⟩", plus), ("H|1⟩", minus), (f"Ry({degrees(THETA):.0f}°)", tilted)]:
    show(name, qc)

# --- How many shots does it take to learn a probability? ----------------
print()
measured = tilted.copy()
measured.measure_all()
sim = AerSimulator(seed_simulator=1)
for shots in [10, 100, 1_000, 10_000, 100_000]:
    counts = sim.run(measured, shots=shots).result().get_counts()
    estimate = counts.get("1", 0) / shots
    print(f"shots: {shots:>7}   estimate P(1) = {estimate:.4f}   error = {abs(estimate - EXPECTED):.4f}")
