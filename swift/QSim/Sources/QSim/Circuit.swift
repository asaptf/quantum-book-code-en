// Chapter 22. A circuit as a list of operations: run it on our simulator
// or export it to OpenQASM 3 for a real IBM processor.
// The operation set is native to IBM Heron processors: rz, sx, x, cz and measurement.
// A simplification: measurements only at the end of the circuit, and qubit k is always measured into bit k.

import Foundation

public extension Gate {
    /// √X — "half" of an X gate
    static let sx = Gate("sx", Complex(0.5, 0.5), Complex(0.5, -0.5), Complex(0.5, -0.5), Complex(0.5, 0.5))

    /// Rotation about the Z axis: diag(e^{−iθ/2}, e^{iθ/2})
    static func rz(_ theta: Double) -> Gate {
        Gate("rz(\(theta))", .phase(-theta / 2), .zero, .zero, .phase(theta / 2))
    }
}

public enum Op: Sendable {
    case rz(Double, Int)
    case sx(Int)
    case x(Int)
    case cz(Int, Int)
    case measure(qubit: Int, bit: Int)
}

public struct Circuit: Sendable {
    public let qubits: Int
    public private(set) var ops: [Op] = []

    public init(qubits: Int) { self.qubits = qubits }

    private func check(_ qs: Int...) {
        precondition(qs.allSatisfy { (0..<qubits).contains($0) }, "no such qubit")
        precondition(measurements.isEmpty, "gates after measurement are not supported")
    }
    public mutating func rz(_ theta: Double, _ q: Int) { check(q); ops.append(.rz(theta, q)) }
    public mutating func sx(_ q: Int) { check(q); ops.append(.sx(q)) }
    public mutating func x(_ q: Int) { check(q); ops.append(.x(q)) }
    public mutating func cz(_ a: Int, _ b: Int) {
        check(a, b); precondition(a != b, "CZ needs two different qubits"); ops.append(.cz(a, b))
    }
    public mutating func measure(_ q: Int, _ bit: Int) {
        precondition(q == bit && (0..<qubits).contains(q), "in this circuit qubit k is measured into bit k")
        precondition(!measurements.contains { $0.qubit == q }, "qubit \(q) is already measured")
        ops.append(.measure(qubit: q, bit: bit))
    }

    /// H from native gates: rz(π/2) · sx · rz(π/2) (up to a global phase)
    public mutating func h(_ q: Int) {
        rz(.pi / 2, q); sx(q); rz(.pi / 2, q)
    }

    /// CNOT = H on the target, CZ, H on the target
    public mutating func cx(_ control: Int, _ target: Int) {
        h(target); cz(control, target); h(target)
    }

    public var measurements: [(qubit: Int, bit: Int)] {
        ops.compactMap { if case let .measure(q, b) = $0 { (q, b) } else { nil } }
    }

    /// Run the circuit on the simulator. Measurements sit at the end and bit k = qubit k,
    /// so there's no need to execute them: sample() reads all the qubits itself
    public func simulate() -> QuantumState {
        var s = QuantumState(qubits: qubits)
        for op in ops {
            switch op {
            case let .rz(theta, q): s.apply(.rz(theta), to: q)
            case let .sx(q): s.apply(.sx, to: q)
            case let .x(q): s.apply(.x, to: q)
            case let .cz(a, b): s.cz(a, b)
            case .measure: break
            }
        }
        return s
    }

    /// OpenQASM 3 for a processor: logical qubit k lands on physical qubit layout[k]
    public func qasm(layout: [Int]) -> String {
        precondition(layout.count == qubits && Set(layout).count == qubits, "bad layout")
        let bits = (measurements.map(\.bit).max() ?? -1) + 1
        var lines = ["OPENQASM 3.0;", "include \"stdgates.inc\";", "bit[\(bits)] c;"]
        for op in ops {
            switch op {
            case let .rz(theta, q): lines.append("rz(\(theta)) $\(layout[q]);")
            case let .sx(q): lines.append("sx $\(layout[q]);")
            case let .x(q): lines.append("x $\(layout[q]);")
            case let .cz(a, b): lines.append("cz $\(layout[a]), $\(layout[b]);")
            case let .measure(q, b): lines.append("c[\(b)] = measure $\(layout[q]);")
            }
        }
        return lines.joined(separator: "\n")
    }
}
