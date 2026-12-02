"""Chapter 13. Optimization: QAOA for MaxCut.

A graph with 6 vertices. Split the vertices into two groups so that as many edges as possible
connect different groups. We compare QAOA with brute force and with a random cut.
"""
from itertools import product
from math import pi

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from scipy.optimize import minimize

EDGES = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0), (0, 3), (1, 4), (2, 5), (0, 2)]
N = 6
STARTS = 20                             # random starts for the optimizer


def cut(bits: str) -> int:
    """How many edges are cut. bits[-1 - v] is the group of vertex v (Qiskit order)."""
    return sum(bits[-1 - u] != bits[-1 - v] for u, v in EDGES)


# --- Brute force: 64 options ---------------------------------------------
all_cuts = {"".join(b): cut("".join(b)) for b in product("01", repeat=N)}
best = max(all_cuts.values())
print(f"edges: {len(EDGES)}, best cut (brute force): {best}, "
      f"optimal colorings: {sum(v == best for v in all_cuts.values())}")
print(f"a random cut on average: {np.mean(list(all_cuts.values())):.2f}")


# --- QAOA ----------------------------------------------------------------
def qaoa(params) -> QuantumCircuit:
    p = len(params) // 2
    gammas, betas = params[:p], params[p:]
    qc = QuantumCircuit(N)
    qc.h(range(N))
    for g, b in zip(gammas, betas):
        for u, v in EDGES:              # "cost": the phase depends on whether the edge is cut
            qc.rzz(-g, u, v)
        qc.rx(2 * b, range(N))          # "mixing"
    return qc


def expected_cut(params) -> float:
    probs = Statevector(qaoa(params)).probabilities_dict()
    return sum(p * cut(bits) for bits, p in probs.items())


for p in (1, 2, 3):
    rng = np.random.default_rng(13)
    tries = [minimize(lambda x: -expected_cut(x), rng.uniform(0, pi, 2 * p), method="COBYLA")
             for _ in range(STARTS)]
    res = min(tries, key=lambda r: r.fun)
    probs = Statevector(qaoa(res.x)).probabilities_dict()
    p_best = sum(pr for bits, pr in probs.items() if cut(bits) == best)
    print(f"QAOA p={p}: mean cut {-res.fun:.2f} of {best} "
          f"(ratio {-res.fun / best:.3f}), P(best) = {p_best:.3f}")


# --- The simplest classical heuristic: local search ------------------------
def local_search(rng) -> tuple[int, int]:
    bits = list(rng.choice(["0", "1"], N))
    evals = 0
    improved = True
    while improved:
        improved = False
        for v in range(N):
            cand = bits.copy()
            cand[-1 - v] = "1" if cand[-1 - v] == "0" else "0"
            evals += 1
            if cut("".join(cand)) > cut("".join(bits)):
                bits, improved = cand, True
    return cut("".join(bits)), evals


rng = np.random.default_rng(13)
runs = [local_search(rng) for _ in range(20)]
print(f"\nlocal search, 20 random starts: best {max(r[0] for r in runs)}, "
      f"found the optimum in {sum(r[0] == best for r in runs)} of 20, "
      f"on average {np.mean([r[1] for r in runs]):.0f} flips checked")
