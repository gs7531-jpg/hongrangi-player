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
  // 한 파일이 정한 용량을 넘기 전에 끊을 자리를 찾는다. 원본을 그대로 옮길 수 있는 키프레임에서 끊어야 크기가 불어나지 않는다.
  public static List<double> BySize(Media m, double from, double to, double limit, Cancel c, Action<double> tick) {
    var bin = new long[(int)(m.Duration * 10) + 3]; var keys = new List<double>(); double at = 0, last = -1; long gop = 0, big = 0; bool open = false; var err = new System.Text.StringBuilder(); int n = 0;
    int rc = Tool.Run(Tool.Probe, new[] { "-v", "error", "-show_entries", "packet=stream_index,pts_time,size,flags", "-of", "csv=p=0", m.Path }, null, c, s => {
      var p = s.Split(','); if (p.Length < 4) return; double t; bool ok = double.TryParse(p[1], System.Globalization.NumberStyles.Float, U.C, out t); if (ok) at = t - m.Start; if (m.Video != null && U.L(p[0]) == m.Video.Index) { if (ok && p[3].StartsWith("K")) { keys.Add(at); last = at; gop = 0; } else if (ok && at < last - 0.001) open = true; gop += U.L(p[2]); big = Math.Max(big, gop); }
      bin[Math.Max(0, Math.Min(bin.Length - 1, (int)(at * 10 + 1e-6)))] += U.L(p[2]) + 24; if (tick != null && ++n % 20000 == 0) tick(at / m.Duration); }, null, err);
    var sum = new long[bin.Length + 1]; for (int i = 0; i < bin.Length; i++) sum[i + 1] = sum[i] + bin[i]; if (sum[bin.Length] == 0) throw new CutError(rc != 0 ? Tool.Tail(err.ToString()) : "용량을 재지 못했습니다.");
    Func<double, int> ix = t => Math.Max(0, Math.Min(bin.Length, (int)(t * 10 + 1e-6))); keys = keys.Where(k => k > from + 0.3 && k < to - 0.05).OrderBy(k => k).ToList();
    var r = new List<double>(); double room = limit * 0.96, start = from; int q = 0; if (open) room -= Math.Min(room / 2, big * 3);   // open-GOP는 끊은 자리의 묶음을 다시 만들므로 그만큼 비워 둔다
    while (sum[Math.Min(bin.Length, ix(to) + 1)] - sum[ix(start)] > room) {
      double cut = -1; while (q < keys.Count && keys[q] <= start + 0.01) q++; while (q < keys.Count && sum[ix(keys[q])] - sum[ix(start)] <= room) cut = keys[q++];
      if (cut < 0) { int i = ix(start) + 1; while (i < bin.Length && sum[i + 1] - sum[ix(start)] <= room * 0.8) i++; cut = Math.Max(start + 0.5, i / 10.0); }   // 키프레임 사이가 용량보다 크면 그 사이에서 끊는다
      if (cut >= to - 0.05) break; r.Add(cut); start = cut; if (r.Count > 500) throw new CutError("500개가 넘게 나뉩니다. 용량을 더 크게 적어 주세요.");
    }
    return r;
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
