// Chapter 21. Testing the simulator on familiar circuits.
import Foundation
import QSim

var rng = SplitMix64(seed: 21)

func show(_ title: String, _ counts: [String: Int]) {
    let sorted = counts.sorted { ($0.value, $1.key) > ($1.value, $0.key) }.map { "\($0.key): \($0.value)" }
    print(title, sorted.joined(separator: ", "))
}

// 1. Two H in a row: the paths to 1 cancel each other out
var twoH = QuantumState(qubits: 1)
twoH.h(0)
print("after one H: ", twoH.amplitudes)
twoH.h(0)
print("after two H: ", twoH.amplitudes)

// 2. Bell pair
var bell = QuantumState(qubits: 2)
bell.h(0)
bell.cx(0, 1)
print("\nBell pair, amplitudes:", bell.amplitudes)
show("Bell pair, 1000 shots:", bell.sample(shots: 1000, using: &rng))

// 3. Mid-circuit measurement: learn one qubit and you know the other
var agree = 0
for _ in 0..<1000 {
    var pair = QuantumState(qubits: 2)
    pair.h(0)
    pair.cx(0, 1)
    let a = pair.measure(0, using: &rng)
    let b = pair.measure(1, using: &rng)
    if a == b { agree += 1 }
}
print("the pair's qubits agreed in \(agree) cases out of 1000")

// 4. GHZ on five qubits
var ghz = QuantumState(qubits: 5)
ghz.h(0)
for q in 0..<4 { ghz.cx(q, q + 1) }
show("\nGHZ-5:", ghz.sample(shots: 1000, using: &rng))

// 5. Grover on three qubits: looking for 101
func grover(iterations: Int) -> QuantumState {
    var s = QuantumState(qubits: 3)
    for q in 0..<3 { s.h(q) }
    for _ in 0..<iterations {
        s.x(1); s.ccz(0, 1, 2); s.x(1)                       // oracle: a minus on 101
        for q in 0..<3 { s.h(q); s.x(q) }                    // diffuser:
        s.ccz(0, 1, 2)                                       // reflection
        for q in 0..<3 { s.x(q); s.h(q) }                    // about the mean
    }
    return s
}
for k in 0...3 {
    let p = grover(iterations: k).probabilities[0b101]
    print("Grover, iterations: \(k), P(101) = \(String(format: "%.3f", p))")
}
show("Grover, 2 iterations, 1000 shots:", grover(iterations: 2).sample(shots: 1000, using: &rng))

// 6. How much a laptop can take: a layer of H on n qubits
print("")
for n in [10, 16, 20, 24] {
    var big = QuantumState(qubits: n)
    let start = Date()
    for q in 0..<n { big.h(q) }
    let ms = Date().timeIntervalSince(start) * 1000
    let kb = Double(16 << n) / 1024
    let size = kb < 1024 ? "\(Int(kb)) KiB" : "\(Int(kb / 1024)) MiB"
    print("n = \(n): \(1 << n) amplitudes, \(size), H layer in \(String(format: "%.1f", ms)) ms")
}
