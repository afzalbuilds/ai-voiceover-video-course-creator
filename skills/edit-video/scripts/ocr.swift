// ocr <list.txt>: reads every picture named in the list with Apple's text recognition, on this Mac only.
// One JSON line per picture: {"file", "rows": [[[word, left, top, width, height], ...], ...]}, places in parts of the picture.
import AppKit
import Foundation
import Vision

for path in try! String(contentsOfFile: CommandLine.arguments[1], encoding: .utf8).split(separator: "\n").map(String.init) {
  autoreleasepool {
    guard let image = NSImage(contentsOfFile: path), let cg = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else { return }     // no line for what cannot be read
    var rows: [[[Any]]] = []
    do {
      let ask = VNRecognizeTextRequest(); ask.recognitionLevel = .accurate; ask.usesLanguageCorrection = false; ask.minimumTextHeight = 0.007
      guard (try? VNImageRequestHandler(cgImage: cg).perform([ask])) != nil else { return }
      for line in ask.results ?? [] {
        guard let best = line.topCandidates(1).first else { continue }; let text = best.string; var words: [[Any]] = []
        var from = text.startIndex
        while from < text.endIndex {
          while from < text.endIndex, text[from] == " " { from = text.index(after: from) }; if from == text.endIndex { break }
          var to = from; while to < text.endIndex, text[to] != " " { to = text.index(after: to) }
          let b = ((try? best.boundingBox(for: from..<to)) ?? nil)?.boundingBox ?? line.boundingBox
          words.append([String(text[from..<to]), b.minX, 1 - b.maxY, b.width, b.height]); from = to
        }
        rows.append(words)
      }
    }
    print(String(data: try! JSONSerialization.data(withJSONObject: ["file": path, "rows": rows]), encoding: .utf8)!)
  }
}
