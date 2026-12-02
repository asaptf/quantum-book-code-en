// Chapter 22. Sending a Bell pair to an IBM processor through the REST API — no Python, no Qiskit.
//
// Two environment variables are required:
//   IQP_API_TOKEN     — IBM Cloud API key
//   IQP_INSTANCE_CRN  — the CRN of your IBM Quantum instance
// Usage: swift run -c release IBM [--dry-run | --job ID]
//   --dry-run  authenticates, picks a pair, simulates the circuit and prints the QASM, but submits nothing
//   --job ID   submits nothing, just fetches the result of a job that already ran

import Foundation
import QSim

// Parse the arguments before any network requests
let args = CommandLine.arguments
let dryRun = args.contains("--dry-run")
var existingJob: String?
if let i = args.firstIndex(of: "--job") {
    guard i + 1 < args.count, !args[i + 1].hasPrefix("--") else {
        print("--job needs a job ID after it"); exit(1)
    }
    existingJob = args[i + 1]
}
// A typo like --dryrun must not silently submit the job to real hardware
var rest = Array(args.dropFirst())
if let i = rest.firstIndex(of: "--job") { rest.removeSubrange(i...i + 1) }
if let unknown = rest.first(where: { $0 != "--dry-run" }) {
    print("unknown argument: \(unknown)\nUsage: swift run -c release IBM [--dry-run | --job ID]"); exit(1)
}

let env = ProcessInfo.processInfo.environment
guard let apiKey = env["IQP_API_TOKEN"], let crn = env["IQP_INSTANCE_CRN"] else {
    print("Set IQP_API_TOKEN and IQP_INSTANCE_CRN (see Appendix C)")
    exit(1)
}

let base = URL(string: "https://quantum.cloud.ibm.com/api/v1")!   // the default region
let apiVersion = "2026-04-15"

// MARK: - HTTP

struct HTTPError: Error, CustomStringConvertible {
    let status: Int, body: String
    var description: String { "HTTP \(status): \(body.prefix(300))" }
}

func send(_ request: URLRequest) async throws -> (Data, Int) {
    let (data, response) = try await URLSession.shared.data(for: request)
    let status = (response as! HTTPURLResponse).statusCode
    guard (200..<300).contains(status) else {
        throw HTTPError(status: status, body: String(decoding: data, as: UTF8.self))
    }
    return (data, status)
}

/// Step 1. Exchange the API key for a temporary token (lives about an hour)
func bearerToken(apiKey: String) async throws -> String {
    var r = URLRequest(url: URL(string: "https://iam.cloud.ibm.com/identity/token")!)
    r.httpMethod = "POST"
    r.setValue("application/x-www-form-urlencoded", forHTTPHeaderField: "Content-Type")
    var form = URLComponents()
    form.queryItems = [
        URLQueryItem(name: "grant_type", value: "urn:ibm:params:oauth:grant-type:apikey"),
        URLQueryItem(name: "apikey", value: apiKey),
    ]
    r.httpBody = form.percentEncodedQuery!.data(using: .utf8)
    struct Token: Decodable { let access_token: String }
    return try JSONDecoder().decode(Token.self, from: try await send(r).0).access_token
}

/// The token lives about an hour: if the queue takes longer, it has to be refreshed
actor TokenStore {
    private let apiKey: String
    private var token = "", issued = Date.distantPast
    init(apiKey: String) { self.apiKey = apiKey }
    func current() async throws -> String {
        if Date().timeIntervalSince(issued) > 50 * 60 {
            token = try await bearerToken(apiKey: apiKey)
            issued = Date()
        }
        return token
    }
}
let tokens = TokenStore(apiKey: apiKey)

/// A request to the quantum platform API with all the required headers
func api(_ path: String, method: String = "GET", json: Any? = nil) async throws -> (Data, Int) {
    var r = URLRequest(url: base.appending(path: path))
    r.httpMethod = method
    r.setValue("Bearer \(try await tokens.current())", forHTTPHeaderField: "Authorization")
    r.setValue(crn, forHTTPHeaderField: "Service-CRN")
    r.setValue(apiVersion, forHTTPHeaderField: "IBM-API-Version")
    r.setValue("application/json", forHTTPHeaderField: "Accept")
    if let json {
        r.setValue("application/json", forHTTPHeaderField: "Content-Type")
        r.httpBody = try JSONSerialization.data(withJSONObject: json)
    }
    return try await send(r)
}

func object(_ data: Data) throws -> [String: Any] {
    try JSONSerialization.jsonObject(with: data) as! [String: Any]
}

/// Steps 2–4: pick a processor and a pair, build the circuit, submit. Returns the job id.
func submitBell() async throws -> String {
    // MARK: - Step 2. Pick a processor and a pair of connected qubits

    let devices = try object(try await api("backends").0)["devices"] as! [[String: Any]]
    let online = devices.filter { ($0["status"] as? [String: Any])?["name"] as? String == "online" }
    guard let backend = online.min(by: { ($0["queue_length"] as? Int ?? .max) < ($1["queue_length"] as? Int ?? .max) }) else {
        print("no processor is online right now"); exit(1)
    }
    let name = backend["name"] as! String
    print("processor: \(name), jobs in the queue: \(backend["queue_length"] ?? "?")")

    // From the processor's properties we take the pair least likely to go wrong:
    // counting both the CZ itself and the measurement of both qubits
    let props = try object(try await api("backends/\(name)/properties").0)

    func value(_ params: [[String: Any]], _ key: String) -> Double? {
        params.first { $0["name"] as? String == key }?["value"] as? Double
    }
    let readout = (props["qubits"] as! [[[String: Any]]]).map { value($0, "readout_error") ?? 1 }

    var best: (pair: [Int], cz: Double, total: Double) = ([], 1, 1)
    for gate in props["gates"] as! [[String: Any]] where gate["gate"] as? String == "cz" {
        let pair = gate["qubits"] as! [Int]
        guard let cz = value(gate["parameters"] as? [[String: Any]] ?? [], "gate_error") else { continue }
        let total = 1 - (1 - cz) * (1 - readout[pair[0]]) * (1 - readout[pair[1]])
        if total < best.total { best = (pair, cz, total) }
    }
    guard best.pair.count == 2 else { print("no CZ pair found in the calibration data"); exit(1) }
    func pct(_ x: Double) -> String { String(format: "%.2f%%", x * 100) }
    print("physical qubits: \(best.pair), CZ error \(pct(best.cz)),",
          "readout errors \(pct(readout[best.pair[0]])) and \(pct(readout[best.pair[1]]))")

    // MARK: - Step 3. The circuit: a Bell pair from native gates

    var bell = Circuit(qubits: 2)
    bell.h(0)
    bell.cx(0, 1)
    bell.measure(0, 0)
    bell.measure(1, 1)

    var rng = SplitMix64(seed: 22)
    print("our simulator:", bell.simulate().sample(shots: 1000, using: &rng).sorted { $0.key < $1.key })

    let qasm = bell.qasm(layout: best.pair)
    print("\n\(qasm)\n")

    if dryRun {
        print("--dry-run: not submitting the job")
        exit(0)
    }

    // MARK: - Step 4. Submit the job

    let shots = 1000
    let body: [String: Any] = [
        "program_id": "sampler",
        "backend": name,
        "params": ["pubs": [[qasm]], "shots": shots, "version": 2],
    ]
    let id = try object(try await api("jobs", method: "POST", json: body).0)["id"] as! String
    print("job \(id) submitted")
    return id
}

// With --job ID we take a job that already ran and don't submit anything again
let jobID: String
if let existingJob {
    jobID = existingJob
    let info = try object(try await api("jobs/\(jobID)").0)
    print("fetching finished job \(jobID) on \(info["backend"] ?? "?")")
} else {
    jobID = try await submitBell()
}

// MARK: - Step 5. Wait

var status = ""
repeat {
    try await Task.sleep(for: .seconds(3))
    status = try object(try await api("jobs/\(jobID)").0)["status"] as? String ?? "?"
    print("  status: \(status)")
} while ["Queued", "Running"].contains(status)
guard status == "Completed" else { print("the job did not complete"); exit(1) }

// MARK: - Step 6. Fetch and parse the result

/// Unpack an array of booleans: base64 → (zlib) → bits (lowest bit of each byte first)
func unpackBools(_ b64: String, count: Int) throws -> [Bool] {
    guard var packed = Data(base64Encoded: b64) else { throw HTTPError(status: 0, body: "not base64") }
    // zlib header: the first byte is 0x78 and the first two bytes together are divisible by 31
    if packed.count > 6, packed[0] == 0x78, (Int(packed[0]) << 8 | Int(packed[1])) % 31 == 0 {
        packed = packed.subdata(in: 2..<(packed.count - 4))      // strip the header and the checksum,
        packed = try (packed as NSData).decompressed(using: .zlib) as Data   // what's left is raw deflate
    }
    guard packed.count * 8 >= count else { throw HTTPError(status: 0, body: "not enough data in the tensor") }
    return (0..<count).map { i in packed[i / 8] >> (i % 8) & 1 == 1 }
}

/// The sampler program's format: each shot is a hexadecimal number, bit k = c[k]
func countHex(_ reg: [String: Any], bits: Int) -> [String: Int] {
    var counts: [String: Int] = [:]
    for hex in reg["samples"] as? [String] ?? [] {
        let s = String(Int(hex.dropFirst(2), radix: 16) ?? 0, radix: 2)
        counts[String(repeating: "0", count: max(0, bits - s.count)) + s, default: 0] += 1
    }
    return counts
}

/// The executor format (how jobs from Python respond): a packed array [shots × bits]
func countTensor(_ tensor: [String: Any]) throws -> [String: Int] {
    guard let shape = tensor["shape"] as? [Int], shape.count == 2, let data = tensor["data"] as? String
    else { throw HTTPError(status: 0, body: "unexpected tensor shape") }
    let flat = try unpackBools(data, count: shape[0] * shape[1])
    var counts: [String: Int] = [:]
    for shot in 0..<shape[0] {
        let row = flat[(shot * shape[1])..<((shot + 1) * shape[1])]
        counts[row.reversed().map { $0 ? "1" : "0" }.joined(), default: 0] += 1  // bit 0 on the right
    }
    return counts
}

func show(_ counts: [String: Int]) -> String {
    counts.sorted { $0.key < $1.key }.map { "\($0.key): \($0.value)" }.joined(separator: "   ")
}

let results = try object(try await api("jobs/\(jobID)/results").0)
print()
// A job can hold several circuits and registers with any names: print them all
if let pubs = results["results"] as? [[String: Any]] {
    for (i, pub) in pubs.enumerated() {
        for (regName, value) in pub["data"] as? [String: Any] ?? [:] {
            guard let reg = value as? [String: Any] else { continue }
            let bits = reg["num_bits"] as? Int ?? 2
            print("real processor, circuit \(i), register \(regName):", show(countHex(reg, bits: bits)))
        }
    }
} else if let items = results["data"] as? [[String: Any]] {
    for (i, item) in items.enumerated() {
        for (regName, value) in item["results"] as? [String: Any] ?? [:] {
            guard let tensor = value as? [String: Any] else { continue }
            print("real processor, circuit \(i), register \(regName):", show(try countTensor(tensor)))
        }
    }
} else {
    print("unknown response format:", String(describing: results).prefix(300))
}

let metrics = try object(try await api("jobs/\(jobID)/metrics").0)
if let usage = metrics["usage"] as? [String: Any] {
    print("processor time charged: \(usage["qpu_charge_time_seconds"] ?? "?") s")
}
