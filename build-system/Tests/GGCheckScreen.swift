import Foundation
import Vision
import ImageIO

// A live PID or a white window is not evidence that the auth UI rendered.
for file in CommandLine.arguments.dropFirst() {
    let url = URL(fileURLWithPath: file)
    guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
          let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
        fatalError("Missing or unreadable screenshot")
    }
    let text = VNRecognizeTextRequest()
    text.recognitionLevel = .accurate
    text.recognitionLanguages = ["en-US"]
    try VNImageRequestHandler(cgImage: image, options: [:]).perform([text])
    let words = (text.results ?? []).compactMap { $0.topCandidates(1).first?.string.lowercased() }
    let recognized = words.joined(separator: " ")
    let expected: [String]
    switch url.lastPathComponent {
    case "storage-error.png":
        expected = ["ghostgram", "storage"]
    case "setup.png":
        expected = ["telegram api", "cancel", "save"]
    default:
        expected = ["ghostgram", "start messaging"]
    }
    let missing = expected.filter { !recognized.contains($0) }
    print("\(url.lastPathComponent) \(image.width)x\(image.height) missing labels: \(missing)")
    if !missing.isEmpty {
        exit(1)
    }
}
