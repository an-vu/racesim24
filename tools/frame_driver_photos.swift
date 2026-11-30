// Frames the drivers' photos alike, like a set of trading cards: each photo is cropped head and
// shoulders around the face Apple's Vision finds in it, the face the same width and at the same
// height in every frame, and laid on one backdrop (a photo cut out on transparency shows it; a
// photo with its own background covers it). Written as square JPEGs, named as the files came in.
//
//   swiftc -O tools/frame_driver_photos.swift -o "$TMPDIR/frame_driver_photos"
//   "$TMPDIR/frame_driver_photos" <in dir> <out dir> [size, default 480] [--lift]
//
// The input files are named for the driver as the app wants them (max-verstappen.png); see
// tools/fetch_driver_photos.py. --lift first cuts the subject out of its background, the way
// Photos lifts a subject (Vision's foreground mask), for a still or a poster that isn't cut out
// already. With no human face (a car, some drawn faces) the subject's outline is framed instead.
import AppKit
import CoreImage
import Vision

let args = CommandLine.arguments.filter { $0 != "--lift" }
let lift = CommandLine.arguments.contains("--lift")
guard args.count >= 3 else { print("usage: frame_driver_photos <in dir> <out dir> [size] [--lift]"); exit(1) }
let inDir = URL(fileURLWithPath: args[1]), outDir = URL(fileURLWithPath: args[2])
let side = args.count > 3 ? Int(args[3]) ?? 480 : 480

// The subject on its own, its background made transparent. With a face (its middle at `point`,
// from the top left, 0 to 1): the person whose face it is, from Vision's people; else every
// subject Vision's foreground finds (a car, a drawing)
func lifted(_ cg: CGImage, at point: CGPoint?) -> CGImage? {
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    let people = VNGeneratePersonInstanceMaskRequest()
    let things = VNGenerateForegroundInstanceMaskRequest()
    try? handler.perform([point != nil ? people : things])
    let observation = point != nil ? people.results?.first : things.results?.first
    guard let result = observation, !result.allInstances.isEmpty else { return nil }
    var chosen = result.allInstances
    if let point = point {
        // the label map gives each pixel's instance (0: background)
        let labels = result.instanceMask
        CVPixelBufferLockBaseAddress(labels, .readOnly)
        let lw = CVPixelBufferGetWidth(labels), lh = CVPixelBufferGetHeight(labels)
        let row = CVPixelBufferGetBytesPerRow(labels)
        let base = CVPixelBufferGetBaseAddress(labels)!.assumingMemoryBound(to: UInt8.self)
        let x = min(lw - 1, max(0, Int(point.x * Double(lw)))), y = min(lh - 1, max(0, Int(point.y * Double(lh))))
        let label = Int(base[y * row + x])
        CVPixelBufferUnlockBaseAddress(labels, .readOnly)
        if label > 0 { chosen = IndexSet(integer: label) }
    }
    guard let buffer = try? result.generateMaskedImage(ofInstances: chosen, from: handler, croppedToInstancesExtent: false) else { return nil }
    let image = CIImage(cvPixelBuffer: buffer)
    return CIContext().createCGImage(image, from: image.extent)
}

// The box (from the top left, in pixels) around everything that isn't transparent
func inkBox(_ cg: CGImage) -> CGRect {
    let w = cg.width, h = cg.height
    var pixels = [UInt8](repeating: 0, count: w * h * 4)
    let ctx = CGContext(data: &pixels, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                        space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    ctx.draw(cg, in: CGRect(x: 0, y: 0, width: w, height: h))
    var minX = w, minY = h, maxX = -1, maxY = -1
    for y in 0..<h { for x in 0..<w where pixels[(y * w + x) * 4 + 3] > 24 {
        minX = min(minX, x); maxX = max(maxX, x); minY = min(minY, y); maxY = max(maxY, y)
    } }
    return maxX < 0 ? CGRect(x: 0, y: 0, width: w, height: h) : CGRect(x: minX, y: minY, width: maxX - minX + 1, height: maxY - minY + 1)
}

// Where the face sits in every frame: its width as a share of the frame, and its middle's
// height from the top (the eyes land about 40% down, the top of the head about 12%)
let FACE_WIDTH = 0.40
let FACE_MIDDLE = 0.43

try? FileManager.default.createDirectory(at: outDir, withIntermediateDirectories: true)
let files = (try? FileManager.default.contentsOfDirectory(at: inDir, includingPropertiesForKeys: nil)) ?? []
let space = CGColorSpace(name: CGColorSpace.sRGB)!

for file in files.sorted(by: { $0.lastPathComponent < $1.lastPathComponent })
    where ["png", "jpg", "jpeg", "webp"].contains(file.pathExtension.lowercased()) {
    guard let image = NSImage(contentsOf: file),
          let original = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        print("SKIP (can't read): \(file.lastPathComponent)"); continue
    }
    let request = VNDetectFaceRectanglesRequest()
    try? VNImageRequestHandler(cgImage: original, options: [:]).perform([request])
    let found = (request.results ?? []).max(by: { $0.boundingBox.width < $1.boundingBox.width })
    var cut = lift ? lifted(original, at: found.map { CGPoint(x: $0.boundingBox.midX, y: 1 - $0.boundingBox.midY) }) : nil
    if let image = cut, inkBox(image).size == CGSize(width: image.width, height: image.height) { cut = nil }   // nothing was cut away
    let cg = cut ?? original
    let w = Double(cg.width), h = Double(cg.height)
    var scale: Double, originX: Double, originY: Double, measure: String
    if let face = found {
        // the face box in pixels, from the top left
        let box = face.boundingBox
        let faceW = box.width * w, faceMidX = box.midX * w, faceMidY = (1 - box.midY) * h
        scale = Double(side) * FACE_WIDTH / faceW              // image pixels to frame pixels
        originX = Double(side) / 2 - faceMidX * scale
        originY = Double(side) * FACE_MIDDLE - faceMidY * scale
        measure = "face \(Int(faceW)) px wide"
    } else {
        // no face: the subject's outline, a wide one (a car) across the frame, a tall one from its top
        let ink = inkBox(cg)
        if ink.width >= ink.height {
            scale = Double(side) * 0.9 / ink.width
            originX = Double(side) * 0.05 - ink.minX * scale
            originY = Double(side) / 2 - ink.midY * scale
        } else {
            scale = Double(side) * 0.72 / ink.width
            originX = Double(side) / 2 - ink.midX * scale
            originY = Double(side) * 0.08 - ink.minY * scale
        }
        measure = "no face, framed by its outline"
    }
    // a photo with its own background fills the frame, so its edges never show (the face then a little bigger)
    let opaque = cut == nil && inkBox(cg).size == CGSize(width: cg.width, height: cg.height)
    if opaque && (originX > 0 || originY > 0 || originX + w * scale < Double(side) || originY + h * scale < Double(side)) {
        let anchorX = (Double(side) / 2 - originX) / scale, anchorY = (Double(side) * FACE_MIDDLE - originY) / scale
        scale = max(scale, Double(side) / w, Double(side) / h)
        originX = min(0, max(Double(side) - w * scale, Double(side) / 2 - anchorX * scale))
        originY = min(0, max(Double(side) - h * scale, Double(side) * FACE_MIDDLE - anchorY * scale))
        measure += ", filling the frame"
    }
    if cut != nil { measure += ", lifted" }

    let ctx = CGContext(data: nil, width: side, height: side, bitsPerComponent: 8, bytesPerRow: 0, space: space,
                        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    // the backdrop: a soft light from above, falling to the app's dark
    let top = CGColor(srgbRed: 0.30, green: 0.32, blue: 0.40, alpha: 1)
    let bottom = CGColor(srgbRed: 0.09, green: 0.10, blue: 0.14, alpha: 1)
    let gradient = CGGradient(colorsSpace: space, colors: [top, bottom] as CFArray, locations: [0, 1])!
    ctx.drawLinearGradient(gradient, start: CGPoint(x: 0, y: side), end: CGPoint(x: 0, y: 0), options: [])
    ctx.interpolationQuality = .high
    // CoreGraphics counts up from the bottom
    let drawn = CGRect(x: originX, y: Double(side) - originY - h * scale, width: w * scale, height: h * scale)
    ctx.draw(cg, in: drawn)

    let rep = NSBitmapImageRep(cgImage: ctx.makeImage()!)
    let jpeg = rep.representation(using: .jpeg, properties: [.compressionFactor: 0.86])!
    let out = outDir.appendingPathComponent(file.deletingPathExtension().lastPathComponent + ".jpg")
    try jpeg.write(to: out)
    print("\(out.lastPathComponent): \(measure), \(jpeg.count / 1024) KB")
}
