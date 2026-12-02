"""Chapter 15. The three-qubit repetition code.

We encode one logical qubit into three physical ones, flip each at random
with probability p, measure the syndrome on two ancilla qubits and correct.
Then we check that this code is helpless against phase errors.
"""
from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister
from qiskit.circuit.library import IGate
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, pauli_error

SHOTS = 20_000
NOISE = IGate(label="noise")            # "the place where trouble happens"


def simulator(p: float, kind: str = "X") -> AerSimulator:
    model = NoiseModel()
    model.add_quantum_error(pauli_error([(kind, p), ("I", 1 - p)]), "noise", [0])
    model.add_quantum_error(pauli_error([(kind, p), ("I", 1 - p)]), "noise", [1])
    model.add_quantum_error(pauli_error([(kind, p), ("I", 1 - p)]), "noise", [2])
    return AerSimulator(noise_model=model, seed_simulator=15)


def bare() -> QuantumCircuit:
    """One unprotected qubit: |1⟩, noise, measurement."""
    qc = QuantumCircuit(1, 1)
    qc.x(0)
    qc.append(NOISE, [0])
    qc.measure(0, 0)
    return qc


def protected(plus: bool = False) -> QuantumCircuit:
    data = QuantumRegister(3, "d")
    anc = QuantumRegister(2, "a")
    syndrome = ClassicalRegister(2, "s")
    out = ClassicalRegister(1, "out")
    qc = QuantumCircuit(data, anc, syndrome, out)

    # 1. Encoding: |1⟩ → |111⟩ (or |+⟩ → (|000⟩ + |111⟩)/√2)
    qc.h(data[0]) if plus else qc.x(data[0])
    qc.cx(data[0], data[1])
    qc.cx(data[0], data[2])

    # 2. Noise: each qubit can go bad independently
    for q in data:
        qc.append(NOISE, [q])

    # 3. Syndrome: the parities d0⊕d1 and d1⊕d2; the data itself is not measured
    qc.cx(data[0], anc[0])
    qc.cx(data[1], anc[0])
    qc.cx(data[1], anc[1])
    qc.cx(data[2], anc[1])
    qc.measure(anc, syndrome)

    # 4. Correction based on the syndrome (s = a1 a0)
    with qc.if_test((syndrome, 0b01)):
        qc.x(data[0])                   # d0 disagrees with d1, but d1 agrees with d2
    with qc.if_test((syndrome, 0b11)):
        qc.x(data[1])                   # d1 disagrees with both
    with qc.if_test((syndrome, 0b10)):
        qc.x(data[2])

    # 5. Decoding back into one qubit, then measurement
    qc.cx(data[0], data[2])
    qc.cx(data[0], data[1])
    if plus:
        qc.h(data[0])                   # |+⟩ → 0, |−⟩ → 1
    qc.measure(data[0], out)
    return qc


def error_rate(qc: QuantumCircuit, sim: AerSimulator, expected: str) -> float:
    counts = sim.run(qc, shots=SHOTS).result().get_counts()
    wrong = sum(n for key, n in counts.items() if key.split()[0] != expected)
    return wrong / SHOTS


print("   p    unprotected  encoded   theory 3p²−2p³")
for p in (0.01, 0.05, 0.10, 0.20, 0.30, 0.50):
    sim = simulator(p)
    raw = error_rate(bare(), sim, "1")
    enc = error_rate(protected(), sim, "1")
    print(f"{p:5.2f}   {raw:9.4f}   {enc:7.4f}   {3 * p**2 - 2 * p**3:9.4f}")

# Phase error: encode |+⟩, flip the phase with probability 10%
sim = simulator(0.10, kind="Z")
print(f"\nphase errors, p = 0.10: logical error {error_rate(protected(plus=True), sim, '0'):.4f}"
      f" (theory for an odd number of phase errors 3p(1−p)² + p³ = {3 * 0.1 * 0.9**2 + 0.1**3:.4f})")

# What does a logical qubit cost in the surface code?
# A rough model: logical error per cycle ε(d) ≈ 0.1 / Λ^((d+1)/2),
# where Λ is how many times the error drops when d → d+2 (Willow in 2024 had Λ ≈ 2.1).
TARGET = 1e-12                          # what algorithms with trillions of operations need
print(f"\ntarget: {TARGET:g} errors per logical qubit per cycle")
print("   Λ   distance d    physical qubits per logical (2d²−1)")
for lam in (2, 4, 10):
    d = 3
    while 0.1 / lam ** ((d + 1) / 2) > TARGET:
        d += 2
    print(f"{lam:4}   {d:11}   {2 * d * d - 1:,}")
