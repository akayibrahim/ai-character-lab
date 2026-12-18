// Usage: swift faces.swift img1 img2 ...  -> one line per image: path<TAB>W<TAB>H<TAB>x,y,w,h (pixels, top-left origin; largest face)
import Foundation
import Vision
import AppKit
for path in CommandLine.arguments.dropFirst() {
    guard let img = NSImage(contentsOfFile: path),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { print("\(path)\tERR"); continue }
    let W = cg.width, H = cg.height
    let req = VNDetectFaceRectanglesRequest()
    try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
    let faces = (req.results ?? []).sorted { $0.boundingBox.width > $1.boundingBox.width }
    if let f = faces.first {
        let b = f.boundingBox
        let x = Int(b.minX * Double(W)), w = Int(b.width * Double(W)), h = Int(b.height * Double(H))
        let y = Int((1 - b.maxY) * Double(H))
        print("\(path)\t\(W)\t\(H)\t\(x),\(y),\(w),\(h)\t\(faces.count)")
    } else { print("\(path)\t\(W)\t\(H)\tNONE\t0") }
}
