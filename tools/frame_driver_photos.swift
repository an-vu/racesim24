// Frames the drivers' photos alike, like a set of trading cards: each photo is cropped head and
// shoulders around the face Apple's Vision finds in it, the face the same width and at the same
// height in every frame, and laid on one backdrop (a photo cut out on transparency shows it; a
// photo with its own background covers it). Written as square JPEGs, named as the files came in.
//
//   swiftc -O tools/frame_driver_photos.swift -o "$TMPDIR/frame_driver_photos"
//   "$TMPDIR/frame_driver_photos" <in dir> <out dir> [size, default 480]
//
// The input files are named for the driver as the app wants them (max-verstappen.png); see
// tools/fetch_driver_photos.py. A photo with no face found is skipped and named in the output.
import AppKit
import Vision

let args = CommandLine.arguments
guard args.count >= 3 else { print("usage: frame_driver_photos <in dir> <out dir> [size]"); exit(1) }
let inDir = URL(fileURLWithPath: args[1]), outDir = URL(fileURLWithPath: args[2])
let side = args.count > 3 ? Int(args[3]) ?? 480 : 480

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
          let cg = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        print("SKIP (can't read): \(file.lastPathComponent)"); continue
    }
    let request = VNDetectFaceRectanglesRequest()
    try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([request])
    guard let face = (request.results ?? []).max(by: { $0.boundingBox.width < $1.boundingBox.width }) else {
        print("SKIP (no face): \(file.lastPathComponent)"); continue
    }
    let w = Double(cg.width), h = Double(cg.height)
    // the face box in pixels, from the top left
    let box = face.boundingBox
    let faceW = box.width * w, faceMidX = box.midX * w, faceMidY = (1 - box.midY) * h
    let scale = Double(side) * FACE_WIDTH / faceW              // image pixels to frame pixels
    let originX = Double(side) / 2 - faceMidX * scale
    let originY = Double(side) * FACE_MIDDLE - faceMidY * scale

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
    print("\(out.lastPathComponent): face \(Int(faceW)) px wide, \(jpeg.count / 1024) KB")
}
