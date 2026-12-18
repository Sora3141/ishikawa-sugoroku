// Apple の GM 音源（gs_instruments.dls）で、MIDI を1つの楽器だけで書き出す（音は出さず、ファイルにだけ書く）。
// 響き・音量の調整はしない（あとで Python で混ぜる）。
// 使い方： swiftc -O render_dls.swift -o <出力先> して、 <出力先> 仕事.json
//   仕事.json： { midi, out（float32 の WAV）, program, perc（打楽器の組なら true）, seconds（書く長さ） }
import Foundation
import AVFoundation
import AudioToolbox

struct Job: Decodable { var midi: String; var out: String; var program: Int; var perc: Bool?; var seconds: Double }
func fail(_ m: String) -> Never { FileHandle.standardError.write(Data((m + "\n").utf8)); exit(1) }
guard CommandLine.arguments.count >= 2, let data = FileManager.default.contents(atPath: CommandLine.arguments[1]),
      let job = try? JSONDecoder().decode(Job.self, from: data) else { fail("使い方: render_dls 仕事.json") }

let dls = URL(fileURLWithPath: "/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls")
let sr = 44100.0
let fmt = AVAudioFormat(standardFormatWithSampleRate: sr, channels: 2)!
let engine = AVAudioEngine()
let s = AVAudioUnitSampler()
engine.attach(s)
engine.connect(s, to: engine.mainMixerNode, format: fmt)
do {
    try s.loadSoundBankInstrument(at: dls, program: UInt8(job.program),
                                  bankMSB: UInt8(job.perc == true ? kAUSampler_DefaultPercussionBankMSB : kAUSampler_DefaultMelodicBankMSB),
                                  bankLSB: UInt8(kAUSampler_DefaultBankLSB))
} catch { fail("音色を読めない: \(error)") }
do { try engine.enableManualRenderingMode(.offline, format: fmt, maximumFrameCount: 4096) } catch { fail("オフライン描画にできない: \(error)") }
let seq = AVAudioSequencer(audioEngine: engine)
do { try seq.load(from: URL(fileURLWithPath: job.midi), options: []) } catch { fail("MIDI を読めない: \(error)") }
for t in seq.tracks { t.destinationAudioUnit = s }
do { try engine.start() } catch { fail("エンジンを始められない: \(error)") }
seq.prepareToPlay()
do { try seq.start() } catch { fail("シーケンサーを始められない: \(error)") }

let total = Int(job.seconds * sr)
var L = [Float](repeating: 0, count: total), R = [Float](repeating: 0, count: total)
let buf = AVAudioPCMBuffer(pcmFormat: engine.manualRenderingFormat, frameCapacity: 4096)!
var pos = 0
while pos < total {
    let n = min(4096, total - pos)
    let st: AVAudioEngineManualRenderingStatus
    do { st = try engine.renderOffline(AVAudioFrameCount(n), to: buf) } catch { fail("描画に失敗: \(error)") }
    if st == .success {
        let c = Int(buf.frameLength), l = buf.floatChannelData![0], r = buf.floatChannelData![1]
        for k in 0..<c where pos + k < total { L[pos + k] = l[k]; R[pos + k] = r[k] }
        pos += c
    } else if st == .insufficientDataFromInputNode || st == .cannotDoInCurrentContext { continue }
    else { fail("描画の状態が変: \(st.rawValue)") }
}
seq.stop(); engine.stop()
let settings: [String: Any] = [AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: sr, AVNumberOfChannelsKey: 2,
                               AVLinearPCMBitDepthKey: 32, AVLinearPCMIsFloatKey: true, AVLinearPCMIsBigEndianKey: false]
let url = URL(fileURLWithPath: job.out)
try? FileManager.default.removeItem(at: url)
do {
    let file = try AVAudioFile(forWriting: url, settings: settings, commonFormat: .pcmFormatFloat32, interleaved: false)
    let ob = AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: AVAudioFrameCount(total))!
    ob.frameLength = AVAudioFrameCount(total)
    for q in 0..<total { ob.floatChannelData![0][q] = L[q]; ob.floatChannelData![1][q] = R[q] }
    try file.write(from: ob)
} catch { fail("WAV を書けない: \(error)") }
print("{\"ok\":true}")
