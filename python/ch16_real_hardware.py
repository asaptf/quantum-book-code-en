"""Chapter 16. Running on a real IBM quantum computer.

Three circuits: a Bell pair, a five-qubit GHZ in the usual basis and a GHZ with a parity check
in the X basis. One job on a real processor, plus the same circuits on an ideal
simulator and on a simulator with the processor's noise model.

Without flags the script sends nothing: it takes the hardware results from
data/ch16_hardware.json (if the file is missing, the "hardware" column is skipped).
A new job is submitted to a processor only when you ask for it explicitly:

    python ch16_real_hardware.py --hardware

Submitting requires a saved IBM Quantum account (see Appendix C).
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from qiskit import QuantumCircuit
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime.fake_provider import FakeMarrakesh

N = 5
SHOTS = 4000
DATA = Path(__file__).parent / "data" / "ch16_hardware.json"


def bell() -> QuantumCircuit:
    qc = QuantumCircuit(2, name="bell")
    qc.h(0)
    qc.cx(0, 1)
    qc.measure_all()
    return qc


def ghz(n: int = N, x_basis: bool = False) -> QuantumCircuit:
    qc = QuantumCircuit(n, name="ghz_x" if x_basis else "ghz_z")
    qc.h(0)
    for i in range(n - 1):
        qc.cx(i, i + 1)
    if x_basis:
        qc.h(range(n))              # measure in the X basis: an ideal GHZ always has even parity
    qc.measure_all()
    return qc


CIRCUITS = [bell(), ghz(), ghz(x_basis=True)]
ZEROS, ONES = "0" * N, "1" * N


def run_on_hardware() -> dict:
    from qiskit_ibm_runtime import QiskitRuntimeService, Sampler

    service = QiskitRuntimeService()
    backend = service.least_busy(operational=True, simulator=False)   # first the machine,
    pm = generate_preset_pass_manager(optimization_level=3, backend=backend)  # then compile for it
    isa = pm.run(CIRCUITS)
    job = Sampler(mode=backend).run(isa, shots=SHOTS)
    print(f"job {job.job_id()} submitted to {backend.name}, waiting in the queue...")
    result = job.result()
    usage = job.metrics()["usage"]["qpu_charge_time_seconds"]
    return {
        "backend": backend.name,
        "job_id": job.job_id(),
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "quantum_seconds": usage,
        "circuits": [qc.name for qc in CIRCUITS],
        "shots": SHOTS,
        "layouts": [c.layout.final_index_layout() for c in isa],
        "counts": [r.data.meas.get_counts() for r in result],
    }


def load_hardware() -> dict | None:
    if "--hardware" in sys.argv:
        hw = run_on_hardware()
        DATA.parent.mkdir(exist_ok=True)
        DATA.write_text(json.dumps(hw, indent=1, ensure_ascii=False))
        return hw
    if not DATA.exists():
        print("no data/ch16_hardware.json: showing simulators only "
              "(to run on hardware: --hardware)\n")
        return None
    hw = json.loads(DATA.read_text())
    # N was changed (exercise at the end of the chapter): the old hardware run does not fit
    if any(len(next(iter(c))) != qc.num_qubits for c, qc in zip(hw["counts"], CIRCUITS)):
        print("data/ch16_hardware.json was recorded for a different N: showing simulators only\n")
        return None
    # The saved run must match the current circuits, otherwise the comparison is meaningless
    assert len(hw["counts"]) == len(CIRCUITS), "the file has a different set of circuits"
    assert all(sum(c.values()) == SHOTS for c in hw["counts"]), "the file has a different number of shots"
    return hw


def share(counts, keys):
    return sum(counts.get(k, 0) for k in keys) / sum(counts.values())


def parity(counts):
    """⟨X⊗n⟩ = P(even number of ones) − P(odd)."""
    total = sum(counts.values())
    return sum((-1) ** k.count("1") * v for k, v in counts.items()) / total


def main() -> None:
    hw = load_hardware()

    # --- What the transpiler does (locally, for a noisy copy of Marrakesh) ---
    fake = FakeMarrakesh()
    pm = generate_preset_pass_manager(optimization_level=3, backend=fake, seed_transpiler=16)
    for qc in CIRCUITS[:2]:
        isa = pm.run(qc)
        ops = dict(isa.count_ops())
        ops.pop("barrier", None)
        print(f"{qc.name}: before transpiling {dict(qc.remove_final_measurements(inplace=False).count_ops())}, "
              f"after {ops}, depth {isa.depth()}")

    # --- Three sources: ideal, noise model, hardware -----------------------
    ideal = AerSimulator(seed_simulator=16)
    noisy = AerSimulator.from_backend(fake, seed_simulator=16)
    names = ["ideal", "model"] + (["hardware"] if hw else [])

    if hw:
        print(f"\nhardware: {hw['backend']}, {hw['date']}, {SHOTS} shots per circuit, "
              f"quantum time {hw['quantum_seconds']} s")
    print(f"\n{'':28}" + "".join(f"{n:>9}" for n in names))
    rows = []
    for i, qc in enumerate(CIRCUITS):
        sources = [sim.run(pm.run(qc), shots=SHOTS).result().get_counts() for sim in (ideal, noisy)]
        if hw:
            sources.append(hw["counts"][i])
        rows.append(sources)
        if qc.name == "bell":
            vals = [share(c, ["00", "11"]) for c in sources]
            label = "Bell: share 00 + 11"
        elif qc.name == "ghz_z":
            vals = [share(c, [ZEROS, ONES]) for c in sources]
            label = f"GHZ-{N}: share {ZEROS} + {ONES}"
        else:
            vals = [parity(c) for c in sources]
            label = f"GHZ-{N} in X basis: ⟨X⊗{N}⟩"
        print(f"{label:28}" + "".join(f"{v:9.3f}" for v in vals))

    # Two GHZ checks: in the Z basis the share of "all zeros or all ones", in the X basis the share of even strings.
    # If both circuits prepared the same state, the fidelity F would be squeezed between
    # P_Z + P_X − 1 and min(P_Z, P_X). These are bounds, not a measured value.
    print()
    for j, name in enumerate(names):
        pz = share(rows[1][j], [ZEROS, ONES])
        px = (1 + parity(rows[2][j])) / 2
        print(f"GHZ-{N} ({name}): P_Z = {pz:.4f}, P_X = {px:.4f}, "
              f"fidelity between {pz + px - 1:.3f} and {min(pz, px):.3f}")

    if not hw:
        return
    counts = hw["counts"][1]
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:6]
    print(f"\nGHZ-{N} on hardware, most frequent strings:", top)
    dist = {}
    for k, v in counts.items():
        if k not in (ZEROS, ONES):
            d = min(k.count("1"), k.count("0"))      # distance to the nearest correct string
            dist[d] = dist.get(d, 0) + v
    wrong = sum(dist.values())
    print(f"wrong shots {wrong}: " +
          ", ".join(f"{v} ({v / wrong:.1%}) at distance {d}" for d, v in sorted(dist.items())))
    print("physical qubits on hardware: Z circuit", hw["layouts"][1], ", X circuit", hw["layouts"][2])


if __name__ == "__main__":
    main()
