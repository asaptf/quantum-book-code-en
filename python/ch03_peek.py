"""Chapter 3. Peeking destroys interference.

Three circuits with two H gates (two single-qubit ones and one two-qubit one):
  1. no peeking                   -> always 0 (interference works);
  2. measure between the two H    -> 50/50 (interference is gone);
  3. a "spy": a second qubit quietly
     stores the first one's value -> also 50/50, though nobody measured the spy.
"""
from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=7)


def run(qc: QuantumCircuit, shots: int = 1000) -> dict:
    return sim.run(qc, shots=shots).result().get_counts()


# 1. Honest interference: H, H.
clean = QuantumCircuit(1, 1)
clean.h(0)
clean.h(0)
clean.measure(0, 0)

# 2. Peeking in the middle: H, measure, H.
peek = QuantumCircuit(1, 2)
peek.h(0)
peek.measure(0, 1)      # the mid-circuit measurement goes to its own bit
peek.h(0)
peek.measure(0, 0)

# 3. A spy: the second qubit copies the first one's 0/1, but nobody reads it.
q = QuantumRegister(2, "q")
c = ClassicalRegister(1, "c")
spy = QuantumCircuit(q, c)
spy.h(q[0])
spy.cx(q[0], q[1])      # the spy remembers which path the qubit took
spy.h(q[0])
spy.measure(q[0], c[0])  # measure only the first qubit

print("no peeking:   ", run(clean))
# in the second circuit keep only the final bit (the rightmost character)
final = {}
for bits, n in run(peek).items():
    final[bits[-1]] = final.get(bits[-1], 0) + n
print("with peeking: ", final)
print("with a spy:   ", run(spy))
