"""The first quantum program: a Bell pair.

Two qubits get entangled, and when measured they always agree:
either both 0 or both 1, about half the time each.
"""
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

qc = QuantumCircuit(2)
qc.h(0)          # put qubit 0 into superposition
qc.cx(0, 1)      # entangle qubit 1 with qubit 0
qc.measure_all()

print(qc.draw())

counts = AerSimulator().run(qc, shots=1000, seed_simulator=42).result().get_counts()
print(counts)
