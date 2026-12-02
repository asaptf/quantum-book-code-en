"""Chapter 12. Simulating Nature: VQE for the hydrogen molecule.

The H₂ Hamiltonian at a bond length of 0.735 Å in the STO-3G basis, mapped onto two qubits
(parity mapping with two-qubit reduction): the standard coefficients from the Qiskit
tutorials. Energies in hartree, without nuclear repulsion.
"""
import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import Parameter
from qiskit.primitives import StatevectorEstimator
from qiskit.quantum_info import SparsePauliOp
from qiskit_aer import AerSimulator
from scipy.optimize import minimize

H = SparsePauliOp.from_list([
    ("II", -1.052373245772859),
    ("IZ", 0.39793742484318045),
    ("ZI", -0.39793742484318045),
    ("ZZ", -0.01128010425623538),
    ("XX", 0.18093119978423156),
])
NUCLEAR_REPULSION = 0.7199689944489797
CHEMICAL_ACCURACY = 0.0016             # 1 kcal/mol ≈ 1.6 millihartree

# --- The exact answer: just diagonalize a 4×4 matrix -----------------------
exact = np.linalg.eigvalsh(H.to_matrix())[0]
print(f"exact ground-state energy:   {exact:.6f} Ha")

# --- Ansatz: a single knob, θ --------------------------------------------
theta = Parameter("θ")
ansatz = QuantumCircuit(2)
ansatz.x(0)                            # the Hartree–Fock approximation: |01⟩
ansatz.ry(theta, 1)
ansatz.cx(1, 0)                        # cos(θ/2)|01⟩ + sin(θ/2)|10⟩

estimator = StatevectorEstimator()
calls = []


def energy(params) -> float:
    result = estimator.run([(ansatz, H, [params[0]])]).result()[0]
    e = float(result.data.evs)
    calls.append(e)
    return e


print(f"Hartree–Fock energy (θ = 0): {energy([0.0]):.6f} Ha")

# --- The variational loop: a classical optimizer turns the knob -----------
calls.clear()
res = minimize(energy, x0=[0.5], method="COBYLA", options={"maxiter": 60})
print(f"VQE: θ = {res.x[0]:.4f}, energy {res.fun:.6f} Ha in {len(calls)} calls")
print(f"VQE error: {abs(res.fun - exact) * 1000:.4f} mHa (chemical accuracy is 1.6 mHa)")
print(f"with nuclear repulsion: {res.fun + NUCLEAR_REPULSION:.6f} Ha")
print("the optimizer's first steps:", ", ".join(f"{e:.4f}" for e in calls[:6]))

# --- And on hardware: the energy has to be estimated from shots -----------
# The II, IZ, ZI, ZZ terms are measured in the usual basis, the XX term after H on both qubits.
sim = AerSimulator()
best = ansatz.assign_parameters({theta: res.x[0]})
z_circ = best.measure_all(inplace=False)
x_circ = best.copy()
x_circ.h([0, 1])
x_circ.measure_all()
c = dict(zip(H.paulis.to_labels(), H.coeffs.real))


def sign(bits: str, qubits) -> int:
    return (-1) ** sum(int(bits[-1 - q]) for q in qubits)


def energy_from_shots(shots: int, seed: int) -> float:
    zc = sim.run(z_circ, shots=shots, seed_simulator=seed).result().get_counts()
    xc = sim.run(x_circ, shots=shots, seed_simulator=seed + 1000).result().get_counts()
    e = c["II"]
    for bits, n in zc.items():
        e += n / shots * (c["IZ"] * sign(bits, [0]) + c["ZI"] * sign(bits, [1]) + c["ZZ"] * sign(bits, [0, 1]))
    for bits, n in xc.items():
        e += n / shots * c["XX"] * sign(bits, [0, 1])
    return e


print()
for shots in (100, 1_000, 10_000, 100_000):
    runs = [energy_from_shots(shots, seed) for seed in range(30)]
    print(f"shots per basis {shots:>7}: mean {np.mean(runs):.4f} Ha, spread ±{np.std(runs) * 1000:5.2f} mHa")
