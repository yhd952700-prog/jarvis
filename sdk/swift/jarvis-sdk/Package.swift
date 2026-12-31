// swift-tools-version: 5.9
// The swift-tools-version declares the minimum version of Swift required to build this package.

import PackageDescription

let package = Package(
    name: "JarvisSDK",
    platforms: [
        .iOS(.v15),
        .macOS(.v12),
        .tvOS(.v15),
        .watchOS(.v8),
        .visionOS(.v1)
    ],
    products: [
        // The main Jarvis AI OS SDK library.
        .library(
            name: "JarvisSDK",
            targets: ["JarvisSDK"]
        )
    ],
    dependencies: [
        // No external dependencies — the SDK is built entirely on
        // Foundation / FoundationNetworking for maximum portability.
    ],
    targets: [
        .target(
            name: "JarvisSDK",
            dependencies: [],
            path: "Sources/JarvisSDK"
        ),
        .testTarget(
            name: "JarvisSDKTests",
            dependencies: ["JarvisSDK"],
            path: "Tests/JarvisSDKTests"
        )
    ],
    swiftLanguageVersions: [.v5]
)
