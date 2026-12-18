// MIDI を楽器の音で書き出す道具（音は出さず、ファイルにだけ書く）。
// 使い方： swiftc -O tools/render_midi.swift -o <出力先> して、 <出力先> 仕事.json
//
// 仕事.json の形
//   midi    ... 読む MIDI ファイル（トラック0＝テンポ。あとは楽器ごとに1トラック）
//   out     ... 書く WAV（16bit・ステレオ）
//   tracks  ... 楽器。MIDI のトラックと同じ順。{kind, path|program, gain(dB), pan}
//                kind = exs（GarageBand/Logic の .exs）| dls（Apple の GM 音源の音色）| dlsdrum（GM のドラム）
//                     | hits（楽器を持たず、下の hits の単発の音で鳴らす。ドラムなど。MIDI には空きトラックを残す）
//   hits    ... 単発の音を並べる。{t（秒）, file（AIFF/WAV）, gain（dB）, pan, len, fade, from, rate, mono}
//   seconds ... 曲の長さ（秒）。loop=true なら、この長さでぴったり輪になる
//   tail    ... 曲が終わったあとの余韻（秒）。loop=true なら先頭に折りたたんで重ねる
//   loop    ... true で輪にする
//   reverb  ... 全体にかけるリバーブの量（0〜100）
//   targetDb... 音の大きさのめやす（平均、dBFS。既定 -20）
//   sampleRate, peakDb（これ以上は上げない。既定 -1）
//   measureSec ... 大きさを測る範囲（先頭からの秒数。既定は全部）
//   （結果の rmsDbBefore は、大きさをそろえる前の平均。楽器の音量の測定に使う）
import Foundation
import AVFoundation
import AudioToolbox

struct Src: Decodable {
    var kind: String
    var path: String?
    var program: Int?
    var gain: Float?
    var pan: Float?
}
struct Hit: Decodable {
    var t: Double
    var file: String
    var gain: Float?
    var pan: Float?
    var len: Double?   // 先頭からこの秒数のあと、手で押さえたように小さくして消す（長い余韻を切りたいとき）
    var fade: Double?  // len のあと、-60dB まで小さくする秒数（既定 max(0.08, len×1.5)）
    var from: Double?  // 素材の何秒目から使うか（長い素材から1打だけ切り出すとき。既定 0）
    var rate: Double?  // 再生の速さ（1.1 で少し高く短く。既定 1）
    var mono: Bool?    // 左右を混ぜてから pan で置く（素材の録音の左右のかたよりを消す）
}
struct Job: Decodable {
    var hits: [Hit]?
    var midi: String
    var out: String
    var tracks: [Src]
    var seconds: Double
    var tail: Double?
    var loop: Bool?
    var reverb: Float?
    var targetDb: Double?
    var peakDb: Double?
    var sampleRate: Double?
    var measureSec: Double?   // 大きさをそろえるとき、先頭からこの秒数だけで測る（余韻をのばしても大きさが変わらないように）
}

func fail(_ m: String) -> Never { FileHandle.standardError.write(Data((m + "\n").utf8)); exit(1) }

guard CommandLine.arguments.count >= 2,
      let data = FileManager.default.contents(atPath: CommandLine.arguments[1]),
      let job = try? JSONDecoder().decode(Job.self, from: data) else { fail("使い方: render_midi 仕事.json") }

let dls = URL(fileURLWithPath: "/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls")
let sr = job.sampleRate ?? 44100
let fmt = AVAudioFormat(standardFormatWithSampleRate: sr, channels: 2)!
let engine = AVAudioEngine()
let reverb = AVAudioUnitReverb()
reverb.loadFactoryPreset(.mediumHall)
reverb.wetDryMix = job.reverb ?? 10
let bus = AVAudioMixerNode()   // 楽器は1つの入り口に束ねる（リバーブの入り口は1つしかなく、あとから足すと前のがはずれる）
engine.attach(reverb)
engine.attach(bus)
engine.connect(bus, to: reverb, format: fmt)
engine.connect(reverb, to: engine.mainMixerNode, format: fmt)

var samplers: [AVAudioUnitSampler?] = []
for t in job.tracks {
    if t.kind == "hits" { samplers.append(nil); continue }
    let s = AVAudioUnitSampler()
    engine.attach(s)
    engine.connect(s, to: bus, format: fmt)
    s.overallGain = t.gain ?? 0
    s.pan = t.pan ?? 0
    do {
        switch t.kind {
        case "exs":
            guard let p = t.path else { fail("exs に path が要る") }
            try s.loadInstrument(at: URL(fileURLWithPath: p))
        case "dls":
            try s.loadSoundBankInstrument(at: dls, program: UInt8(t.program ?? 0),
                                          bankMSB: UInt8(kAUSampler_DefaultMelodicBankMSB), bankLSB: UInt8(kAUSampler_DefaultBankLSB))
        case "dlsdrum":
            try s.loadSoundBankInstrument(at: dls, program: UInt8(t.program ?? 0),
                                          bankMSB: UInt8(kAUSampler_DefaultPercussionBankMSB), bankLSB: UInt8(kAUSampler_DefaultBankLSB))
        default: fail("知らない kind: \(t.kind)")
        }
    } catch { fail("楽器を読めない（\(t.kind) \(t.path ?? String(t.program ?? -1))）: \(error)") }
    samplers.append(s)
}

if !samplers.contains(where: { $0 != nil }) {   // 単発の音だけの仕事でも、エンジンは1つ楽器がないと動かない
    let d = AVAudioUnitSampler(); engine.attach(d); engine.connect(d, to: bus, format: fmt)
    try? d.loadSoundBankInstrument(at: dls, program: 0, bankMSB: UInt8(kAUSampler_DefaultMelodicBankMSB), bankLSB: UInt8(kAUSampler_DefaultBankLSB))
}
do { try engine.enableManualRenderingMode(.offline, format: fmt, maximumFrameCount: 4096) } catch { fail("オフライン描画にできない: \(error)") }
let seq = AVAudioSequencer(audioEngine: engine)
do { try seq.load(from: URL(fileURLWithPath: job.midi), options: []) } catch { fail("MIDI を読めない: \(error)") }
let trks = seq.tracks
let off = trks.count - samplers.count
if off < 0 { fail("MIDI のトラック数(\(trks.count))が楽器(\(samplers.count))より少ない") }
for (i, s) in samplers.enumerated() { if let s = s { trks[i + off].destinationAudioUnit = s } else { trks[i + off].isMuted = true } }   // 出力先のないトラックは Apple の既定の音源で鳴ってしまうので消す
if ProcessInfo.processInfo.environment["RMD_DEBUG"] != nil {
    for (i, t) in trks.enumerated() { FileHandle.standardError.write(Data("track \(i): beats=\(t.lengthInBeats) sec=\(t.lengthInSeconds) dest=\(t.destinationAudioUnit != nil) muted=\(t.isMuted)\n".utf8)) }
}

do { try engine.start() } catch { fail("エンジンを始められない: \(error)") }
seq.prepareToPlay()
do { try seq.start() } catch { fail("シーケンサーを始められない: \(error)") }

// 単発の音（ドラムなど）は先に読んで、使う長さを決めておく（書き出しの枠からはみ出して切れないように）
var cache: [String: ([Float], [Float])] = [:]
func load(_ path: String) -> ([Float], [Float])? {
    if let c = cache[path] { return c }
    guard let f = try? AVAudioFile(forReading: URL(fileURLWithPath: path)),
          let b = AVAudioPCMBuffer(pcmFormat: f.processingFormat, frameCapacity: AVAudioFrameCount(f.length)) else { return nil }
    guard (try? f.read(into: b)) != nil, abs(f.processingFormat.sampleRate - sr) < 1 else { return nil }
    let n = Int(b.frameLength), a = b.floatChannelData![0]
    let l = Array(UnsafeBufferPointer(start: a, count: n))
    let r = f.processingFormat.channelCount > 1 ? Array(UnsafeBufferPointer(start: b.floatChannelData![1], count: n)) : l
    cache[path] = (l, r); return (l, r)
}
// len のあとは指数で小さくする（fade 秒で -60dB）。8ミリ秒でぷつっと切ると、途中で途切れたように聞こえる
// 長さはすべて書き出し側のサンプル数（rate をかけたあと）。count = from から素材の終わりまで
func hitShape(_ h: Hit, _ count: Int) -> (cut: Int, hold: Int, fade: Int) {
    guard let len = h.len else { return (count, count, 0) }
    let hold = min(count, Int(len * sr)), fade = Int((h.fade ?? max(0.08, len * 1.5)) * sr)
    return (min(count, hold + fade), hold, max(1, fade))
}
func hitSpan(_ h: Hit, _ n: Int) -> (start: Int, rate: Double, count: Int) {
    let start = min(n, max(0, Int((h.from ?? 0) * sr))), rate = max(0.25, h.rate ?? 1)
    return (start, rate, max(0, Int(Double(n - start - 1) / rate)))
}
var hitEnd = 0.0
for h in job.hits ?? [] {
    guard let (hl, _) = load(h.file) else { fail("単発の音を読めない（または 44.1kHz でない）: \(h.file)") }
    hitEnd = max(hitEnd, h.t + Double(hitShape(h, hitSpan(h, hl.count).count).cut) / sr)
}

let tail = job.tail ?? 2.0
let total = Int(max(job.seconds + tail, job.loop == true ? 0 : hitEnd + 0.05) * sr)
var L = [Float](repeating: 0, count: total), R = [Float](repeating: 0, count: total)
let buf = AVAudioPCMBuffer(pcmFormat: engine.manualRenderingFormat, frameCapacity: 4096)!
var pos = 0
while pos < total {
    let n = min(4096, total - pos)
    let st: AVAudioEngineManualRenderingStatus
    do { st = try engine.renderOffline(AVAudioFrameCount(n), to: buf) } catch { fail("描画に失敗: \(error)") }
    if st == .success {
        let c = Int(buf.frameLength)
        let l = buf.floatChannelData![0], r = buf.floatChannelData![1]
        for k in 0..<c where pos + k < total { L[pos + k] = l[k]; R[pos + k] = r[k] }
        pos += c
    } else if st == .insufficientDataFromInputNode || st == .cannotDoInCurrentContext {
        continue
    } else { fail("描画の状態が変: \(st.rawValue)") }
}
seq.stop()
engine.stop()

// 単発の音（ドラムなど）を重ねる
for h in job.hits ?? [] {
    guard let (hl, hr) = load(h.file) else { fail("単発の音を読めない（または 44.1kHz でない）: \(h.file)") }
    let g = Float(pow(10, Double(h.gain ?? 0) / 20)), th = (Double(max(-1, min(1, h.pan ?? 0))) + 1) * .pi / 4
    let gl = g * Float(cos(th) * 2.0.squareRoot()), gr = g * Float(sin(th) * 2.0.squareRoot())   // 中央で等しく（0dB）
    let at = Int(h.t * sr)
    let (start, rate, count) = hitSpan(h, hl.count)
    let (cut, hold, fade) = hitShape(h, count), tiny = Int(0.004 * sr)
    for q in 0..<cut where at + q >= 0 && at + q < total {
        var f: Float = q < hold ? 1 : Float(pow(10, -3 * Double(q - hold) / Double(fade)))   // -60dB まで指数で
        if q >= cut - tiny && (cut < count || start > 0) { f *= Float(cut - q) / Float(tiny) }   // 最後の 4ミリ秒（もう -55dB より小さい）だけ0へ
        let p = Double(start) + Double(q) * rate, i = Int(p), fr = Float(p - Double(i))   // 速さを変えるときは、となりの2つの間をとる
        var sl = hl[i] + (hl[min(i + 1, hl.count - 1)] - hl[i]) * fr, sr2 = hr[i] + (hr[min(i + 1, hr.count - 1)] - hr[i]) * fr
        if h.mono == true { sl = (sl + sr2) / 2; sr2 = sl }
        if q < tiny && start > 0 { f *= Float(q) / Float(tiny) }   // 途中から切り出すときは、入りも 4ミリ秒でなめらかに
        L[at + q] += sl * gl * f; R[at + q] += sr2 * gr * f
    }
}

// 輪にする：余韻を先頭へ折りたたむ
var n = total
if job.loop == true {
    let N = Int(job.seconds * sr)
    var i = N, j = 0
    while i < total { L[j % N] += L[i]; R[j % N] += R[i]; i += 1; j += 1 }
    n = N
} else {
    // 終わりの静けさを切り、ごく短く消す。小さい音でも余韻を残すよう、いちばん大きいところから -62dB を下回るまでは切らない
    var pk: Float = 0
    for q in 0..<n { pk = max(pk, abs(L[q]), abs(R[q])) }
    let quiet = min(Float(0.0005), pk * Float(pow(10, -62.0 / 20)))
    var last = n - 1
    while last > 0 && max(abs(L[last]), abs(R[last])) < quiet { last -= 1 }
    n = min(n, last + Int(0.05 * sr))
    let f = min(n, Int(0.04 * sr))
    for k in 0..<f { let g = Float(k) / Float(f); L[n - 1 - k] *= g; R[n - 1 - k] *= g }
}

// 大きさをそろえる（音のあるところだけの平均）
let nm = job.measureSec != nil ? min(n, Int(job.measureSec! * sr)) : n
let w = max(64, min(Int(0.1 * sr), nm / 4))   // 短い音では窓も短く
var sum = 0.0, cnt = 0, peak: Float = 0
var k = 0
while k + w <= nm {
    var p = 0.0
    for q in k..<(k + w) { p += Double(L[q] * L[q] + R[q] * R[q]) / 2 }
    p /= Double(w)
    if p > 3e-6 { sum += p; cnt += 1 }   // -55 dBFS より大きい窓だけ
    k += w
}
for q in 0..<n { peak = max(peak, abs(L[q]), abs(R[q])) }
let rmsDb = cnt > 0 ? 10 * log10(sum / Double(cnt)) : -120
let peakDb0 = peak > 0 ? 20 * log10(Double(peak)) : -120
var gainDb = (job.targetDb ?? -20) - rmsDb
if peakDb0 + gainDb > (job.peakDb ?? -1) { gainDb = (job.peakDb ?? -1) - peakDb0 }
let g = Float(pow(10, gainDb / 20))
if rmsDb > -100 { for q in 0..<n { L[q] *= g; R[q] *= g } }

// WAV に書く
let outURL = URL(fileURLWithPath: job.out)
try? FileManager.default.removeItem(at: outURL)
let settings: [String: Any] = [AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: sr, AVNumberOfChannelsKey: 2,
                               AVLinearPCMBitDepthKey: 16, AVLinearPCMIsFloatKey: false, AVLinearPCMIsBigEndianKey: false]
do {
    let file = try AVAudioFile(forWriting: outURL, settings: settings, commonFormat: .pcmFormatFloat32, interleaved: false)
    let ob = AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: AVAudioFrameCount(n))!
    ob.frameLength = AVAudioFrameCount(n)
    for q in 0..<n { ob.floatChannelData![0][q] = max(-1, min(1, L[q])); ob.floatChannelData![1][q] = max(-1, min(1, R[q])) }
    try file.write(from: ob)
} catch { fail("WAV を書けない: \(error)") }

// 結果（確認用）。音は出していない
var peak2: Float = 0
for q in 0..<n { peak2 = max(peak2, abs(L[q]), abs(R[q])) }
let report: [String: Any] = ["seconds": Double(n) / sr, "rmsDbBefore": rmsDb, "peakDbBefore": peakDb0, "appliedGainDb": gainDb,
                             "peakDbAfter": peak2 > 0 ? 20 * log10(Double(peak2)) : -120, "tracksInMidi": trks.count]
print(String(data: try! JSONSerialization.data(withJSONObject: report), encoding: .utf8)!)
