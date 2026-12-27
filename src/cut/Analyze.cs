// 자동 찾기: 소리 파형, 말 없는 곳, 군말, 소리가 커지는 장면, 장면 전환과 검은 화면, 받아쓰기
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

class Wave {   // 10ms 마다 최대값과 평균 세기
  public const double Step = 0.01; public List<float> Peak = new List<float>(), Rms = new List<float>();
  public double Db(int i) { return i < 0 || i >= Rms.Count || Rms[i] < 1e-5 ? -100 : 20 * Math.Log10(Rms[i]); }
  public double Floor() { if (Rms.Count == 0) return -60; var s = Rms.Where(x => x > 1e-5).OrderBy(x => x).ToList(); return s.Count == 0 ? -60 : 20 * Math.Log10(s[s.Count / 10]); }
}
class Mark { public double T, End; public bool Black; }

static class Analyze {
  public static Wave Load(Media m, Cancel c, Action<double> tick, Wave w) {
    if (m.Audio.Count == 0) return w; const int N = 80; var acc = new byte[N * 2]; int have = 0;
    Tool.Run(Tool.FF, new[] { "-hide_banner", "-nostdin", "-v", "error", "-i", m.Path, "-map", "0:" + m.Audio[0].Index, "-ac", "1", "-ar", "8000", "-af", "aresample=async=1:first_pts=0", "-f", "s16le", "-" }, null, c, null, (b, n) => {
      int i = 0; while (i < n) {
        int k = Math.Min(n - i, acc.Length - have); Buffer.BlockCopy(b, i, acc, have, k); have += k; i += k; if (have < acc.Length) break; have = 0; double sum = 0; int mx = 0;
        for (int q = 0; q < N; q++) { int v = (short)(acc[q * 2] | acc[q * 2 + 1] << 8); sum += (double)v * v; mx = Math.Max(mx, Math.Abs(v)); }
        lock (w) { w.Peak.Add(mx / 32768f); w.Rms.Add((float)(Math.Sqrt(sum / N) / 32768)); }
      }
      if (tick != null) tick(w.Rms.Count * Wave.Step / m.Duration);
    }, null);
    return w;
  }
  // 말 없는 곳. 앞뒤로 pad 만큼 남긴다.
  public static List<double[]> Silence(Wave w, double db, double min, double pad, double dur) {
    var r = new List<double[]>(); int n = w.Rms.Count, st = -1;
    for (int i = 0; i <= n; i++) {
      bool quiet = i < n && w.Db(i) < db;
      if (!quiet && i < n && st >= 0 && i + 3 < n && w.Db(i + 1) < db && w.Db(i + 2) < db && w.Db(i + 3) < db) quiet = true;   // 짧은 딱 소리는 무시
      if (quiet) { if (st < 0) st = i; continue; }
      if (st >= 0) { double a = st * Wave.Step, b = i * Wave.Step; if (b - a >= min) { double x = a <= 0.02 ? 0 : a + pad, y = b >= dur - 0.05 ? dur : b - pad; if (y - x > 0.08) r.Add(new[] { x, y }); } st = -1; }
    }
    return r;
  }
  static readonly HashSet<string> Fill = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { "어", "음", "엄", "흠", "으", "어어", "음음", "으음", "어음", "에", "그", "um", "uh", "er", "hmm", "えー", "えっと", "あの" };
  public static List<double[]> Fillers(IEnumerable<Cue> cues) {
    var r = new List<double[]>(); foreach (var c in cues) if (c.Words != null) for (int i = 0; i < c.Words.Count; i++) if (Fill.Contains(c.WordText[i].Trim(' ', ',', '.', '…', '?', '!', '~'))) r.Add(new[] { c.Words[i][0], c.Words[i][1] }); return r;
  }
  // 주변보다 소리가 크게 솟는 순간 count 개
  public static List<double[]> Loud(Wave w, int count, double len, double dur) {
    int bin = 50, n = w.Rms.Count / bin; var e = new double[n]; for (int i = 0; i < n; i++) { double s = 0; for (int k = 0; k < bin; k++) { double v = w.Rms[i * bin + k]; s += v * v; } e[i] = 10 * Math.Log10(s / bin + 1e-10); }
    if (n == 0) return new List<double[]>(); var sort = e.OrderBy(x => x).ToArray(); double med = sort[n / 2]; int span = Math.Max(1, (int)(len / 0.5)); var score = new List<KeyValuePair<double, int>>();
    for (int i = 0; i + 1 <= Math.Max(1, n - span + 1); i++) { double s = 0; for (int k = i; k < Math.Min(n, i + span); k++) s += Math.Max(0, e[k] - med); score.Add(new KeyValuePair<double, int>(s, i)); }
    var r = new List<double[]>(); foreach (var q in score.OrderByDescending(x => x.Key)) { double a = q.Value * 0.5, b = Math.Min(dur, a + len); if (r.All(x => b <= x[0] || a >= x[1])) r.Add(new[] { a, b }); if (r.Count >= count) break; }
    return r.OrderBy(x => x[0]).ToList();
  }
  public static List<Mark> Scenes(Media m, Cancel c, Action<double> tick) {
    var r = new List<Mark>(); double at = 0, bs = -1;
    Tool.Run(Tool.FF, new[] { "-hide_banner", "-nostdin", "-v", "error", "-i", m.Path, "-map", "0:" + m.Video.Index, "-vf", "scale=256:-2,blackdetect=d=0.35:pix_th=0.10,scdet=threshold=10,metadata=print:file=-", "-f", "null", "-" }, null, c, s => {
      int i = s.IndexOf("pts_time:"); if (i >= 0) { at = U.D(s.Substring(i + 9).Trim()); if (tick != null) tick(at / m.Duration); }
      else if (s.StartsWith("lavfi.scd.time=")) r.Add(new Mark { T = U.D(s.Substring(15)) }); else if (s.StartsWith("lavfi.black_start=")) bs = U.D(s.Substring(18));
      else if (s.StartsWith("lavfi.black_end=") && bs >= 0) { r.Add(new Mark { T = bs, End = U.D(s.Substring(16)), Black = true }); bs = -1; }
    }, null, null);
    return r.OrderBy(x => x.T).ToList();
  }
  // 틀음 어학 연습(Study)이 준비해 둔 로컬 음성 인식기를 함께 쓴다
  public static bool AsrReady(out string py, out string model) {
    py = Ai.Python; model = Ai.Asr; return py != null && model != null;
  }
  public static List<Cue> Listen(Media m, string lang, double a, double b, Cancel c, Action<double, Cue> tick) {
    string py, model; if (!AsrReady(out py, out model)) throw new CutError("음성 인식기가 준비되지 않았습니다."); var wav = Path.Combine(Path.GetTempPath(), "teureum-" + Guid.NewGuid().ToString("N") + ".wav"); var r = new List<Cue>(); string bad = null; var err = new StringBuilder();
    try {
      Tool.FFmpeg(new[] { "-i", m.Path, "-map", "0:" + m.Audio[0].Index, "-ac", "1", "-ar", "16000", "-af", "aresample=async=1:first_pts=0,atrim=start=" + U.N(a) + ":end=" + U.N(b) + ",asetpts=PTS-STARTPTS", wav }, null, c, null);
      int rc = Tool.Run(py, new[] { "-I", "-B", "-X", "utf8", Path.Combine(Tool.Root, @"cut\asr.py"), model, wav, lang, U.N(b - a) }, null, c, s => {
        if (!s.StartsWith("{")) return; var j = U.Obj(U.Json(s)); if (j.ContainsKey("error")) bad = U.S(j["error"]); if (j.ContainsKey("p")) tick(U.D(j["p"]), null); if (!j.ContainsKey("t")) return;
        var q = new Cue { A = a + U.D(j["a"]), B = a + U.D(j["b"]), Text = U.S(j["t"]), Words = new List<double[]>(), WordText = new List<string>() };
        foreach (var x in U.Arr(U.Get(j, "w"))) { var t = U.Arr(x).ToArray(); q.Words.Add(new[] { a + U.D(t[0]), a + U.D(t[1]) }); q.WordText.Add(U.S(t[2])); } r.Add(q); tick(-1, q);
      }, null, err);
      if (bad != null || rc != 0) throw new CutError("받아쓰기를 끝내지 못했습니다. " + (bad ?? Tool.Tail(err.ToString())));
    } finally { try { File.Delete(wav); } catch { } }
    return r;
  }
  public static byte[] Thumb(Media m, double t, int h, Cancel c) {
    var o = new MemoryStream(); Tool.Run(Tool.FF, new[] { "-hide_banner", "-nostdin", "-v", "error", "-threads", "2", "-ss", U.N(Math.Max(0, t)), "-noaccurate_seek", "-i", m.Path, "-map", "0:" + m.Video.Index, "-frames:v", "1", "-vf", "scale=-2:" + h, "-c:v", "mjpeg", "-q:v", "5", "-f", "image2pipe", "-" }, null, c, null, (b, n) => o.Write(b, 0, n), null); return o.ToArray();
  }
}
