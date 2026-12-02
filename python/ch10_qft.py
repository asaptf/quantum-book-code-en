"""Chapter 10. The Quantum Fourier Transform and phase estimation.

1. The QFT finds a period: a state with period 4 gives peaks every 16/4 = 4.
2. The offset doesn't matter: the same period with a different start gives the same peaks.
3. Phase estimation: we learn a gate's phase to 4 and 5 bits of precision.
"""
from math import pi

from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFTGate
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=10)


def run(qc: QuantumCircuit, shots: int = 1000) -> dict:
    counts = sim.run(transpile(qc, sim), shots=shots).result().get_counts()
    return dict(sorted(counts.items(), key=lambda kv: -kv[1]))


def as_ints(counts: dict) -> dict:
    return {int(k, 2): v for k, v in counts.items()}


# --- 1–2. Period ---------------------------------------------------------
n = 4                                   # 16 values of x
for offset in (1, 3):
    qc = QuantumCircuit(n)
    if offset & 1:
        qc.x(0)
    if offset & 2:
        qc.x(1)
    qc.h([2, 3])                        # x = offset, offset+4, offset+8, offset+12
    qc.append(QFTGate(n), range(n))
    qc.measure_all()
    print(f"period 4, start {offset}: after QFT {as_ints(run(qc))}")


# --- 3. Phase estimation -------------------------------------------------
def phase_estimation(phi: float, t: int) -> dict:
    """t counting qubits, one target. U = P(2πφ), its eigenvector is |1⟩."""
    qc = QuantumCircuit(t + 1, t)
    qc.x(t)                             # target qubit in |1⟩
    qc.h(range(t))
    for j in range(t):
        qc.cp(2 * pi * phi * 2 ** j, j, t)   # U to the power 2^j, controlled by qubit j
    qc.append(QFTGate(t).inverse(), range(t))
    qc.measure(range(t), range(t))
    return run(qc)


print()
for phi, t in [(5 / 16, 4), (1 / 3, 5)]:
    counts = phase_estimation(phi, t)
    top = list(counts.items())[:3]
    shown = ", ".join(f"{k} → {int(k, 2)}/{2 ** t} = {int(k, 2) / 2 ** t:.4f} ({v})" for k, v in top)
    print(f"φ = {phi:.4f}, {t} bits: {shown}")
