// Writes Apple's SF Symbols as SVG files, by name, for the app's icons (frontend/static/icons/).
//
// AppKit can draw any symbol by its name. The SF Symbols app's font has every symbol's outline, but
// under a private-use codepoint, not under its name. So each named symbol is drawn by AppKit, and the
// font's outlines of the same size, in the same place, are drawn over it; the one that covers it best,
// pixel by pixel, wins. That outline is written as one SVG path, filled with currentColor, to
// "<name>.svg". Some outlines look the same but hide extra shapes inside (circle.fill has dozens),
// so of those that fit equally well, the simplest is taken.
//
// All the files share one vertical box, so icons shown at the same CSS height line up and keep the
// sizes Apple gave them: 1.4 em tall (140 units, where 1 em is 100), centred on the middle of the cap
// height, as symbols sit in text. The baseline is 105.23 units from the top. An icon shown h tall is
// drawn as the symbol would be at h / 1.4 pt; so to match text at its size, make the icon 1.4 em tall
// (20px next to 14px text). The box is that tall so that the tallest symbols (the weather ones) fit.
// The width is the symbol's own, plus a hundredth of an em either side.
//
// It needs a Mac with the SF Symbols app in /Applications. From the repository's root:
//   swiftc -O tools/sf_symbols.swift -o "$TMPDIR/sf_symbols"
//   "$TMPDIR/sf_symbols" frontend/static/icons Regular
// That writes every icon the app uses (ICONS below). Names after the weight write just those:
//   "$TMPDIR/sf_symbols" frontend/static/icons Regular trophy flag.checkered
// The weight is one of Ultralight, Thin, Light, Regular, Medium, Semibold, Bold, Heavy and Black.
// Each line it prints says which outline was taken and how far it is from AppKit's own drawing; a
// line with CHECK in it wants a look.
import AppKit
import CoreText

let ICONS = """
    person.2 trophy gearshape shuffle dice square.grid.2x2 rectangle.grid.1x2 location chevron.backward
    chevron.forward chevron.up.chevron.down play.fill pause.fill flag.checkered clock thermometer.medium wind
    circle.fill sun.max moon.stars cloud cloud.sun cloud.fog cloud.rain cloud.heavyrain cloud.bolt.rain
    cloud.snow sunset moon sunrise chevron.up chevron.down arrowtriangle.up.fill arrowtriangle.down.fill mic
    bubble.left antenna.radiowaves.left.and.right flag arrow.2.squarepath heart exclamationmark.triangle car.fill
    square.and.arrow.up tablecells doc.text crown star arrow.left.arrow.right medal calendar speedometer
    gauge.with.dots.needle.67percent car.2 wrench.and.screwdriver cloud.sun.rain fuelpump stopwatch xmark
    info.circle person.crop.circle globe arrow.clockwise checkmark plus minus ellipsis line.3.horizontal.decrease
    checkmark.seal.fill cloud.hail hurricane wind.snow sun.dust cloud.moon eye
    crown.fill trophy.fill medal.fill metronome.fill figure.run flame.fill snowflake stopwatch.fill bolt.fill
    chart.line.uptrend.xyaxis hourglass flag.2.crossed.fill star.fill forward.frame.fill forward.fill forward.end.fill list.number tirepressure
    chart.xyaxis.line arrow.up.arrow.down leaf.fill sparkles arrow.uturn.backward bandage.fill tortoise.fill
    """.split(whereSeparator: \.isWhitespace).map(String.init)

let args = CommandLine.arguments
guard args.count >= 3 else { print("usage: sf_symbols <out dir> <weight> [<name> ...]"); exit(1) }
let out = args[1], weight = args[2], wanted = args.count > 3 ? Array(args.dropFirst(3)) : ICONS
let weights: [String: NSFont.Weight] = ["Ultralight": .ultraLight, "Thin": .thin, "Light": .light, "Regular": .regular,
    "Medium": .medium, "Semibold": .semibold, "Bold": .bold, "Heavy": .heavy, "Black": .black]
guard let symbolWeight = weights[weight] else { print("unknown weight \(weight)"); exit(1) }

let size: CGFloat = 100   // the size outlines are taken and compared at, so 1 em is 100 units
let url = URL(fileURLWithPath: "/Applications/SF Symbols.app/Contents/Resources/Fonts/SFSymbolsFallback.otf")
let descriptor = (CTFontManagerCreateFontDescriptorsFromURL(url as CFURL) as! [CTFontDescriptor])
    .first { (CTFontDescriptorCopyAttribute($0, kCTFontNameAttribute) as! String).hasSuffix("-" + weight) }!
let font = CTFontCreateWithFontDescriptor(descriptor, size, nil)
let cg = CTFontCopyGraphicsFont(font, nil)
let boxHeight: CGFloat = 140, top = CTFontGetCapHeight(font) / 2 + boxHeight / 2, pad: CGFloat = 1
let gray = CGColorSpaceCreateDeviceGray()

// every base symbol outline (the private-use glyphs, at the medium scale) and its ink box
var outlines: [(glyph: CGGlyph, path: CGPath, box: CGRect)] = []
for g in 0..<cg.numberOfGlyphs {
    if let n = cg.name(for: CGGlyph(g)) as String?, n.hasPrefix("uni"), n.hasSuffix(".medium"),
       let path = CTFontCreatePathForGlyph(font, CGGlyph(g), nil), !path.isEmpty {
        outlines.append((CGGlyph(g), path, path.boundingBoxOfPath))
    }
}

// the named symbol as AppKit draws it at the same size, at 2x: its ink (one byte a pixel, rows top-down),
// where its origin is (the corner of its alignment rect, on the baseline), and its ink box in units from
// that origin, as a glyph's is
struct Drawn { let ink: [UInt8]; let w: Int; let h: Int; let origin: CGPoint; let box: CGRect }
func symbol(_ name: String) -> Drawn? {
    guard let image = NSImage(systemSymbolName: name, accessibilityDescription: nil)?
            .withSymbolConfiguration(.init(pointSize: size, weight: symbolWeight, scale: .medium)) else { return nil }
    let w = Int(image.size.width * 2), h = Int(image.size.height * 2)
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true,
                               isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    rep.size = image.size
    NSGraphicsContext.saveGraphicsState(); NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    image.draw(in: NSRect(origin: .zero, size: image.size)); NSGraphicsContext.restoreGraphicsState()
    let data = rep.bitmapData!, row = rep.bytesPerRow
    var ink = [UInt8](repeating: 0, count: w * h)
    var minX = w, minY = h, maxX = 0, maxY = 0
    for y in 0..<h { for x in 0..<w {
        let a = data[y * row + x * 4 + 3]
        ink[y * w + x] = a
        if a > 127 { minX = min(minX, x); maxX = max(maxX, x); minY = min(minY, y); maxY = max(maxY, y) }
    } }
    guard maxX > minX else { return nil }
    let a = image.alignmentRect
    // bitmap rows run top-down; the glyphs run bottom-up
    return Drawn(ink: ink, w: w, h: h, origin: CGPoint(x: a.minX * 2, y: a.minY * 2),
                 box: CGRect(x: CGFloat(minX) / 2 - a.minX, y: CGFloat(h - 1 - maxY) / 2 - a.minY,
                             width: CGFloat(maxX - minX + 1) / 2, height: CGFloat(maxY - minY + 1) / 2))
}
// how much of AppKit's ink an outline misses or adds, drawn at the same place and size
func mismatch(_ path: CGPath, _ s: Drawn) -> Double {
    var pixels = [UInt8](repeating: 0, count: s.w * s.h)
    pixels.withUnsafeMutableBytes { buffer in
        let ctx = CGContext(data: buffer.baseAddress, width: s.w, height: s.h, bitsPerComponent: 8, bytesPerRow: s.w,
                            space: gray, bitmapInfo: CGImageAlphaInfo.none.rawValue)!
        ctx.setFillColor(gray: 1, alpha: 1)
        ctx.translateBy(x: s.origin.x, y: s.origin.y); ctx.scaleBy(x: 2, y: 2); ctx.addPath(path); ctx.fillPath()
    }
    var diff = 0, ink = 0
    for i in 0..<pixels.count { diff += abs(Int(pixels[i]) - Int(s.ink[i])); ink += Int(s.ink[i]) }
    return Double(diff) / Double(max(ink, 1))
}
// how far apart two ink boxes are, in units: the worst of their four edges
func apart(_ a: CGRect, _ b: CGRect) -> CGFloat {
    max(abs(a.minX - b.minX), abs(a.maxX - b.maxX), abs(a.minY - b.minY), abs(a.maxY - b.maxY))
}
func f(_ v: CGFloat) -> String {
    var s = String(format: "%.2f", v)
    while s.hasSuffix("0") { s.removeLast() }
    if s.hasSuffix(".") { s.removeLast() }
    return s == "-0" ? "0" : s
}

for name in wanted {
    guard let drawn = symbol(name) else { print("MISSING \(name): not a symbol on this Mac"); continue }
    // AppKit's half-point rounding moves its ink box by up to about half a unit
    let scored = outlines.filter { apart($0.box, drawn.box) <= 1.5 }.map { o -> (CGGlyph, CGPath, Double, Int) in
        var elements = 0
        o.path.applyWithBlock { _ in elements += 1 }
        return (o.glyph, o.path, mismatch(o.path, drawn), elements)
    }
    guard let fit = scored.map(\.2).min() else { print("CHECK \(name): no outline of its size, nothing written"); continue }
    // of those that fit as well, within half a percent, the one with the fewest points
    let best = scored.filter { $0.2 <= fit + 0.005 }.min { ($0.3, $0.2) < ($1.3, $1.2) }!
    let box = best.1.boundingBoxOfPath
    var d = ""
    best.1.applyWithBlock { el in
        let p = el.pointee.points
        let pt = { (q: CGPoint) in "\(f(q.x - box.minX + pad)) \(f(top - q.y))" }
        switch el.pointee.type {
        case .moveToPoint: d += "M\(pt(p[0]))"
        case .addLineToPoint: d += "L\(pt(p[0]))"
        case .addQuadCurveToPoint: d += "Q\(pt(p[0])) \(pt(p[1]))"
        case .addCurveToPoint: d += "C\(pt(p[0])) \(pt(p[1])) \(pt(p[2]))"
        case .closeSubpath: d += "Z"
        @unknown default: break
        }
    }
    try! "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 \(f(box.width + 2 * pad)) \(f(boxHeight))\"><path fill=\"currentColor\" d=\"\(d)\"/></svg>\n"
        .write(toFile: "\(out)/\(name).svg", atomically: true, encoding: .utf8)
    var notes: [String] = []
    if best.2 > 0.1 { notes.append("CHECK: differs from AppKit's drawing") }
    if box.maxY > top || box.minY < top - boxHeight { notes.append("CHECK: taller than the box, clipped") }
    print(String(format: "%@ -> %@, %.1f%% off AppKit's drawing %@", name, cg.name(for: best.0)! as String, best.2 * 100,
                 notes.joined(separator: "; ")))
}
