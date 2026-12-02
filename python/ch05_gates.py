"""Chapter 5. Gates as Rotations.

1. Phase is invisible to measurement, but H makes it visible.
2. H·Z·H is the same thing as X.
3. Trying to "copy" a qubit with CNOT.
4. What the transpiler turns our gates into on real hardware.
"""
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Operator, Statevector
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=5)


def counts(qc: QuantumCircuit) -> dict:
    m = qc.copy()
    m.measure_all()
    return sim.run(m, shots=1000).result().get_counts()


# --- 1. The invisible phase ----------------------------------------------
plus = QuantumCircuit(1)
plus.h(0)                       # |+⟩

minus = QuantumCircuit(1)
minus.h(0)
minus.z(0)                      # Z flips the sign of |1⟩: |+⟩ → |−⟩

print("|+⟩ measured right away: ", counts(plus))
print("|−⟩ measured right away: ", counts(minus))

plus_x = plus.copy()
plus_x.h(0)                     # look "in another basis"
minus_x = minus.copy()
minus_x.h(0)
print("|+⟩ after H:             ", counts(plus_x))
print("|−⟩ after H:             ", counts(minus_x))

# --- 2. H Z H == X -----------------------------------------------------
hzh = QuantumCircuit(1)
hzh.h(0)
hzh.z(0)
hzh.h(0)
x = QuantumCircuit(1)
x.x(0)
print("\nH·Z·H equals X:", Operator(hzh).equiv(Operator(x)))

# --- 3. An attempt at cloning -----------------------------------------
clone = QuantumCircuit(2)
clone.h(0)                      # the original: |+⟩ on qubit 0
clone.cx(0, 1)                  # "copy" it to qubit 1

wanted = QuantumCircuit(2)
wanted.h(0)
wanted.h(1)                     # what we'd like to get: |+⟩|+⟩

def amps(qc: QuantumCircuit) -> dict:
    """Nonzero amplitudes as {'00': 0.707, ...} (they are real here)."""
    return {str(k): float(round(v.real, 3)) for k, v in Statevector.from_instruction(qc).to_dict().items()}


print("\ngot:   ", amps(clone))
print("wanted:", amps(wanted))

# --- 4. What the hardware sees -----------------------------------------
native = transpile(hzh, basis_gates=["rz", "sx", "x", "cz"], optimization_level=0)
print("\nH·Z·H in IBM's native gates:")
print(native.draw())
print("after optimization:")
print(transpile(hzh, basis_gates=["rz", "sx", "x", "cz"], optimization_level=3).draw())
