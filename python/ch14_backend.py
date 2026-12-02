"""Chapter 14. The spec sheet of a real processor.

We read the specs of IBM Heron (ibm_marrakesh, 156 qubits) from a calibration snapshot
that ships with qiskit-ibm-runtime. No account needed: it's a "fake"
backend with real numbers as of the snapshot date.
"""
from statistics import median

from qiskit_ibm_runtime.fake_provider import FakeMarrakesh

backend = FakeMarrakesh()
props = backend.properties()
target = backend.target
qubits = range(backend.num_qubits)

print(f"{backend.name}: {backend.num_qubits} qubits, snapshot from {props.last_update_date:%d.%m.%Y}")
print("basis operations:", ", ".join(sorted(target.operation_names)))

t1 = median(props.t1(q) for q in qubits) * 1e6
t2 = median(props.t2(q) for q in qubits) * 1e6
print(f"T1 (median): {t1:.0f} µs,  T2 (median): {t2:.0f} µs")


def stats(name):
    inst = target[name].values()
    return median(i.error for i in inst), median(i.duration for i in inst) * 1e9


for name, label in [("sx", "single-qubit √X"), ("cz", "two-qubit CZ"), ("measure", "measurement")]:
    err, ns = stats(name)
    print(f"{label:>16}: error {err:.2%}, duration {ns:,.0f} ns")

# Qubit pairs with a CZ between them: only neighbors are connected
pairs = {tuple(sorted(q)) for q in target["cz"]}
print(f"directly connected pairs: {len(pairs)} of {backend.num_qubits * (backend.num_qubits - 1) // 2} possible")

# What limits circuit depth: lifetime or errors?
cz_err, cz_ns = stats("cz")
print(f"CZs that would fit within T2: ~{t2 * 1000 / cz_ns:,.0f}")
for n in (10, 100, 300, 1000):
    print(f"  {n:>4} CZs in a row without a single error: {(1 - cz_err) ** n:.1%}")
