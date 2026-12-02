// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "QSim",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "QSim"),
        .executableTarget(name: "Demo", dependencies: ["QSim"]),
        .executableTarget(name: "IBM", dependencies: ["QSim"]),
    ]
)
