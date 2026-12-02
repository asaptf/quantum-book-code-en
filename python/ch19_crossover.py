"""Chapter 19. When a quantum speedup pays off.

A model in the spirit of Babbush et al. (PRX Quantum, 2021), with very rough numbers:
  - the classical algorithm needs S steps, each taking 1 ns on one core;
  - the quantum one needs S^(1/d) steps (d = 2 is a quadratic speedup, as in Grover),
    but each error-corrected step takes 1 ms;
  - the classical side parallelizes perfectly over P cores, the quantum computer is alone.
We look for the break-even point: S · 1 ns / P = S^(1/d) · 1 ms.
All three numbers are assumptions of this example, not properties of specific machines.
"""
CLASSICAL_STEP = 1e-9          # s
QUANTUM_STEP = 1e-3            # s
YEAR = 365 * 24 * 3600


def human(seconds: float) -> str:
    for unit, size in [("years", YEAR), ("days", 86400), ("h", 3600), ("min", 60), ("s", 1)]:
        if seconds >= size:
            return f"{seconds / size:,.1f} {unit}"
    return f"{seconds * 1000:.1f} ms"


print(f"{'speedup':<18}{'cores':>10}        time to break-even")
for cores in (1, 10_000):
    for d in (2, 3, 4):
        slowdown = QUANTUM_STEP / (CLASSICAL_STEP / cores)
        steps = slowdown ** (d / (d - 1))          # solving S^(1 − 1/d) = slowdown
        t = steps * CLASSICAL_STEP / cores
        name = {2: "quadratic", 3: "cubic", 4: "quartic"}[d]
        print(f"{name:<18}{cores:>10,}        {human(t)}")
