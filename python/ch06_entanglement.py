"""Chapter 6. Entanglement.

1. A Bell pair: the qubits always agree.
2. Bit order in Qiskit: qubit 0 is on the right.
3. Entanglement is not telepathy: Bob can't see what Alice did.
4. The CHSH game: a quantum team wins more often than any classical one can.
"""
from math import pi

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=11)


def run(qc: QuantumCircuit, shots: int = 1000) -> dict:
    return sim.run(qc, shots=shots).result().get_counts()


def bell() -> QuantumCircuit:
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.cx(0, 1)
    return qc


# --- 1. Bell pair ---------------------------------------------------------
qc = bell()
qc.measure_all()
print("Bell pair:", run(qc))

# --- 2. Bit order --------------------------------------------------------
order = QuantumCircuit(2)
order.x(0)                       # a 1 on qubit 0 only
order.measure_all()
print("X on qubit 0:", run(order))

# --- 3. No signaling -----------------------------------------------------
# Alice (qubit 0) measures either as is or "in another basis" (H before the
# measurement). Bob (qubit 1) always measures as is and looks only at his own bit.
for alice_basis in ["Z", "X"]:
    qc = bell()
    if alice_basis == "X":
        qc.h(0)
    qc.measure_all()
    bob = {"0": 0, "1": 0}
    for bits, n in run(qc, shots=20_000).items():
        bob[bits[0]] += n            # Bob's bit is the left character (qubit 1)
    print(f"Alice measures in the {alice_basis} basis: Bob sees {bob}")

# --- 4. The CHSH game ----------------------------------------------------
# A referee gives Alice a bit x and Bob a bit y. Without talking, they answer with bits a and b.
# They win if a XOR b == x AND y.
ALICE = {0: 0.0, 1: pi / 4}          # Alice's "polarizer" angle for x = 0, 1
BOB = {0: pi / 8, 1: -pi / 8}        # Bob's angle for y = 0, 1
SHOTS = 5_000

wins = total = 0
for x in (0, 1):
    for y in (0, 1):
        qc = bell()
        qc.ry(-2 * ALICE[x], 0)       # rotate to measure at the right angle
        qc.ry(-2 * BOB[y], 1)
        qc.measure_all()
        for bits, n in run(qc, shots=SHOTS).items():
            b, a = int(bits[0]), int(bits[1])
            if (a ^ b) == (x & y):
                wins += n
        total += SHOTS
print(f"\nCHSH, quantum strategy:   {wins / total:.3f}")

# Best classical strategy: both always answer 0. They lose only when x = y = 1.
classical = sum(1 for x in (0, 1) for y in (0, 1) if (0 ^ 0) == (x & y)) / 4
print(f"CHSH, best classical:     {classical:.3f}")
