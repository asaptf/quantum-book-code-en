<p align="center"><img src="images/cover.png" width="280" alt="Cover of Not Faster, Just Different"></p>

<h1 align="center">Not Faster, Just Different</h1>

<p align="center"><b>Code for the book</b> by Andrey Sapunov</p>

<p align="center">
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-0A7860" alt="MIT license"></a>
<img src="https://img.shields.io/badge/python-3.11%2B-3F39B5" alt="Python 3.11+">
<img src="https://img.shields.io/badge/qiskit-2.6-3F39B5" alt="Qiskit 2.6">
<img src="https://img.shields.io/badge/swift-6.0%2B-C9A23A" alt="Swift 6.0+">
</p>

<p align="center"><a href="https://github.com/asaptf/quantum-book-code-ru">Русский</a> · <b>English</b> · <a href="https://github.com/asaptf/quantum-book-code-es">Español</a></p>

<p align="center"><a href="https://www.amazon.com/dp/B0HTKGCNWL"><b>Get the book on Amazon</b></a></p>

<p align="center"><b>Browser simulator:</b> <a href="https://asaptf.github.io/quantum-visual-sim/?lang=en">quantum circuits, amplitudes and interference</a> · <a href="https://github.com/asaptf/quantum-visual-sim">source code</a></p>

Examples from "Not Faster, Just Different: How Quantum Computers Really Work, and When You
(Don't) Need One". The book is for programmers who want to work it out for themselves: how
a machine that stores a vector of complex numbers and multiplies it by matrices actually
operates, why it does not "try every option at once", and which problems it helps with and
which it doesn't. No physics degree and no mysticism: the Python and Qiskit code runs on a
laptop first and then on a real IBM quantum processor. The last chapters build a quantum
simulator in Swift from scratch.

This is the code for the English edition, [available on Amazon](https://www.amazon.com/dp/B0HTKGCNWL).
Comments and program output are in English.

> A quantum computer isn't a faster computer, it's a different one. It wins only where the
> problem has structure that lets the paths to wrong answers cancel each other out. Such
> problems are few, and the book shows honestly which ones.

Every example has been run: on a simulator, and Chapters 16 and 22 on a real IBM processor
as well. Appendix C of the book covers installation in detail.

If you'd rather not install Python yet, you can step through the examples from Chapters 1
and 5–10 in the [browser simulator](https://asaptf.github.io/quantum-visual-sim/?lang=en): every amplitude is drawn as an arrow, so
you can watch the paths cancel. Its code is open too: [quantum-visual-sim](https://github.com/asaptf/quantum-visual-sim).

## Quick start: Python

You need Python 3.11 or newer.

```bash
cd python
python3 -m venv .venv
source .venv/bin/activate          # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
python ch00_hello_bell.py
```

One script per chapter: `ch09_grover.py` goes with Chapter 9, and so on. The versions pinned
in `requirements.txt` are the ones every example was checked on (December 2026).

Everything runs locally on a simulator and sends nothing to the cloud. The one exception is
`ch16_real_hardware.py --hardware`: with that flag a job goes to an IBM processor, and you
need an IBM Quantum account. Without the flag the script shows my own hardware results from
`python/data/ch16_hardware.json`.

## Quick start: Swift

Chapters 21 and 22: a quantum simulator from scratch and a client for the IBM Quantum REST
API. You need Swift 6.0 or newer; there are no dependencies.

```bash
cd swift/QSim
swift run -c release Demo            # the simulator from Chapter 21
swift run -c release IBM --dry-run   # the IBM client from Chapter 22, without submitting a job
```

The IBM client reads `IQP_API_TOKEN` and `IQP_INSTANCE_CRN` from the environment. Keep the
key there and out of the code: whoever has it spends your processor minutes.

## Chapter map

<p align="center"><img src="images/openers.png" alt="Chapter illustrations from the book"></p>

| Chapter | File |
|---|---|
| Introduction. Why a Programmer Needs a Quantum Computer | [`python/ch00_hello_bell.py`](python/ch00_hello_bell.py) |
| 1. Not Faster, Just Different | [`python/ch01_coin_vs_qubit.py`](python/ch01_coin_vs_qubit.py) |
| 3. Quantum Physics Without the Pain | [`python/ch03_peek.py`](python/ch03_peek.py) |
| 4. Bit, Probabilistic Bit, Qubit | [`python/ch04_qubit.py`](python/ch04_qubit.py) |
| 5. Gates as Rotations | [`python/ch05_gates.py`](python/ch05_gates.py) |
| 6. Many Qubits and Entanglement | [`python/ch06_entanglement.py`](python/ch06_entanglement.py) |
| 7. The Main Trick: Interference | [`python/ch07_interference.py`](python/ch07_interference.py) |
| 8. First Algorithms and Oracles | [`python/ch08_first_algorithms.py`](python/ch08_first_algorithms.py) |
| 9. Grover: Finding the Needle | [`python/ch09_grover.py`](python/ch09_grover.py) |
| 10. The Quantum Fourier Transform | [`python/ch10_qft.py`](python/ch10_qft.py) |
| 11. Shor's Algorithm and the Fate of RSA | [`python/ch11_shor.py`](python/ch11_shor.py) |
| 12. Simulating Nature | [`python/ch12_vqe.py`](python/ch12_vqe.py) |
| 13. Optimization: QAOA and Quantum Annealing | [`python/ch13_qaoa.py`](python/ch13_qaoa.py) |
| 14. What Qubits Are Made Of | [`python/ch14_backend.py`](python/ch14_backend.py) |
| 15. Noise, Decoherence and Error Correction | [`python/ch15_repetition.py`](python/ch15_repetition.py) |
| 16. Running on a Real Quantum Computer | [`python/ch16_real_hardware.py`](python/ch16_real_hardware.py) |
| 17. AI on Quantum Computers | [`python/ch17_qml.py`](python/ch17_qml.py) |
| 19. The Applicability Map | [`python/ch19_crossover.py`](python/ch19_crossover.py) |
| 21. Writing a Quantum Simulator in Swift | [`swift/QSim/Sources/QSim/QSim.swift`](swift/QSim/Sources/QSim/QSim.swift), [`Sources/Demo`](swift/QSim/Sources/Demo) |
| 22. Swift and Real Hardware | [`swift/QSim/Sources/QSim/Circuit.swift`](swift/QSim/Sources/QSim/Circuit.swift), [`Sources/IBM`](swift/QSim/Sources/IBM), [`python/data/ch22_swift_ibm.json`](python/data/ch22_swift_ibm.json) |

## License

The code is released under the [MIT](LICENSE) license: use it in your own projects, change
it and share it, as long as you keep the copyright line. The license covers the code only;
the text of the book and its illustrations are not included.
