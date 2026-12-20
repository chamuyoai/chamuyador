import AppKit
import Foundation

let root = "/Users/tomaslin/dev/chamuyo"
let deslop = "\(root)/chamuyador/web/public/deslopify"
let assets = "\(root)/site/assets"
let outDir = "/tmp/chamuyo_slides"
try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)

let W: CGFloat = 1920
let H: CGFloat = 1080
let paper = NSColor(red: 0.965, green: 0.949, blue: 0.914, alpha: 1.0)
let cardBg = NSColor(red: 0.992, green: 0.988, blue: 0.976, alpha: 1.0)
let ink = NSColor(red: 0.094, green: 0.090, blue: 0.086, alpha: 1.0)
let muted = NSColor(red: 0.36, green: 0.34, blue: 0.32, alpha: 1.0)
let accent = NSColor(red: 0.784, green: 0.294, blue: 0.192, alpha: 1.0)
let passCol = NSColor(red: 0.145, green: 0.420, blue: 0.282, alpha: 1.0)
let rule = NSColor(red: 0.80, green: 0.77, blue: 0.72, alpha: 1.0)

func fSerif(_ s: CGFloat, bold: Bool = false) -> NSFont {
    let name = bold ? "Georgia-Bold" : "Georgia"
    return NSFont(name: name, size: s) ?? NSFont.systemFont(ofSize: s, weight: bold ? .bold : .regular)
}
func fMono(_ s: CGFloat, bold: Bool = false) -> NSFont {
    let name = bold ? "Menlo-Bold" : "Menlo-Regular"
    return NSFont(name: name, size: s) ?? NSFont.monospacedSystemFont(ofSize: s, weight: bold ? .bold : .regular)
}
func fSans(_ s: CGFloat, bold: Bool = false) -> NSFont {
    return NSFont(name: bold ? "HelveticaNeue-Bold" : "HelveticaNeue", size: s) ?? NSFont.systemFont(ofSize: s, weight: bold ? .bold : .regular)
}

func makeCanvas() -> NSBitmapImageRep {
    NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(W), pixelsHigh: Int(H), bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
}

func begin(_ rep: NSBitmapImageRep) {
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    paper.setFill()
    NSBezierPath.fill(NSRect(x: 0, y: 0, width: W, height: H))
    accent.setFill()
    NSBezierPath.fill(NSRect(x: 0, y: H - 8, width: W, height: 8))
    ink.setFill()
    NSBezierPath.fill(NSRect(x: 0, y: 0, width: W, height: 10))
}

func header(_ kicker: String, _ tag: String) {
    let ka: [NSAttributedString.Key: Any] = [.font: fMono(16, bold: true), .foregroundColor: accent]
    kicker.draw(at: NSPoint(x: 84, y: H - 56), withAttributes: ka)
    let ta: [NSAttributedString.Key: Any] = [.font: fMono(15), .foregroundColor: muted]
    let sz = tag.size(withAttributes: ta)
    tag.draw(at: NSPoint(x: W - 84 - sz.width, y: H - 55), withAttributes: ta)
    rule.setFill()
    NSBezierPath.fill(NSRect(x: 84, y: H - 72, width: W - 168, height: 1.5))
}

func drawText(_ s: String, rect: NSRect, font: NSFont, color: NSColor, align: NSTextAlignment = .left) {
    let p = NSMutableParagraphStyle()
    p.alignment = align
    p.lineSpacing = 6
    let attrs: [NSAttributedString.Key: Any] = [.font: font, .foregroundColor: color, .paragraphStyle: p]
    s.draw(in: rect, withAttributes: attrs)
}

func drawFitImage(_ path: String, rect: NSRect, border: Bool = true) {
    guard let img = NSImage(contentsOfFile: path), img.size.width > 0, img.size.height > 0 else { return }
    let scale = min(rect.width / img.size.width, rect.height / img.size.height)
    let dw = img.size.width * scale
    let dh = img.size.height * scale
    let dst = NSRect(x: rect.minX + (rect.width - dw)/2, y: rect.minY + (rect.height - dh)/2, width: dw, height: dh)
    if border {
        cardBg.setFill()
        NSBezierPath.fill(dst.insetBy(dx: -6, dy: -6))
        rule.setStroke()
        let p = NSBezierPath(rect: dst.insetBy(dx: -6, dy: -6))
        p.lineWidth = 1.5
        p.stroke()
    }
    img.draw(in: dst, from: .zero, operation: .sourceOver, fraction: 1.0)
}

func drawBox(_ rect: NSRect, fill: NSColor = cardBg, stroke: NSColor = rule, radius: CGFloat = 14) {
    let p = NSBezierPath(roundedRect: rect, xRadius: radius, yRadius: radius)
    fill.setFill()
    p.fill()
    stroke.setStroke()
    p.lineWidth = 1.5
    p.stroke()
}

func save(_ rep: NSBitmapImageRep, _ name: String) {
    NSGraphicsContext.restoreGraphicsState()
    let data = rep.representation(using: .png, properties: [:])!
    try! data.write(to: URL(fileURLWithPath: "\(outDir)/\(name).png"))
    print("saved \(name).png")
}

// S03: Title card
do {
    let r = makeCanvas(); begin(r)
    header("CHAMUYO 6.0 · ANIMATIC PREVIEW", "00:20 — 00:30 · 96 BPM E DORIAN")
    drawText("Before the Slop\nLeaves the Room", rect: NSRect(x: 96, y: 500, width: 920, height: 320), font: fSerif(92, bold: false), color: ink)
    drawText("17 skills · 44 silent phases · zero Turn-1 interrogation.\nFrom forensic image deslopping to 24-page comic arcs and playable bass riffs.", rect: NSRect(x: 96, y: 310, width: 820, height: 150), font: fSans(28), color: muted)
    drawText("chamuyador.amplify.app  ·  local animatic preview (no live browser capture yet)", rect: NSRect(x: 96, y: 170, width: 900, height: 48), font: fMono(17), color: accent)
    drawFitImage("\(assets)/chamuyo-architecture.png", rect: NSRect(x: 1060, y: 200, width: 770, height: 690))
    save(r, "s03_title")
}

// S04: Poster triptych
do {
    let r = makeCanvas(); begin(r)
    header("ACT II · DESLOPIFY ON AN EVENT POSTER", "00:30 — 00:40 · local-nano-banana-preview")
    let xs: [CGFloat] = [84, 676, 1268]
    let labels = ["01 · BEFORE (AI SLOP)", "02 · NO-SKILL (STERILE)", "03 · DESLOPIFY (KEPT FACTS)"]
    let subs = ["Plastic sheen · clipart stars · shouting neon", "Generic pastel template · lost nightlife heat", "Warm Figma rhythm · $25 · Sat Nov 22 · Band"]
    let files = ["\(deslop)/poster-before.jpg", "\(deslop)/poster-noskill.jpg", "\(deslop)/poster-after.jpg"]
    let cols = [muted, muted, accent]
    for i in 0..<3 {
        drawText(labels[i], rect: NSRect(x: xs[i], y: 925, width: 568, height: 36), font: fMono(17, bold: true), color: cols[i])
        drawFitImage(files[i], rect: NSRect(x: xs[i], y: 215, width: 568, height: 695))
        drawText(subs[i], rect: NSRect(x: xs[i], y: 162, width: 568, height: 38), font: fSans(19), color: muted, align: .center)
    }
    save(r, "s04_poster_triptych")
}

// S06: Comic triptych
do {
    let r = makeCanvas(); begin(r)
    header("ACT II · DESLOPIFY ON A COMIC PAGE", "00:50 — 01:00 · local-nano-banana-preview")
    let xs: [CGFloat] = [84, 676, 1268]
    let labels = ["01 · BEFORE (AI GLOSS)", "02 · NO-SKILL (DRIFT)", "03 · DESLOPIFY (HAND-INKED)"]
    let subs = ["Gibberish signs · flipped guns · spammy lines", "Generic comic smooth-over · weak continuity", "Locked weapon map · crisp ink · earned silence"]
    let files = ["\(deslop)/comic-before.webp", "\(deslop)/comic-noskill.jpg", "\(deslop)/comic-after.jpg"]
    let cols = [muted, muted, accent]
    for i in 0..<3 {
        drawText(labels[i], rect: NSRect(x: xs[i], y: 925, width: 568, height: 36), font: fMono(17, bold: true), color: cols[i])
        drawFitImage(files[i], rect: NSRect(x: xs[i], y: 215, width: 568, height: 695))
        drawText(subs[i], rect: NSRect(x: xs[i], y: 162, width: 568, height: 38), font: fSans(19), color: muted, align: .center)
    }
    save(r, "s06_comic_triptych")
}

// S09: 4 Comic Scales
do {
    let r = makeCanvas(); begin(r)
    header("ACT III · LONGFORM COMIC ARCHITECTURE", "01:20 — 01:30 · comic-pages v6.0")
    drawText("One skill. Four elastic scales.", rect: NSRect(x: 96, y: 840, width: 1400, height: 95), font: fSerif(66), color: ink)
    let cards = [
        ("01", "Micro-Scene", "1–3 panels", "One quiet diner breakup.\nZero dialogue needed."),
        ("02", "Short Issue", "2–6 pages", "Complete arc, ~25% silent beats,\ndeliberate page-turn reveal."),
        ("03", "Chapter", "8–24+ pages", "Act breaks, shifting grid cadence,\nadaptive style research."),
        ("04", "Long Serial", "Multi-issue", "FRAGMENT envelopes, motif\ncallbacks, locked state deltas.")
    ]
    for (idx, c) in cards.enumerated() {
        let x = 96 + CGFloat(idx) * 442
        let box = NSRect(x: x, y: 260, width: 406, height: 480)
        drawBox(box, fill: cardBg, stroke: idx == 3 ? accent : rule)
        drawText(c.0, rect: NSRect(x: x + 32, y: 660, width: 120, height: 44), font: fMono(22, bold: true), color: accent)
        drawText(c.1, rect: NSRect(x: x + 32, y: 565, width: 340, height: 68), font: fSerif(44), color: ink)
        drawText(c.2, rect: NSRect(x: x + 32, y: 505, width: 340, height: 40), font: fMono(20), color: passCol)
        rule.setFill()
        NSBezierPath.fill(NSRect(x: x + 32, y: 482, width: 342, height: 1.5))
        drawText(c.3, rect: NSRect(x: x + 32, y: 310, width: 340, height: 150), font: fSans(24), color: muted)
    }
    drawText("Outgrowable defaults — rendered_balloon_words marked expiring-crutch.", rect: NSRect(x: 96, y: 165, width: 1200, height: 40), font: fMono(17), color: muted)
    save(r, "s09_comic_scales")
}

// S10: Art Movements & Animation Schools
do {
    let r = makeCanvas(); begin(r)
    header("ACT III · ADAPTIVE RESEARCH DEPTH", "01:30 — 01:40 · skim | focused | deep-dossier")
    drawText("Philosophy first — never sticker adjectives.", rect: NSRect(x: 96, y: 845, width: 1700, height: 90), font: fSerif(62), color: ink)
    let leftItems = [
        ("Ukiyo-e", "Passing pleasure flat against eternity. Asymmetrical crops, zero cast shadow."),
        ("Ligne Claire", "Clarity is suspense. Uniform ink line, authentic signage & machinery."),
        ("Argentine Historieta", "Ink shadow carries history & conscience. Razor-scraped chiaroscuro."),
        ("Sơn Mài Lacquer", "Depth revealed by sanding layers away. Gold leaf beneath amber resin.")
    ]
    let rightItems = [
        ("UPA Limited", "Graphic design IS performance. Held poses on threes, bold silhouettes."),
        ("Ghibli Ma Stillness", "Empty breath makes motion real. Kettle steam, wind, domestic chores."),
        ("Trigger Sakuga", "Kinetic truth beats literal anatomy. Smear frames, impact flash cuts."),
        ("Stop-Motion Tactile", "Fingerprints prove someone touched it. Fabric weave, stepped boil.")
    ]
    drawBox(NSRect(x: 96, y: 210, width: 836, height: 590))
    drawBox(NSRect(x: 988, y: 210, width: 836, height: 590))
    drawText("PRINT & PAINT LINEAGES", rect: NSRect(x: 136, y: 740, width: 600, height: 34), font: fMono(17, bold: true), color: accent)
    drawText("ANIMATION & MOTION SCHOOLS", rect: NSRect(x: 1028, y: 740, width: 600, height: 34), font: fMono(17, bold: true), color: passCol)
    for (i, item) in leftItems.enumerated() {
        let y = 625 - CGFloat(i) * 128
        drawText(item.0, rect: NSRect(x: 136, y: y + 48, width: 750, height: 38), font: fSerif(30), color: ink)
        drawText(item.1, rect: NSRect(x: 136, y: y - 4, width: 750, height: 52), font: fSans(21), color: muted)
    }
    for (i, item) in rightItems.enumerated() {
        let y = 625 - CGFloat(i) * 128
        drawText(item.0, rect: NSRect(x: 1028, y: y + 48, width: 750, height: 38), font: fSerif(30), color: ink)
        drawText(item.1, rect: NSRect(x: 1028, y: y - 4, width: 750, height: 52), font: fSans(21), color: muted)
    }
    save(r, "s10_movements")
}

// S11: Anti-Repetition & Cultural Depth
do {
    let r = makeCanvas(); begin(r)
    header("ACT III · ANTI-REPETITION & CULTURAL REGISTER", "01:40 — 01:50 · comic-pages + song-craft")
    drawText("Page fourteen never echoes page three.", rect: NSRect(x: 96, y: 840, width: 1500, height: 95), font: fSerif(64), color: ink)
    drawFitImage("\(deslop)/comic-after.jpg", rect: NSRect(x: 96, y: 190, width: 620, height: 615))
    let rows = [
        ("Motif Ledger", "Tracks recurring objects & weather (cracked watch evolves — never loops)."),
        ("Grid & Scale Rhythm", "Alternates wide spatial anchors, tight reaction beats, and silent reveals."),
        ("Cultural Values", "Unspoken norms, hospitality, honorifics, personal space, real signage."),
        ("Language Register", "Age, region, class, code-switching, dry humor — zero textbook filler.")
    ]
    for (i, row) in rows.enumerated() {
        let y = 640 - CGFloat(i) * 145
        drawBox(NSRect(x: 780, y: y, width: 1044, height: 118))
        drawText("0\(i+1) · \(row.0)", rect: NSRect(x: 818, y: y + 66, width: 960, height: 36), font: fMono(19, bold: true), color: accent)
        drawText(row.1, rect: NSRect(x: 818, y: y + 18, width: 960, height: 42), font: fSans(24), color: ink)
    }
    save(r, "s11_ledger")
}

// S12: Rich 17-Skill Ecosystem
do {
    let r = makeCanvas(); begin(r)
    header("ACT III · NEW PROFUNDITY ACROSS 17 SKILLS", "01:50 — 02:00 · chamuyo v6.0")
    drawText("Same craft depth, far beyond posters.", rect: NSRect(x: 96, y: 845, width: 1600, height: 90), font: fSerif(62), color: ink)
    let cards = [
        ("song-craft", "Prosody, regional pockets\n(tumbao, milonga, dub, funk)\n+ verified 4-string bass tab."),
        ("deslopify", "Forensic AI-slop cleanup for\nposters, flyers & comics.\nKeeps every real fact & mood."),
        ("comic-pages", "Continuity-locked comic pages\nwith kinetic sheets, waves &\npost-wave visual QA."),
        ("song-craft", "Original songs, prosody &\nmathematically fret-verified\n4-string E-A-D-G bass tabs."),
        ("deslopify", "Macro + micro AI slop cleanup\nkeeping every real fact &\nanti-sterile warmth.")
    ]
    for (i, c) in cards.enumerated() {
        let col = i % 3
        let row = i / 3
        let x = 96 + CGFloat(col) * 590
        let y = 515 - CGFloat(row) * 305
        drawBox(NSRect(x: x, y: y, width: 550, height: 265), stroke: i == 5 ? accent : rule)
        drawText(c.0, rect: NSRect(x: x + 32, y: y + 188, width: 486, height: 46), font: fMono(26, bold: true), color: i == 5 ? accent : ink)
        drawText(c.1, rect: NSRect(x: x + 32, y: y + 42, width: 486, height: 132), font: fSans(24), color: muted)
    }
    save(r, "s12_ecosystem")
}

// S15: SOTA Scoring Lab
do {
    let r = makeCanvas(); begin(r)
    header("ACT IV · SOTA SCORING & CALIBRATION", "02:20 — 02:30 · scoring-lab-local-reference")
    drawText("Stop trusting vanity averages.", rect: NSRect(x: 96, y: 845, width: 1500, height: 90), font: fSerif(64), color: ink)
    let kpis = [
        ("1631.2", "chamuyo-v6 Soft-Elo", "vs no-skill-base 1402.5 (BT 95% CI)"),
        ("6 / 6", "JudgeBench Traps Caught", "Vetoes dropped facts, bad tabs, fake quotes"),
        ("0.729", "pass^3 Reliability", "vs flaky 0.216 (pass@3 hides this!)")
    ]
    for (i, k) in kpis.enumerated() {
        let x = 96 + CGFloat(i) * 590
        drawBox(NSRect(x: x, y: 515, width: 550, height: 260))
        drawText(k.0, rect: NSRect(x: x + 36, y: 635, width: 480, height: 100), font: fSerif(84, bold: false), color: i == 1 ? passCol : accent)
        drawText(k.1, rect: NSRect(x: x + 36, y: 590, width: 480, height: 40), font: fMono(20, bold: true), color: ink)
        drawText(k.2, rect: NSRect(x: x + 36, y: 540, width: 480, height: 36), font: fSans(20), color: muted)
    }
    // Clean horizontal Bradley-Terry Elo bar chart
    drawBox(NSRect(x: 96, y: 195, width: 1728, height: 280))
    let bars: [(String, CGFloat, NSColor)] = [
        ("chamuyo-v6-rich", 1631.2, accent),
        ("chamuyo-v5-prev", 1526.5, ink),
        ("naive-stuffed", 1439.8, muted),
        ("no-skill-base", 1402.5, rule)
    ]
    for (i, b) in bars.enumerated() {
        let y = 415 - CGFloat(i) * 58
        drawText(b.0, rect: NSRect(x: 136, y: y, width: 320, height: 34), font: fMono(20, bold: i == 0), color: ink)
        let frac = (b.1 - 1300.0) / 400.0
        let bw = max(80, frac * 1100)
        b.2.setFill()
        NSBezierPath.fill(NSRect(x: 470, y: y + 5, width: bw, height: 26))
        drawText(String(format: "%.1f", b.1), rect: NSRect(x: 490 + bw, y: y, width: 140, height: 34), font: fMono(20, bold: true), color: ink)
    }
    save(r, "s15_scoring")
}

// S16: Routing Lab & Bedrock Cross-Model Atlas
do {
    let r = makeCanvas(); begin(r)
    header("ACT IV · 151 ROUTING PROBES & BEDROCK ATLAS", "02:30 — 02:40 · $0 paid calls spent")
    drawText("Sharp boundaries. Shelf-life freedom.", rect: NSRect(x: 96, y: 845, width: 1600, height: 90), font: fSerif(62), color: ink)
    drawBox(NSRect(x: 96, y: 215, width: 830, height: 575))
    drawText("ROUTING BENCHMARK (151 PROMPTS)", rect: NSRect(x: 136, y: 730, width: 740, height: 36), font: fMono(18, bold: true), color: accent)
    let rRows = [
        ("100 / 106", "Live EN/ES Bench (94.3% · 100% abstain)"),
        ("19 / 25", "Unseen Holdout (76.0% · 100% abstain)"),
        ("17 / 20", "Adversarial Boundary Edges (negation-safe)"),
        ("61 / 106", "Naive keyword-stuffed baseline (5 collisions)")
    ]
    for (i, rr) in rRows.enumerated() {
        let y = 605 - CGFloat(i) * 110
        drawText(rr.0, rect: NSRect(x: 136, y: y + 26, width: 260, height: 52), font: fSerif(44), color: i == 3 ? muted : ink)
        drawText(rr.1, rect: NSRect(x: 375, y: y + 36, width: 520, height: 40), font: fSans(22), color: muted)
    }
    drawBox(NSRect(x: 974, y: 215, width: 850, height: 575))
    drawText("8 ACTIVE BEDROCK FAMILIES (us-east-1)", rect: NSRect(x: 1014, y: 730, width: 760, height: 36), font: fMono(18, bold: true), color: passCol)
    let fams = [
        "Amazon Ergo 1.0  (locked default · pending allowlist)",
        "Amazon Nova 2 Lite / Pro / Micro  (fast JSON triage)",
        "Anthropic Claude 5.5 / Fable 5.2  (XML phase fences)",
        "OpenAI GPT 6.x / 5.6  (assertion splits)",
        "DeepSeek R1  (strip <think> before delta handoff)",
        "Meta Llama 4 Scout / Maverick  (grammar sandwich)",
        "Moonshot Kimi K3.1 / Z.AI GLM 5.4  (bilingual edges)",
        "Stability AI & TwelveLabs  (real inpaint / video QA)"
    ]
    for (i, f) in fams.enumerated() {
        let y = 665 - CGFloat(i) * 56
        drawText("•  \(f)", rect: NSRect(x: 1014, y: y, width: 780, height: 40), font: fMono(18), color: ink)
    }
    save(r, "s16_routing_bedrock")
}

// S18: Closing Card
do {
    let r = makeCanvas(); begin(r)
    header("CHAMUYO 6.0  ·  CHAMUYADOR STUDIO", "02:50 — 03:00 · END CARD")
    drawText("Quiet craft.\nZero clutter.", rect: NSRect(x: 120, y: 500, width: 1100, height: 280), font: fSerif(108), color: ink)
    drawText("Just ask — and let the room upgrade quietly.", rect: NSRect(x: 120, y: 405, width: 1100, height: 60), font: fSans(36), color: muted)
    drawText("chamuyador.amplify.app   ·   github.com/chismeai/chamuyo   ·   chamuyo/ + chamuyazos/", rect: NSRect(x: 120, y: 245, width: 1680, height: 48), font: fMono(22, bold: true), color: accent)
    drawText("Animatic preview rendered locally from real repo assets · local-nano-banana-preview · strands-local-verify · $0 Bedrock spend", rect: NSRect(x: 120, y: 165, width: 1680, height: 38), font: fMono(15), color: muted)
    save(r, "s18_closing")
}
