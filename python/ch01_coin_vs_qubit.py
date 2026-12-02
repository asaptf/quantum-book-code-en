"""Chapter 1. Coin vs. qubit.

Flip a fair coin twice in a row and you get a random result.
"Flip" a qubit that starts in |0⟩ twice in a row (the H gate, twice) and
an ideal circuit gives 0. Every time. (Measure it between the two H gates and
you're back to 50/50 — see Chapter 3.)
The difference: a qubit has amplitudes instead of probabilities, and amplitudes
can cancel each other out.
"""
import random

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

SHOTS = 1000

# --- Classical coin: two flips in a row ---------------------------------
random.seed(42)
coin = {"0": 0, "1": 0}
for _ in range(SHOTS):
    side = random.choice("01")    # first flip
    side = random.choice("01")    # second flip: the first one is forgotten
    coin[side] += 1
print("coin, two flips:", coin)

# --- Qubit: one "flip" -------------------------------------------------
one = QuantumCircuit(1)
one.h(0)
one.measure_all()

# --- Qubit: two "flips" in a row ---------------------------------------
two = QuantumCircuit(1)
two.h(0)
two.h(0)
two.measure_all()

sim = AerSimulator(seed_simulator=42)
print("qubit, one H:   ", sim.run(one, shots=SHOTS).result().get_counts())
print("qubit, two H:   ", sim.run(two, shots=SHOTS).result().get_counts())
