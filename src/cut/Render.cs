// 저장 엔진. 한 결과물 = 구간 목록. 구간마다 프레임 조각(원본 그대로 / 새로 인코딩)을 만들고 Mp4Writer 로 잇는다.
//  · 무손실: 원본 프레임을 그대로 옮기고, 자른 자리의 키프레임이 아닌 부분만 원본 규격으로 다시 만든다.
//  · 규격이 다른 파일이 섞이면 기준 영상과 같은 파일은 그대로, 다른 파일만 기준 규격으로 바꾼다.
//  · 소리는 영상과 따로 판단한다. 그대로 옮길 수 없으면 PCM 으로 풀어 표본 단위로 맞춘 뒤 다시 만든다.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;

class BadCut : CutError { public BadCut(string m) : base(m) { } }
class Seg { public int Src; public double A, B, Speed = 1; public string Name = ""; public double Len { get { return B - A; } } public double Out { get { return (B - A) / Speed; } } public Seg Part(double a, double b) { return new Seg { Src = Src, A = a, B = b, Speed = Speed, Name = Name }; } }

class Options {
  public string Mode = "smart";        // smart | encode | audio
  public string Codec = "h264";        // h264 | hevc | av1
  public string Engine = "auto";       // auto | cpu | nvenc | qsv | amf
  public int Quality = 20;             // CRF 상당값
  public double TargetMB = 0;          // 0 이 아니면 용량 맞춤
  public int Height = 0; public double Fps = 0, Speed = 1; public int Rotate = 0; public bool Flip = false;
  public string Crop = "";             // w:h:x:y (원본 화소)
  public string AudioFormat = "auto";  // auto | aac | mp3 | flac | wav | none
  public int AudioKbps = 192; public bool Loudness = false, Denoise = false, Fade = false; public double Volume = 1;
  public bool AllAudio = true, KeepSubs = true, BurnSubs = false, SegChapters = false;
  public string Upscale = "";          // "" | fast | real
  public int UpscaleX = 2; public bool Verify = true;
  public string Ext = "auto";          // auto | mp4 | mkv | mov
  public string Aspect = "", Fill = "blur"; public double CropX = 0.5, CropY = 0.5;   // 화면 비율 9:16 | 1:1 | 4:5 | 16:9,  blur | crop | black
  public double Bright = 0, Contrast = 0, Sat = 0; public bool Stab = false;           // -1 ~ 1
  public double FadeEnds = 0, FadeJoin = 0; public string FadeColor = "black";         // 초
  public string Music = ""; public double MusicDb = -16; public bool Duck = true; public double AudioShift = 0;
  public string SubStyle = "basic", SubPos = "bottom";                                  // basic | yellow | big | box | word,  bottom | middle | top
}

class Result { public string Path, SubPath = "", Note = ""; public double Seconds, Duration; public int Frames, Copied; public bool Checked; }

class Renderer {
  public List<Media> Sources; public List<List<Cue>> Cues; public List<Fx> Fx = new List<Fx>(); public Options O; public Cancel Cancel = new Cancel();
  public Action<double, string> Progress = (p, s) => { };
  string tmp; readonly List<string> notes = new List<string>(); int serial; readonly object gate = new object();
  Media main; bool smart; int scale; string vcodec; int newSps = 31;
  byte[] entry; string encoderName;
  void Note(string s) { lock (gate) if (!notes.Contains(s)) notes.Add(s); }
  string F(string n) { return Path.Combine(tmp, n); }
  string Name(string p) { return p + Interlocked.Increment(ref serial); }

  // ------------------------------------------------------------ 조각
  class Piece {
    public string Raw; public List<Sample> S = new List<Sample>(); public double Tb; public double Shift;   // 결과 시각 = 표본 시각 + Shift
    public bool Copy, Cra; public int Lo; public HashSet<int> Skip = new HashSet<int>(); public int Hi;
  }
  static readonly string[] SmartCodecs = { "h264", "hevc", "vp9", "av1" };

  static List<Sample> ReadCrc(string path, out double tb) {
    var r = new List<Sample>(); tb = 0; long pos = 0;
    foreach (var line in File.ReadLines(path)) {
      if (line.StartsWith("#tb 0:")) { var q = line.Substring(6).Trim().Split('/'); tb = U.D(q[0]) / U.D(q[1]); continue; }
      if (line.StartsWith("#")) continue;
      var c = line.Split(','); if (c.Length < 6) continue;
      if (c[2].Trim() == "NOPTS") throw new CutError("시각 정보가 없는 프레임이 있습니다.");
      var fl = c.Skip(6).Select(x => x.Trim()).FirstOrDefault(x => x.StartsWith("F=")); int size = (int)U.L(c[4]); long pts = U.L(c[2]);
      bool key = fl == null || (Convert.ToInt32(fl.Substring(2).Replace("0x", ""), 16) & 1) != 0;
      r.Add(new Sample { Pos = pos, Size = size, Pts = pts, Key = key, Time = pts * tb }); pos += size;
    }
    return r;
  }
  static string Tee(string n) { return "[f=data]" + n + ".raw|[f=framecrc]" + n + ".crc"; }
  static string CopyFilter(string codec) { return codec == "h264" ? "h264_mp4toannexb" : codec == "hevc" ? "hevc_mp4toannexb" : codec == "aac" ? "aac_adtstoasc" : null; }

  // 원본 패킷을 [from,to] 언저리만 그대로 꺼낸다 (시각은 원본 절대 시각)
  static readonly double[] Back = { 0, 3, 15, 1e9 };
  Piece Extract(Media m, Track t, double from, double to) {
    for (int k = 0; ; k++) {
      var p = Extract(m, t, from, to, Back[k]);
      if (k == 3 || from - m.Start - 0.05 - Back[k] <= 0 || p.S.Count > 0 && p.S.Min(x => x.Time) <= from + (t == m.Video ? m.Frame * 0.3 : 0.1)) return p;
      Drop(p);
    }
  }
  Piece Extract(Media m, Track t, double from, double to, double back) {
    var n = Name("c"); var a = new List<string> { "-copyts" };
    from -= back; double ss = from - m.Start - 0.05; if (ss > 0) { a.Add("-ss"); a.Add(U.N(ss)); }
    a.AddRange(new[] { "-t", U.N(to - Math.Max(from - 0.05, m.Start) + 1.5), "-i", m.Path, "-map", "0:" + t.Index, "-c", "copy" });
    var b = CopyFilter(t.Codec); if (b != null) { a.Add("-bsf"); a.Add(b); }
    a.AddRange(new[] { "-avoid_negative_ts", "disabled", "-f", "tee", Tee(n) });
    Tool.FFmpeg(a, tmp, Cancel, null);
    var p = new Piece { Raw = F(n + ".raw"), Copy = true }; p.S = ReadCrc(F(n + ".crc"), out p.Tb); p.Hi = p.S.Count; return p;
  }
  static byte[] Read(FileStream f, Sample s) { var b = new byte[s.Size]; f.Position = s.Pos; int o = 0, n; while (o < b.Length && (n = f.Read(b, o, b.Length - o)) > 0) o += n; return b; }
  // 0: 이어 붙이기 시작점으로 못 씀, 1: 깨끗한 시작점, 2: HEVC CRA (BLA 로 바꿔 붙인다)
  int EntryKind(FileStream f, Sample s) {
    if (!s.Key) return 0; if (vcodec != "h264" && vcodec != "hevc") return 1;
    var b = Read(f, s);
    foreach (var q in Nal.Split(b, b.Length)) { int t = Nal.Type(vcodec, b[q[0]]); if (vcodec == "h264") { if (t == 5) return 1; if (t == 1) return 0;   // 열린 GOP 의 I 프레임에서 이으면 참조가 깨진다(시험 opengop)
      } else { if (t == 19 || t == 20) return 1; if (t >= 16 && t <= 18 || t == 21) return 2; if (t < 16) return 0; } }
    return 0;
  }
  // 키프레임 위치: 뒤쪽(out) 자리에서 되짚는 것은 필요 없다. 꺼낸 패킷 안에서 모두 정한다.
  double[] Around(Media m, double at, double span) {   // at 근처 프레임 시각들 (정렬)
    double[] r = null;
    foreach (double back in Back) { r = Around(m, Math.Max(m.Start - 1, at - 0.5 - back), at + span, true); if (r.Length > 0 && r[0] <= at || at - 0.5 - back <= m.Start) break; }
    return r;
  }
  double[] Around(Media m, double s, double e, bool raw) {
    var j = Tool.ProbeJson(new[] { "-select_streams", "" + m.Video.Index, "-show_entries", "packet=pts_time", "-read_intervals", U.N(s) + "%" + U.N(e), m.Path }, Cancel);
    return U.Arr(U.Get(j, "packets")).Select(x => U.Get(U.Obj(x), "pts_time")).Where(x => x != null).Select(x => U.D(x)).OrderBy(x => x).ToArray();
  }
  double Snap(Media m, double t, bool end) {   // 구간 끝을 실제 프레임 시각에 맞춘다 (절대 시각)
    double at = t + m.Start, eps = m.Frame * 0.3;
    if (m.Video == null) return at;
    if (!end && t <= eps) return Math.Min(at, FirstFrame(m));
    if (end && t >= m.Duration - eps) return m.Start + m.Duration;
    var p = Around(m, at, 1.5); foreach (var x in p) if (x >= at - eps) return x;
    return at;
  }
  readonly Dictionary<string, double> firsts = new Dictionary<string, double>();
  double FirstFrame(Media m) {
    lock (firsts) { double v; if (firsts.TryGetValue(m.Path, out v)) return v; }
    var p = Around(m, m.Start, 0.5); double r = p.Length > 0 ? p[0] : m.Start; lock (firsts) firsts[m.Path] = r; return r;
  }

  // ------------------------------------------------------------ 인코더
  static readonly Dictionary<string, bool> hw = new Dictionary<string, bool>();
  bool Works(string enc) {
    lock (hw) { bool v; if (hw.TryGetValue(enc, out v)) return v; }
    bool ok; try { Tool.FFmpeg(new[] { "-f", "lavfi", "-i", "color=s=640x360:r=30:d=0.2", "-c:v", enc, "-f", "null", "-" }, tmp, Cancel, null); ok = true; } catch (CutError) { ok = false; }
    lock (hw) hw[enc] = ok; return ok;
  }
  string PickEncoder() {
    var soft = O.Codec == "hevc" ? "libx265" : O.Codec == "av1" ? "libsvtav1" : "libx264";
    if (O.Engine == "cpu") return soft;
    foreach (var e in new[] { "nvenc", "qsv", "amf" }) if ((O.Engine == "auto" || O.Engine == e) && Works(O.Codec + "_" + e)) return O.Codec + "_" + e;
    if (O.Engine != "auto") Note("고른 그래픽카드 인코더를 쓸 수 없어 CPU로 만들었습니다"); return soft;
  }
  static bool Known(string x) { return x.Length > 0 && x != "unknown" && x != "reserved"; }
  static string Matrix(Track v) { return !Yuv(v) ? "bt709" : Known(v.Space) ? v.Space : v.W >= 1280 || v.H > 576 ? "bt709" : "smpte170m"; }   // 표시가 없으면 재생기처럼 크기로 정한다
  static bool Yuv(Track v) { return v.Space != "gbr" && !new[] { "gbr", "rgb", "bgr", "0rgb", "0bgr", "argb", "abgr", "pal8", "bayer" }.Any(x => v.PixFmt.StartsWith(x)); }
  string ColorTag() {   // 결과의 색 표시. 머리말과 프레임이 같은 값을 쓴다
    var v = main.Video; bool up = O.Upscale.Length > 0;
    if (Hdr(v) && OutTrc.Length == 0) return "setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709";
    if (up) return "setparams=range=tv:colorspace=bt709:color_primaries=" + (Known(v.Prim) ? v.Prim : "bt709") + ":color_trc=" + (Known(v.Trc) ? v.Trc : "bt709");
    if (!Yuv(v)) return ""; return "setparams=colorspace=" + Matrix(v) + (v.Range == "tv" || v.Range == "pc" ? ":range=" + v.Range : "") + (Known(v.Prim) ? ":color_primaries=" + v.Prim : "") + (Known(v.Trc) ? ":color_trc=" + v.Trc : "");
  }
  void Color(List<string> a, Track v) {
    Action<string, string> put = (k, x) => { if (x.Length > 0 && x != "unknown" && x != "reserved") { a.Add(k); a.Add(x); } };
    if (!Yuv(v)) { put("-color_range", "tv"); put("-colorspace", "bt709"); return; }   // RGB 원본은 YUV 로 바꿔 담는다
    put("-color_range", v.Range == "pc" ? "pc" : "tv"); put("-colorspace", Matrix(v));   // 늘 정해 두어야 규격이 다른 파일도 여기에 맞춰진다
    put("-color_trc", v.Trc); put("-color_primaries", v.Prim);
  }
  List<string> MatchArgs(Track v) {   // 원본과 같은 규격 (자른 자리용, 화질 우선)
    var a = new List<string>(); string pf = v.PixFmt == "yuvj420p" ? "yuv420p" : v.PixFmt;
    if (v.Codec == "h264") {
      var pr = v.Profile.Contains("Baseline") ? "baseline" : v.Profile == "Main" ? "main" : v.Profile.StartsWith("High 10") ? "high10" : v.Profile.StartsWith("High 4:2:2") ? "high422" : v.Profile.StartsWith("High 4:4:4") ? "high444" : "high";
      a.AddRange(new[] { "-c:v", "libx264", "-preset", "medium", "-crf", "13", "-profile:v", pr, "-pix_fmt", pf, "-x264-params", "sps-id=" + newSps + ":keyint=600:scenecut=0:open-gop=0:ref=3" + (pr == "baseline" ? "" : ":bframes=2") });
      if (v.Level > 9) { a.Add("-level"); a.Add(U.N(v.Level / 10.0)); }
    } else if (v.Codec == "hevc") a.AddRange(new[] { "-c:v", "libx265", "-preset", "medium", "-crf", "14", "-pix_fmt", pf, "-x265-params", "log-level=error:repeat-headers=1:open-gop=0:keyint=600:scenecut=0:bframes=3" });
    else if (v.Codec == "vp9") a.AddRange(new[] { "-c:v", "libvpx-vp9", "-crf", "16", "-b:v", "0", "-cpu-used", "4", "-row-mt", "1", "-pix_fmt", pf });
    else a.AddRange(new[] { "-c:v", "libsvtav1", "-preset", "8", "-crf", "18", "-pix_fmt", pf });
    Color(a, v); return a;
  }
  int VideoKbps;
  List<string> EncodeArgs() {
    var e = encoderName; int q = O.Quality; var a = new List<string> { "-c:v", e }; bool vbr = VideoKbps > 0; var k = VideoKbps + "k";
    if (e == "libx264") a.AddRange(new[] { "-preset", "medium" }); else if (e == "libx265") a.AddRange(new[] { "-preset", "medium", "-x265-params", "log-level=error:open-gop=0" }); else if (e == "libsvtav1") a.AddRange(new[] { "-preset", "7" });
    else if (e.EndsWith("nvenc")) a.AddRange(new[] { "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-spatial-aq", "1" });
    if (vbr) a.AddRange(new[] { "-b:v", k, "-maxrate", (int)(VideoKbps * 1.5) + "k", "-bufsize", VideoKbps * 2 + "k" });
    else if (e == "libsvtav1") a.AddRange(new[] { "-crf", "" + (q + 8) }); else if (e.StartsWith("lib")) a.AddRange(new[] { "-crf", "" + q });
    else if (e.EndsWith("nvenc")) a.AddRange(new[] { "-cq", "" + (e.StartsWith("av1") ? q + 8 : q), "-b:v", "0" });
    else if (e.EndsWith("qsv")) a.AddRange(new[] { "-global_quality", "" + q }); else a.AddRange(new[] { "-rc", "cqp", "-qp_i", "" + q, "-qp_p", "" + (q + 2) });
    a.AddRange(new[] { "-pix_fmt", e.EndsWith("qsv") ? (Deep ? "p010le" : "nv12") : Deep ? (e.EndsWith("nvenc") || e.EndsWith("amf") ? "p010le" : "yuv420p10le") : "yuv420p", "-g", "" + (int)Math.Max(12, Math.Round(OutFps * 2)) });
    if (e.StartsWith("h264") || e == "libx264") { a.Add("-profile:v"); a.Add("high"); }
    if (Hdr(main.Video) && OutTrc.Length == 0) a.AddRange(new[] { "-color_range", "tv", "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709" }); else Color(a, main.Video); return a;
  }
  bool Deep { get { return O.Codec != "h264" && main.Video.PixFmt.Contains("10"); } }
  double OutFps { get { return O.Fps > 0 ? O.Fps : main.Video.Fps > 0 ? main.Video.Fps : 30; } }
  int outW, outH;
  static int Even(double v) { return Math.Max(2, (int)Math.Round(v / 2) * 2); }
  void PlanSize() {
    var v = main.Video; double w = v.W, h = v.H; var sar = v.Sar.Split(':'); double sr = U.D(sar[0]) / Math.Max(1, U.D(sar[1]));
    if (O.Crop.StartsWith("f:")) { var c = O.Crop.Split(':'); double cw = U.D(c[3]), ch = U.D(c[4]); w *= main.Turned ? ch : cw; h *= main.Turned ? cw : ch; } else if (O.Crop.Length > 0) { var c = O.Crop.Split(':'); w = U.D(c[0]); h = U.D(c[1]); if (main.Turned) { double x = w; w = h; h = x; } }
    w *= sr; bool swap = main.Turned ^ (O.Rotate % 180 != 0); if (swap) { double x = w; w = h; h = x; }
    if (O.Aspect.Length > 0) { var q = O.Aspect.Split(':'); double p = U.D(q[0]) / Math.Max(1, U.D(q[1])), side = Math.Min(w, h); if (p > 0.1 && p < 10) { w = p >= 1 ? side * p : side; h = p >= 1 ? side : side / p; } }
    double k = 1; if (O.Upscale.Length > 0) k = O.UpscaleX; else if (O.Height > 0) k = O.Height / Math.Min(w, h);
    outW = Even(w * k); outH = Even(h * k);
  }
  string Fit(int w, int h) { return "scale='if(eq(sar,1),iw,trunc(iw*sar/2)*2)':ih,setsar=1,scale=" + w + ":" + h + ":force_original_aspect_ratio=decrease:flags=lanczos,pad=" + w + ":" + h + ":(ow-iw)/2:(oh-ih)/2,setsar=1"; }
  // 결과 화면에 맞추기. 비율을 고르면 가득 채우거나 흐린 배경을 깐다
  string Frame(int w, int h, Seg s, double at) {
    if (O.Aspect.Length == 0 || O.Fill == "black") return Fit(w, h); var pre = "scale='if(eq(sar,1),iw,trunc(iw*sar/2)*2)':ih,setsar=1,";
    if (O.Fill == "crop") { var f = s == null || O.Rotate != 0 || O.Flip || O.Crop.Length > 0 ? null : Fx.FirstOrDefault(x => x.Kind == "focus" && x.Src == s.Src); return pre + "scale=" + w + ":" + h + ":force_original_aspect_ratio=increase:flags=lanczos,crop=" + w + ":" + h + ":x='" + (f != null ? global::Fx.Focus(f, at) : "(iw-ow)*" + U.N(O.CropX)) + "':y='(ih-oh)*" + U.N(O.CropY) + "',setsar=1"; }
    string a = Name("b"), b = Name("b"), c = Name("b"), d = Name("b"); int sw = Even(w / 6.0), sh = Even(h / 6.0);
    return pre + "split[" + a + "][" + b + "];[" + a + "]scale=" + sw + ":" + sh + ":force_original_aspect_ratio=increase,crop=" + sw + ":" + sh + ",gblur=sigma=" + U.N(Math.Min(sw, sh) / 14.0) + ":steps=2,scale=" + w + ":" + h + ":flags=bicubic,setsar=1[" + c + "];[" + b + "]scale=" + w + ":" + h + ":force_original_aspect_ratio=decrease:flags=lanczos,setsar=1[" + d + "];[" + c + "][" + d + "]overlay=(W-w)/2:(H-h)/2:format=auto,setsar=1";
  }
  // 색 보정. HDR 로 내보낼 때는 쓰지 않는다
  string Tint() {
    if (O.Bright == 0 && O.Contrast == 0 && O.Sat == 0) return ""; if (OutTrc.Length > 0) { Note("HDR로 저장할 때는 색 보정을 넣지 않았습니다"); return ""; }
    return "eq=brightness=" + U.N(O.Bright * 0.25) + ":contrast=" + U.N(1 + O.Contrast * 0.5) + ":saturation=" + U.N(1 + O.Sat);
  }
  // ---- 꾸미기
  class Dress { public Seg S; public double A, B, In, Out; public string Color = "black"; }   // 구간의 절대 시각과 앞뒤에서 어두워지는 길이
  readonly Dictionary<string, string> files = new Dictionary<string, string>();
  string FileOf(Fx f) { lock (files) { string n; if (files.TryGetValue(f.File, out n)) return n; if (!File.Exists(f.File)) throw new CutError("넣을 그림을 찾을 수 없습니다: " + f.File); using (var x = System.Security.Cryptography.SHA256.Create()) n = "img" + BitConverter.ToString(x.ComputeHash(Encoding.UTF8.GetBytes(f.File + File.GetLastWriteTimeUtc(f.File).Ticks))).Replace("-", "").Substring(0, 16) + ".png"; if (!File.Exists(F(n))) { var part = "p" + Guid.NewGuid().ToString("N").Substring(0, 8) + ".png"; Tool.FFmpeg(new[] { "-i", f.File, "-frames:v", "1", "-pix_fmt", "rgba", part }, tmp, Cancel, null); try { File.Move(F(part), F(n)); } catch (IOException) { if (!File.Exists(F(n))) throw; } } files[f.File] = n; return n; } }
  List<Fx> Dressed(Seg s, double a, double b, Media m, bool stamp) { return s == null ? new List<Fx>() : Fx.Where(f => (stamp ? f.Stamp : f.Region) && f.On(s.Src, a - m.Start, b - m.Start)).ToList(); }
  string FxGraph(Media m, Seg s, double a, double b, int w, int h, bool stamp, Track color, bool hdr) { return global::Fx.Graph(Dressed(s, a, b, m, stamp), a - m.Start, m.Frame * 0.3, w, h, stamp, hdr, Matrix(color), color.Range == "pc", FileOf, () => Name("f")); }
  static string Fades(Dress d, double a, double b) {
    if (d == null) return ""; var r = new List<string>(); if (d.In > 0 && a < d.A + d.In) r.Add("fade=t=in:st=" + U.N(d.A - a) + ":d=" + U.N(d.In) + ":color=" + d.Color); if (d.Out > 0 && b > d.B - d.Out) r.Add("fade=t=out:st=" + U.N(d.B - d.Out - a) + ":d=" + U.N(d.Out) + ":color=" + d.Color); return string.Join(",", r.ToArray());
  }
  // 다시 만들어야 하는 자리들(절대 시각)
  List<double[]> Touched(Media m, double a, double b, Dress d) {
    var r = Dressed(d.S, a, b, m, false).Concat(Dressed(d.S, a, b, m, true)).Select(f => new[] { Math.Max(a, f.A + m.Start), Math.Min(b, f.B + m.Start) }).ToList(); if (d.In > 0) r.Add(new[] { a, Math.Min(b, a + d.In) }); if (d.Out > 0) r.Add(new[] { Math.Max(a, b - d.Out), b });
    var o = new List<double[]>(); foreach (var x in r.OrderBy(x => x[0])) { x[0] = x[0] <= a + m.Frame ? a : Snap(m, x[0] - m.Start, false); x[1] = x[1] >= b - m.Frame ? b : Snap(m, x[1] - m.Start, false); if (x[1] <= x[0]) continue; if (o.Count > 0 && x[0] <= o[o.Count - 1][1] + 0.5) o[o.Count - 1][1] = Math.Max(o[o.Count - 1][1], x[1]); else o.Add(x); } return o;
  }

  string PreFilters() {   // 회전(자동)이 끝난 화면 기준
    var f = new List<string>(); if (main.Video != null && O.Crop.Length > 0) { if (O.Crop.StartsWith("f:")) { var c = O.Crop.Split(':'); f.Add("crop=w='max(4,trunc(iw*" + c[3] + "/2)*2)':h='max(4,trunc(ih*" + c[4] + "/2)*2)':x='iw*" + c[1] + "':y='ih*" + c[2] + "'"); } else f.Add("crop=" + O.Crop); }
    if (O.Rotate == 90) f.Add("transpose=1"); else if (O.Rotate == 180) f.Add("hflip,vflip"); else if (O.Rotate == 270) f.Add("transpose=2");
    if (O.Flip) f.Add("hflip"); return string.Join(",", f.ToArray());
  }
  static bool Interlaced(Track v) { return v.FieldOrder == "tt" || v.FieldOrder == "bb" || v.FieldOrder == "tb" || v.FieldOrder == "bt"; }

  public static bool Loose(Media m) { return m.Format.Contains("mpeg") || m.Format == "asf" || m.Format == "flv" || m.Format == "avi"; }
  Piece Encode(Media m, double a, double b, bool match, double outAt, List<Cue> burn, Action<double> tick, Dress d = null) {
    for (int k = Loose(m) ? 1 : 0; ; k++) {
      var p = Encode(m, a, b, match, outAt, burn, tick, 0.5 + Back[k], d);
      if (k == 3 || a - m.Start - 0.5 - Back[k] <= 0 || p.S.Count > 0 && p.S.Min(x => x.Time) <= Math.Max(m.Frame, 1 / OutFps) * 1.5) return p;
      Drop(p);
    }
  }
  Piece Encode(Media m, double a, double b, bool match, double outAt, List<Cue> burn, Action<double> tick, double pre, Dress d) {
    double sp = d == null ? 1 : d.S.Speed; Seg seg = d == null ? null : d.S; var n = Name("e"); var v = m.Video; var g = new List<string>(); double ss = a - m.Start - pre;
    if (ss > 0) { g.Add("-ss"); g.Add(U.N(ss)); }
    bool fit = match && m != main && !Same(m, main); if (match && !fit) g.Add("-noautorotate");
    g.AddRange(new[] { "-copyts", "-t", U.N(b - a + Math.Min(pre, a - m.Start + 1) + 2), "-i", m.Path, "-map", "0:" + v.Index, "-an", "-sn" });
    double e = m.Frame * 0.3; var vf = new List<string> { "trim=start=" + U.N(a - e) + ":end=" + U.N(b - e), "setpts=PTS-" + U.N(a) + "/TB" }; if (Yuv(v) && !Known(v.Space)) vf.Add("setparams=colorspace=" + Matrix(v));   // 표시가 없는 프레임은 다른 규격으로 잘못 바뀐다
    var fades = Fades(d, a, b); int uw = m.Turned ? v.H : v.W, uh = m.Turned ? v.W : v.H;   // 바로 세운 화면
    if (match) {
      var mv = main.Video;
      if (!fit && (Dressed(seg, a, b, m, false).Count > 0 || Dressed(seg, a, b, m, true).Count > 0)) {
        int rv = (((int)Math.Round(v.Rotation) % 360) + 360) % 360; if (rv == 90) vf.Add("transpose=2"); else if (rv == 180) vf.Add("hflip,vflip"); else if (rv == 270) vf.Add("transpose=1");
        foreach (bool st in new[] { false, true }) { var g1 = FxGraph(m, seg, a, b, uw, uh, st, v, Hdr(v)); if (g1.Length > 0) vf.Add(g1); }
        if (rv == 90) vf.Add("transpose=1"); else if (rv == 180) vf.Add("hflip,vflip"); else if (rv == 270) vf.Add("transpose=2");
      }
      if (fit) {   // 바로 세운 화면을 기준 영상에 맞춘 뒤, 기준 영상이 저장된 방향으로 다시 눕힌다
        Note("규격이 다른 파일은 기준 영상에 맞춰 고화질로 다시 만들었습니다"); if (Interlaced(v)) vf.Add("bwdif=mode=send_frame"); var g2 = FxGraph(m, seg, a, b, uw, uh, false, v, Hdr(v)); if (g2.Length > 0) vf.Add(g2); var tone = Tone(v, Hdr(mv) ? mv.Trc : ""); if (tone.Length > 0) vf.Add(tone);
        var sq = mv.Sar.Split(':'); double sr = U.D(sq[0]) / Math.Max(1, U.D(sq[1])); if (sr <= 0) sr = 1; int dw = Even(mv.W * sr), dh = mv.H; vf.Add(main.Turned ? Fit(dh, dw) : Fit(dw, dh)); var g3 = FxGraph(m, seg, a, b, main.Turned ? dh : dw, main.Turned ? dw : dh, true, mv, Hdr(mv)); if (g3.Length > 0) vf.Add(g3);
        int ro = (((int)Math.Round(mv.Rotation) % 360) + 360) % 360; if (ro == 90) vf.Add("transpose=1"); else if (ro == 180) vf.Add("hflip,vflip"); else if (ro == 270) vf.Add("transpose=2");
        vf.Add("scale=" + mv.W + ":" + mv.H + ",setsar=" + mv.Sar.Replace(':', '/'));
      }
      if (fades.Length > 0) vf.Add(fades); if (sp != 1) vf.Add("setpts=PTS/" + U.N(sp) + ",fps=" + U.N(mv.Fps > 0 ? mv.Fps : 30));
      g.AddRange(new[] { "-vf", string.Join(",", vf.ToArray()), "-fps_mode", "passthrough", "-enc_time_base", sp != 1 ? "1:90000" : "demux" }); g.AddRange(MatchArgs(mv));
    } else {
      if (Interlaced(v)) { vf.Add("bwdif=mode=send_frame"); Note("비월 주사 영상이라 줄무늬를 없애고 저장했습니다"); }
      var g4 = FxGraph(m, seg, a, b, uw, uh, false, v, Hdr(v)); if (g4.Length > 0) vf.Add(g4);
      if (O.Stab) {
        var pass = new List<string>(); foreach (var q in g) { if (q == "-an") break; pass.Add(q); } var first = vf.Where(x => x != g4).ToList(); first.Add("vidstabdetect=shakiness=6:accuracy=12:result=" + n + ".trf"); pass.AddRange(new[] { "-an", "-sn", "-vf", string.Join(",", first.ToArray()), "-f", "null", "-" }); Tool.FFmpeg(pass, tmp, Cancel, null); vf.Add("vidstabtransform=input=" + n + ".trf:smoothing=18:optzoom=1:interpol=bicubic,unsharp=5:5:0.4:3:3:0");
      }
      var turn = PreFilters(); if (turn.Length > 0) vf.Add(turn);
      var tone = Tone(v, OutTrc); if (tone.Length > 0) vf.Add(tone); if (Hdr(v) && OutTrc.Length == 0) Note("HDR 영상을 일반 화면 색으로 바꿨습니다 (HDR 유지는 H.265·AV1)");
      vf.Add(Frame(outW, outH, seg, a - m.Start)); var tint = Tint(); if (tint.Length > 0) vf.Add(tint);
      var g5 = FxGraph(m, seg, a, b, outW, outH, true, Hdr(v) && OutTrc.Length == 0 ? Sdr : main.Video, OutTrc.Length > 0); if (g5.Length > 0) vf.Add(g5); if (fades.Length > 0) vf.Add(fades);
      if (O.Speed * sp != 1) vf.Add("setpts=PTS/" + U.N(O.Speed * sp));
      vf.Add("fps=" + U.N(OutFps));
      if (burn != null && burn.Count > 0) { AssFile.Write(F(n + ".ass"), burn, outW, outH, O.SubStyle, O.SubPos, OutTrc.Length > 0); vf.Add("ass=" + n + ".ass"); }
      g.AddRange(new[] { "-vf", string.Join(",", vf.ToArray()), "-fps_mode", "passthrough", "-enc_time_base", "1:90000" }); g.AddRange(EncodeArgs());
    }
    if ((match ? main.Video.Codec : O.Codec) == "av1") { g.Add("-bsf:v"); g.Add("av1_metadata=td=remove"); }
    g.AddRange(new[] { "-f", "tee", Tee(n) });
    Tool.FFmpeg(g, tmp, Cancel, tick);
    var p = new Piece { Raw = F(n + ".raw"), Shift = outAt }; p.S = ReadCrc(F(n + ".crc"), out p.Tb); p.Hi = p.S.Count; return p;
  }
  static readonly Track Sdr = new Track { PixFmt = "yuv420p", Space = "bt709", Range = "tv", W = 1920, H = 1080 };
  string OutTrc { get { return O.Codec != "h264" && O.Upscale.Length == 0 && Hdr(main.Video) ? main.Video.Trc : ""; } }
  static string Tone(Track v, string trc) {   // trc: 결과의 HDR 방식, 빈 글이면 일반 색
    if (Hdr(v) && trc.Length == 0) return "zscale=t=linear:npl=100,format=gbrpf32le,tonemap=hable:desat=0,zscale=p=bt709:t=bt709:m=bt709:r=tv,format=yuv420p";
    if (trc.Length == 0 || v.Trc == trc) return ""; bool known = v.Space.Length > 0 && v.Space != "unknown";
    return "zscale=" + (Hdr(v) ? "npl=1000" : "npl=203:tin=bt709:pin=bt709" + (known ? "" : ":min=bt709")) + ":t=" + trc + ":p=bt2020:m=bt2020nc:r=tv,format=yuv420p10le";
  }
  static bool Hdr(Track v) { return v.Trc == "smpte2084" || v.Trc == "arib-std-b67"; }
  public static bool Copies(Media m) { var v = m.Video; return SmartCodecs.Contains(v.Codec) && !Interlaced(v) && v.PixFmt.Length > 0 && Yuv(v); }   // 원본 그대로 옮길 수 있는 영상
  public static Media MainOf(List<Seg> segs, List<Media> all) { return segs.GroupBy(s => { var v = all[s.Src].Video; return v.Codec + v.W + "x" + v.H + v.PixFmt + v.Sar + v.Rotation + v.Trc; }).OrderByDescending(g => g.Sum(s => s.Len)).Select(g => all[g.First().Src]).First(); }
  public static bool Same(Media x, Media y) {
    var a = x.Video; var b = y.Video;
    return a.Codec == b.Codec && a.W == b.W && a.H == b.H && a.PixFmt == b.PixFmt && a.Sar == b.Sar && a.Rotation == b.Rotation && a.Trc == b.Trc && !Interlaced(a);
  }

  // 무손실 구간: 앞 조각(인코딩) + 가운데(원본) + 뒤 조각(인코딩)
  List<Piece> Smart(Media m, double a, double b, double outAt, Dress d) {
    if (d.S.Speed != 1 || !Same(m, main)) return new List<Piece> { Encode(m, a, b, true, outAt, null, null, d) };
    var hit = Touched(m, a, b, d); if (hit.Count == 0) return Smart(m, a, b, outAt); var r = new List<Piece>(); double at = a;
    foreach (var x in hit) { if (x[0] > at + m.Frame * 0.5) r.AddRange(Smart(m, at, x[0], outAt + at - a)); for (double p = x[0]; p < x[1] - m.Frame * 0.5; ) { double q = x[1] - p <= 75 ? x[1] : Snap(m, p + 60 - m.Start, false); r.Add(Encode(m, p, q, true, outAt + p - a, null, null, d)); p = q; } at = x[1]; }
    if (b > at + m.Frame * 0.5) r.AddRange(Smart(m, at, b, outAt + at - a)); return r;
  }
  List<Piece> Smart(Media m, double a, double b, double outAt) {
    var r = new List<Piece>(); double eps = m.Frame * 0.3; Track v = m.Video;
    if (!Same(m, main)) { r.Add(Encode(m, a, b, true, outAt, null, null)); return r; }
    var p = Extract(m, v, a, b); int s = -1, e = p.S.Count, kind = 0;
    using (var f = File.OpenRead(p.Raw)) {
      for (int i = 0; i < p.S.Count; i++) if (p.S[i].Time >= a - eps && p.S[i].Key && (kind = EntryKind(f, p.S[i])) > 0) { s = i; break; }
      if (s >= 0) {
        for (int i = s; i < p.S.Count; i++) if (p.S[i].Time < p.S[s].Time - eps) p.Skip.Add(i);
        bool past = false; for (int i = s; i < p.S.Count; i++) if (p.S[i].Time >= b - eps) past = true;
        if (past) {
          // 뒤에서부터: 그 앞까지의 모든 프레임이 구간 안에 있고, 거기서 다시 시작할 수 있는 키프레임
          e = s; double hi = double.MinValue;
          for (int i = s; i < p.S.Count; i++) { if (i > s && p.S[i].Key && hi < b - eps) e = i; if (!p.Skip.Contains(i)) hi = Math.Max(hi, p.S[i].Time); }
          if (hi < b - eps) e = p.S.Count;
        }
      }
    }
    if (s < 0 || e <= s) { Drop(p); r.Add(Encode(m, a, b, true, outAt, null, null)); return r; }
    double head = p.S[s].Time, tail = double.MaxValue; for (int i = e; i < p.S.Count; i++) if (!p.Skip.Contains(i)) tail = Math.Min(tail, p.S[i].Time);
    if (head > a + eps) r.Add(Encode(m, a, head, true, outAt, null, null));
    p.Lo = s; p.Hi = e; p.Shift = outAt - a; p.Cra = kind == 2; r.Add(p);
    if (tail < b - eps) r.Add(Encode(m, tail, b, true, outAt + tail - a, null, null));
    return r;
  }
  void Drop(Piece p) { try { File.Delete(p.Raw); File.Delete(Path.ChangeExtension(p.Raw, ".crc")); } catch { } }

  // ------------------------------------------------------------ 업스케일 (Real-ESRGAN, 조각마다)
  Piece Upscaled(Media m, double a, double b, double outAt, List<Cue> burn, Dress d) {
    double sp = d.S.Speed; int uw = m.Turned ? m.Video.H : m.Video.W, uh = m.Turned ? m.Video.W : m.Video.H;
    var n = Name("u"); string di = F(n + "i"), dO = F(n + "o"); Directory.CreateDirectory(di); Directory.CreateDirectory(dO);
    double back = Loose(m) ? 15 : 0.5, ss = a - m.Start - back, e = m.Frame * 0.3; var g = new List<string>(); if (ss > 0) { g.Add("-ss"); g.Add(U.N(ss)); }
    var vf = "trim=start=" + U.N(a - e) + ":end=" + U.N(b - e) + ",setpts=PTS-" + U.N(a) + "/TB"; if (Yuv(m.Video) && !Hdr(m.Video) && !Known(m.Video.Space)) vf += ",setparams=colorspace=" + Matrix(m.Video); var g1 = FxGraph(m, d.S, a, b, uw, uh, false, m.Video, Hdr(m.Video)); if (g1.Length > 0) vf += "," + g1; var pre = PreFilters(); if (pre.Length > 0) vf += "," + pre;
    if (Interlaced(m.Video)) vf += ",bwdif=mode=send_frame"; if (Hdr(m.Video)) vf += "," + Tone(m.Video, ""); vf += "," + Frame(Even((double)outW / O.UpscaleX), Even((double)outH / O.UpscaleX), d.S, a - m.Start); var tint = Tint(); if (tint.Length > 0) vf += "," + tint; vf += ",fps=" + U.N(OutFps);
    g.AddRange(new[] { "-copyts", "-t", U.N(b - a + back + 2), "-i", m.Path, "-map", "0:" + m.Video.Index, "-vf", vf, "-fps_mode", "passthrough", "-compression_level", "1", Path.Combine(n + "i", "%06d.png") });
    Tool.FFmpeg(g, tmp, Cancel, null);
    var err = new StringBuilder(); bool real = O.Upscale == "real"; var x = Path.GetDirectoryName(Tool.Upscaler);
    int rc = Tool.Run(Tool.Upscaler, new[] { "-i", di, "-o", dO, "-n", real ? "realesrgan-x4plus" : "realesr-animevideov3", "-s", real ? "4" : "" + O.UpscaleX, "-m", Path.Combine(x, "models"), "-f", "png" }, x, Cancel, null, null, err);
    int made = Directory.GetFiles(dO).Length; if (rc != 0 || made == 0 || made != Directory.GetFiles(di).Length) throw new CutError("화질 키우기를 끝내지 못했습니다. " + Tool.Tail(err.ToString()));
    var h = new List<string> { "-framerate", U.N(OutFps), "-i", Path.Combine(n + "o", "%06d.png") }; var f2 = Fit(outW, outH) + ",scale=out_color_matrix=bt709:out_range=tv,format=" + (Deep ? "yuv420p10le" : "yuv420p"); var g2 = FxGraph(m, d.S, a, b, outW, outH, true, Sdr, false); if (g2.Length > 0) f2 += "," + g2; var fd = Fades(d, a, b); if (fd.Length > 0) f2 += "," + fd; if (O.Speed * sp != 1) f2 += ",setpts=PTS/" + U.N(O.Speed * sp) + ",fps=" + U.N(OutFps);
    if (burn != null && burn.Count > 0) { AssFile.Write(F(n + ".ass"), burn, outW, outH, O.SubStyle, O.SubPos, false); f2 += ",ass=" + n + ".ass"; }
    f2 += "," + ColorTag(); h.AddRange(new[] { "-map", "0:v:0", "-vf", f2, "-fps_mode", "passthrough", "-enc_time_base", "1:90000" }); h.AddRange(EncodeArgs()); if (O.Codec == "av1") h.AddRange(new[] { "-bsf:v", "av1_metadata=td=remove" }); h.AddRange(new[] { "-f", "tee", Tee(n) });
    Tool.FFmpeg(h, tmp, Cancel, null);
    foreach (var dd in new[] { di, dO }) { foreach (var q in Directory.GetFiles(dd)) File.Delete(q); Directory.Delete(dd); }
    var p = new Piece { Raw = F(n + ".raw"), Shift = outAt }; p.S = ReadCrc(F(n + ".crc"), out p.Tb); p.Hi = p.S.Count; return p;
  }

  // ------------------------------------------------------------ 머리말
  readonly Dictionary<string, List<byte[]>> sets = new Dictionary<string, List<byte[]>>();
  bool inBand;
  void Template() {
    var t = F("tmpl.mp4"); var a = new List<string>();
    if (smart) { a.AddRange(new[] { "-i", main.Path, "-map", "0:" + main.Video.Index, "-c", "copy", "-frames:v", "1", "-an", "-strict", "-2", t }); Tool.FFmpeg(a, tmp, Cancel, null); }
    else {
      a.AddRange(new[] { "-f", "lavfi", "-i", "color=s=" + outW + "x" + outH + ":r=" + U.N(OutFps) + ":d=0.4", "-enc_time_base", "1:90000" }); var ct = ColorTag(); if (ct.Length > 0) { a.Add("-vf"); a.Add("format=" + (Deep ? "yuv420p10le" : "yuv420p") + "," + ct); } a.AddRange(EncodeArgs());
      if (O.Codec == "hevc") { a.Add("-tag:v"); a.Add("hvc1"); } a.Add(t); Tool.FFmpeg(a, tmp, Cancel, null);
    }
    entry = Mp4Writer.StsdOf(t); File.Delete(t);
  }
  void Collect(Piece p) {   // 조각에 든 SPS/PPS 를 모은다
    if (vcodec != "h264") return;
    using (var f = File.OpenRead(p.Raw)) for (int i = p.Lo; i < p.Hi; i++) {
      if (!p.S[i].Key || p.Skip.Contains(i)) continue; var b = Read(f, p.S[i]);
      foreach (var q in Nal.Split(b, b.Length)) { int t = Nal.Type("h264", b[q[0]]); if (t == 5 || t == 1) break; if (t != 7 && t != 8) continue; var n = new byte[q[1]]; Buffer.BlockCopy(b, q[0], n, 0, n.Length);
        var k = t + ":" + Nal.Id("h264", t, n); List<byte[]> l; if (!sets.TryGetValue(k, out l)) sets[k] = l = new List<byte[]>(); if (!l.Any(x => x.SequenceEqual(n))) l.Add(n); }
    }
  }
  byte[] FinalEntry() {
    if (vcodec == "h264") {
      inBand = sets.Values.Any(l => l.Count > 1);   // 같은 번호에 다른 내용 → 프레임 안에 두는 방식(avc3)
      var sps = sets.Where(k => k.Key.StartsWith("7:")).OrderBy(k => k.Key).Select(k => k.Value[0]).ToList(); var pps = sets.Where(k => k.Key.StartsWith("8:")).Select(k => k.Value[0]).ToList();
      if (sps.Count == 0) throw new CutError("영상 머리말을 읽지 못했습니다.");
      return Mp4Writer.Patch(entry, inBand ? "avc3" : "avc1", "avcC", Mp4Writer.AvcC(sps, pps));
    }
    if (vcodec == "hevc" && smart) { inBand = true; return Mp4Writer.Patch(entry, "hev1", "", null); }
    return entry;
  }
  void Put(Mp4Writer w, Mp4Track t, Piece p) {
    bool nal = vcodec == "h264" || vcodec == "hevc"; var buf = new MemoryStream();
    using (var f = File.OpenRead(p.Raw)) for (int i = p.Lo; i < p.Hi; i++) {
      if (p.Skip.Contains(i)) continue; if ((i & 255) == 0) Cancel.Check();
      var s = p.S[i]; var b = Read(f, s); long pts = (long)Math.Round((s.Time + p.Shift) * scale);
      if (!nal) { w.Add(t, b, 0, b.Length, pts, s.Key); continue; }
      buf.SetLength(0);
      foreach (var q in Nal.Split(b, b.Length)) {
        int ty = Nal.Type(vcodec, b[q[0]]); if (ty == (vcodec == "h264" ? 9 : 35)) continue;
        if (Nal.Param(vcodec, ty) && !inBand) continue;
        if (p.Cra && i == p.Lo && ty == 21) b[q[0]] = (byte)(b[q[0]] & 0x81 | 18 << 1);   // 이어 붙인 CRA 는 BLA 로 (앞 화면을 버리지 않는 표준 방식)
        buf.WriteByte((byte)(q[1] >> 24)); buf.WriteByte((byte)(q[1] >> 16)); buf.WriteByte((byte)(q[1] >> 8)); buf.WriteByte((byte)q[1]); buf.Write(b, q[0], q[1]);
      }
      w.Add(t, buf.GetBuffer(), 0, (int)buf.Length, pts, s.Key);
    }
  }

  // ------------------------------------------------------------ 소리
  static readonly string[] CopyAudio = { "aac", "mp3", "ac3", "eac3", "opus", "flac", "alac", "dts" };
  bool AudioTouched { get { return O.Music.Length > 0 || O.AudioShift != 0 || O.FadeJoin > 0 || O.FadeEnds > 0 || O.Speed != 1 || O.Loudness || O.Denoise || O.Fade || O.Volume != 1; } }
  readonly List<int> copied = new List<int>();   // body.mp4 에 그대로 옮긴 소리 번호
  bool M4a(List<Seg> segs, int k) { var c = Sources[segs[0].Src].Audio[k].Codec; return c == "aac" || c == "alac" || c == "ac3"; }
  bool CanCopy(List<Seg> segs, int k) {
    if (AudioTouched || (O.AudioFormat != "auto") || segs.Any(s => s.Speed != 1 || Fx.Any(f => f.Sound && f.On(s.Src, s.A, s.B)))) return false; Track t0 = null;
    foreach (int s in segs.Select(x => x.Src).Distinct()) {
      if (k >= Sources[s].Audio.Count) return false; var t = Sources[s].Audio[k]; if (!CopyAudio.Contains(t.Codec)) return false;
      if (t0 == null) t0 = t; else if (t.Codec != t0.Codec || t.Rate != t0.Rate || t.Channels != t0.Channels || t.Profile != t0.Profile) return false;
    }
    return true;
  }
  void CopyTrack(Mp4Writer w, List<Seg> segs, double[][] cut, double[] at, double total, int k) {
    var first = Sources[segs[0].Src].Audio[k]; var tm = F(Name("at") + ".mp4");
    Tool.FFmpeg(new[] { "-i", Sources[segs[0].Src].Path, "-map", "0:" + first.Index, "-c", "copy", "-frames:a", "3", "-strict", "-2", "-bsf:a", first.Codec == "aac" ? "aac_adtstoasc" : "null", tm }, tmp, Cancel, null);
    var t = new Mp4Track { Scale = first.Rate > 0 ? first.Rate : 48000, Entry = Mp4Writer.StsdOf(tm), Lang = first.Lang }; if (first.Codec == "opus") t.Scale = 48000; w.Tracks.Add(t);
    double pos = -1;
    for (int i = 0; i < segs.Count; i++) {
      var m = Sources[segs[i].Src]; var p = Extract(m, m.Audio[k], cut[i][0] - 0.2, cut[i][1] + 0.2); double end = at[i] + cut[i][1] - cut[i][0];
      using (var f = File.OpenRead(p.Raw)) {
        double unit = 0; for (int q = 0; q + 1 < p.S.Count && q < 8; q++) unit = Math.Max(unit, p.S[q + 1].Time - p.S[q].Time); if (unit <= 0 || unit > 0.5) unit = 0.024;
        // 이어 붙인 자리의 오차가 쌓이지 않게, 지금 소리 끝(pos)에 가장 가까운 패킷부터 고른다
        double want = pos < 0 ? at[i] : pos, src0 = cut[i][0] + (want - at[i]); int j = p.S.FindIndex(x => x.Time >= src0 - unit / 2); if (j < 0) { Drop2(f, p); continue; }
        double gap = p.S[j].Time - src0, basis = gap > unit ? cut[i][0] + (p.S[j].Time - cut[i][0]) : p.S[j].Time, start = gap > unit ? at[i] + p.S[j].Time - cut[i][0] : want;
        for (; j < p.S.Count; j++) {
          double o = start + p.S[j].Time - basis; if (o >= end - unit / 2) break;
          var b = Read(f, p.S[j]); w.Add(t, b, 0, b.Length, (long)Math.Round(o * t.Scale), true); pos = o + unit;
        }
        Drop2(f, p);
      }
    }
    t.End = (long)Math.Round(Math.Min(pos < 0 ? 0 : pos, total + 0.05) * t.Scale);
    if (t.Pts.Count == 0) w.Tracks.Remove(t);
  }
  void Drop2(FileStream f, Piece p) { f.Dispose(); Drop(p); }

  // PCM 으로 풀어 구간 길이에 표본 단위로 맞춘 뒤 하나로 잇는다. 이음매에는 3ms 물림을 줘 딱 소리를 막는다.
  string Pcm(List<Seg> segs, double[][] cut, double[] at, double total, int k, out int rate, out int ch) {
    var tr = segs.Select(s => k < Sources[s.Src].Audio.Count ? Sources[s.Src].Audio[k] : null).Where(x => x != null).ToList(); if (tr.Count == 0 && k == 0 && O.Music.Length > 0) tr.Add(new Track { Rate = 48000, Channels = 2 }); if (tr.Count == 0) { rate = 0; ch = 0; return null; }
    int R = tr.Max(x => x.Rate), H = Math.Min(8, tr.Max(x => x.Channels)); if (R < 8000) R = 48000; rate = R; ch = H; var o = F(Name("pcm") + ".f32"); long made = 0; int fb = H * 4;
    var parts = new string[segs.Count];
    Each(segs.Count, 3, i => {
      var m = Sources[segs[i].Src]; if (k >= m.Audio.Count) return; if (O.AudioFormat == "none") return; double a = cut[i][0] - O.AudioShift, b = cut[i][1] - O.AudioShift, back = Loose(m) ? 15 : 0.5, ss = a - m.Start - back; var n = Name("a") + ".f32"; var g = new List<string>(); if (ss > 0) { g.Add("-ss"); g.Add(U.N(ss)); }
      g.AddRange(new[] { "-copyts", "-t", U.N(b - a + back + 1.5), "-i", m.Path, "-map", "0:" + m.Audio[k].Index, "-af", "aresample=" + R + ":async=1:first_pts=" + (long)Math.Round(a * R) + ",atrim=start_pts=" + (long)Math.Round(a * R) + ":end_pts=" + (long)Math.Round(b * R) + ",asetpts=PTS-STARTPTS" + Tempo(segs[i].Speed), "-ac", "" + H, "-f", "f32le", n });
      Tool.FFmpeg(g, tmp, Cancel, null); parts[i] = F(n);
    });
    int fade = R * 3 / 1000;
    using (var w = new FileStream(o, FileMode.CreateNew)) for (int i = 0; i < segs.Count; i++) {
      double sp = segs[i].Speed; long end = (long)Math.Round((at[i] + (cut[i][1] - cut[i][0]) / sp) * R), need = end - made; var buf = new byte[fb * 4096]; long done = 0; var ms = Sources[segs[i].Src]; double aim = ms.Start + O.AudioShift - cut[i][0]; var hush = Fx.Where(f => f.Sound && f.On(segs[i].Src, cut[i][0] - ms.Start - O.AudioShift, cut[i][1] - ms.Start - O.AudioShift)).Select(f => new { S = (f.A + aim) / sp * R, E = (Math.Min(f.B, 1e8) + aim) / sp * R, Beep = f.Kind == "beep" }).ToList();
      double lim = need / 2.0, fin = Math.Max(fade, Math.Min(lim, (i > 0 ? O.FadeJoin : O.FadeEnds) * R)), fout = Math.Max(fade, Math.Min(lim, (i < segs.Count - 1 ? O.FadeJoin : O.FadeEnds) * R)); bool fi = i > 0 || O.FadeEnds > 0, fo = i < segs.Count - 1 || O.FadeEnds > 0;
      using (var f = parts[i] == null ? null : File.OpenRead(parts[i])) while (done < need) {
        int want = (int)Math.Min(4096, need - done), got = 0; if (f != null) { int c; while (got < want * fb && (c = f.Read(buf, got, want * fb - got)) > 0) got += c; } got -= got % fb; Array.Clear(buf, got, buf.Length - got);
        if (fi || fo || hush.Count > 0) for (int s = 0; s < want; s++) {
          long p = done + s; double v = 1, tone = 0; if (fi && p < fin) v = p / fin; if (fo && need - 1 - p < fout) v = Math.Min(v, (need - 1 - p) / fout);
          foreach (var q in hush) { double d = Math.Min(p - q.S, q.E - p) + fade; if (d < 0) continue; double z = Math.Min(1, d / fade); v *= 1 - z; if (q.Beep) tone += 0.16 * z * Math.Sin(2 * Math.PI * 1000 * p / R); }
          if (v < 1 || tone != 0) for (int c = 0; c < H; c++) { var x = BitConverter.GetBytes((float)(BitConverter.ToSingle(buf, s * fb + c * 4) * v + tone)); Buffer.BlockCopy(x, 0, buf, s * fb + c * 4, 4); } }
        w.Write(buf, 0, want * fb); done += want; if ((done & 0xFFFFF) == 0) Cancel.Check();
      }
      Cancel.Check(); made = end; if (parts[i] != null) File.Delete(parts[i]);
    }
    return o;
  }
  static string Tempo(double s) { var f = ""; if (s == 1) return f; while (s > 2) { f += ",atempo=2"; s /= 2; } while (s < 0.5) { f += ",atempo=0.5"; s /= 0.5; } return f + ",atempo=" + U.N(s); }
  // 배경음악: 모자라면 되풀이하고, 말이 나오면 음악을 낮춘다
  string Mix(string pcm, int rate, int ch, double len) {
    if (!File.Exists(O.Music)) throw new CutError("배경음악 파일을 찾을 수 없습니다."); var o = F(Name("mix") + ".f32"); var lay = ch == 1 ? "mono" : ch == 2 ? "stereo" : ch == 6 ? "5.1" : ch == 8 ? "7.1" : ch + "c"; double end = Math.Max(0, len - 2 * O.Speed);
    var g = "[1:a:0]aresample=" + rate + ",aformat=channel_layouts=" + lay + Tempo(1 / O.Speed) + ",volume=" + U.N(O.MusicDb) + "dB,atrim=end=" + U.N(len) + ",afade=t=in:d=0.5,afade=t=out:st=" + U.N(end) + ":d=" + U.N(Math.Min(len, 2 * O.Speed)) + ",asetpts=PTS-STARTPTS[m];[0:a]aformat=channel_layouts=" + lay + (O.Duck ? ",asplit[s][k];[m][k]sidechaincompress=threshold=0.02:ratio=8:attack=60:release=700[d];" : "[s];[m]anull[d];") + "[s][d]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.97:level=0[o]";
    Tool.FFmpeg(new[] { "-f", "f32le", "-ar", "" + rate, "-ac", "" + ch, "-i", pcm, "-stream_loop", "-1", "-i", O.Music, "-filter_complex", g, "-map", "[o]", "-ac", "" + ch, "-f", "f32le", o }, tmp, Cancel, null); File.Delete(pcm); return o;
  }
  string AudioFilter(string pcm, int rate, int ch, double len) {
    var f = new List<string>(); if (O.Denoise) f.Add("highpass=f=70,afftdn=nr=12:nf=-40:tn=1");
    if (O.Speed != 1) { double s = O.Speed; while (s > 2) { f.Add("atempo=2"); s /= 2; } while (s < 0.5) { f.Add("atempo=0.5"); s /= 0.5; } f.Add("atempo=" + U.N(s)); }
    if (O.Volume != 1) f.Add("volume=" + U.N(O.Volume));
    if (O.Loudness) {
      var err = new StringBuilder(); var pre = string.Join("", f.Select(x => x + ",").ToArray());
      Tool.Run(Tool.FF, new[] { "-hide_banner", "-nostdin", "-f", "f32le", "-ar", "" + rate, "-ac", "" + ch, "-i", pcm, "-af", pre + "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-" }, tmp, Cancel, null, null, err);
      var s = err.ToString(); int a = s.LastIndexOf('{'), b = s.LastIndexOf('}');
      if (a >= 0 && b > a) { var j = U.Obj(U.Json(s.Substring(a, b - a + 1))); if (U.D(U.Get(j, "input_i")) > -70) f.Add("loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:measured_I=" + U.Get(j, "input_i") + ":measured_TP=" + U.Get(j, "input_tp") + ":measured_LRA=" + U.Get(j, "input_lra") + ":measured_thresh=" + U.Get(j, "input_thresh") + ":offset=" + U.Get(j, "target_offset") + ",aresample=" + rate); }
    }
    double L = len / O.Speed; if (O.Fade) f.Add("afade=t=in:d=0.8,afade=t=out:st=" + U.N(Math.Max(0, L - 0.8)) + ":d=0.8");
    f.Add("apad,atrim=end=" + U.N(L)); return string.Join(",", f.ToArray());
  }
  List<string> AudioCodec(string ext, Track t) {
    var f = O.AudioFormat; string kb = (t.Channels > 2 ? Math.Max(384, O.AudioKbps) : O.AudioKbps) + "k";
    if (f == "auto") { if (t.Codec.StartsWith("pcm_") && (ext == ".mkv" || ext == ".mov")) return new List<string> { "-c:a", t.Codec.Contains("bluray") ? "pcm_s24le" : t.Codec }; if (t.Codec.StartsWith("pcm_") || t.Codec == "flac" || t.Codec == "alac" || t.Codec == "truehd") return new List<string> { "-c:a", ext == ".m4a" ? "alac" : "flac", "-strict", "-2" }; f = "aac"; }
    if (f == "mp3") return new List<string> { "-c:a", "libmp3lame", "-b:a", kb }; if (f == "flac") return new List<string> { "-c:a", "flac" }; if (f == "wav") return new List<string> { "-c:a", "pcm_s16le" };
    return new List<string> { "-c:a", ext == ".webm" ? "libopus" : "aac", "-b:a", kb };
  }

  // 몇 개씩 나란히. 첫 오류를 그대로 던진다.
  void Each(int n, int width, Action<int> job) {
    int next = -1; Exception bad = null; var th = new List<Thread>();
    for (int k = 0; k < Math.Min(width, n); k++) { var t = new Thread(() => { int i; while (bad == null && (i = Interlocked.Increment(ref next)) < n) try { job(i); } catch (Exception e) { bad = e; } }) { IsBackground = true }; t.Start(); th.Add(t); }
    foreach (var t in th) t.Join(); if (bad is OperationCanceledException) throw new OperationCanceledException(); if (bad is BadCut) throw new BadCut(bad.Message); if (bad != null) throw new CutError(bad is CutError ? bad.Message : bad.GetType().Name + ": " + bad.Message);
  }

  // ------------------------------------------------------------ 결과물 하나
  public Result Run(List<Seg> segs, string output) {
    if (O.Stab && O.Upscale.Length > 0 && O.Mode == "encode") throw new CutError("흔들림 줄이기와 AI로 키우기는 한 번에 하나씩 됩니다. 흔들림을 줄여 저장한 뒤, 그 파일을 키워 주세요.");
    var e = Path.GetExtension(output).ToLowerInvariant(); if (e != ".gif" && e != ".webp") return RunOne(segs, output);
    double len = segs.Sum(s => s.Out) / O.Speed; if (len > 60.5) throw new CutError("움직이는 그림은 1분까지 만들 수 있습니다. 구간을 줄여 주세요."); if (O.Fps <= 0) O.Fps = Math.Min(e == ".gif" ? 15 : 24, segs.Max(s => Sources[s.Src].Video == null ? 15 : Sources[s.Src].Video.Fps)); if (O.Height <= 0 && O.Upscale.Length == 0) O.Height = Math.Min(480, segs.Max(s => Sources[s.Src].Video == null ? 480 : Math.Min(Sources[s.Src].Video.W, Sources[s.Src].Video.H)));
    O.Mode = "encode"; O.Codec = "h264"; O.Engine = "cpu"; O.Quality = 10; O.TargetMB = 0; O.AudioFormat = "none"; O.Music = ""; O.KeepSubs = false; var show = Progress; Progress = (p, s) => show(p * 0.6, s); var mid = U.Free(Path.Combine(Path.GetDirectoryName(output), ".teureum-" + Guid.NewGuid().ToString("N").Substring(0, 8) + ".mp4")); var part = mid + e;
    try {
      var r = RunOne(segs, mid); show(0.62, "움직이는 그림으로 바꾸는 중");
      Tool.FFmpeg(e == ".gif" ? new[] { "-i", mid, "-vf", "split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle", "-loop", "0", part } : new[] { "-i", mid, "-c:v", "libwebp_anim", "-quality", "78", "-compression_level", "4", "-loop", "0", "-an", part }, Path.GetDirectoryName(output), Cancel, s => show(0.62 + 0.36 * Math.Min(1, s / Math.Max(0.1, len)), "움직이는 그림으로 바꾸는 중"));
      for (int i = 0; ; i++) { output = U.Free(output); try { File.Move(part, output); break; } catch (IOException) { if (i > 4 || !File.Exists(output)) throw; } } r.Path = output; r.SubPath = ""; r.Note = ""; show(1, "완료"); return r;
    } finally { foreach (var f in new[] { mid, part }) try { File.Delete(f); } catch { } }
  }
  // 한 장면을 저장될 모습 그대로 그려 본다 (JPEG)
  public byte[] Still(int src, double t, bool shape, bool dress, int max) {
    var m = Sources[src]; main = m; var v = m.Video; if (v == null) return new byte[0]; tmp = Path.Combine(Path.GetTempPath(), "teureum-still-" + Guid.NewGuid().ToString("N").Substring(0, 8)); Directory.CreateDirectory(tmp);
    try {
      double at = Math.Max(0, Math.Min(t, m.Duration - m.Frame)); var s = new Seg { Src = src, A = at, B = at + m.Frame }; double a = at + m.Start, b = a + m.Frame; int uw = m.Turned ? v.H : v.W, uh = m.Turned ? v.W : v.H; var vf = new List<string> { "setpts=PTS-STARTPTS" }; if (Yuv(v) && !Known(v.Space)) vf.Add("setparams=colorspace=" + Matrix(v));
      if (!shape) { O.Aspect = ""; O.Rotate = 0; O.Flip = false; O.Crop = ""; } if (dress) { var g = FxGraph(m, s, a, b, uw, uh, false, v, Hdr(v)); if (g.Length > 0) vf.Add(g); } var turn = PreFilters(); if (turn.Length > 0) vf.Add(turn); var keep = O.Codec; O.Codec = "h264"; var tone = Tone(v, ""); if (tone.Length > 0) vf.Add(tone); O.Height = 0; O.Upscale = ""; PlanSize(); double k = Math.Min(1, (double)max / Math.Max(outW, outH)); outW = Even(outW * k); outH = Even(outH * k); vf.Add(Frame(outW, outH, s, at)); if (shape) { var tint = Tint(); if (tint.Length > 0) vf.Add(tint); } if (dress) { var g = FxGraph(m, s, a, b, outW, outH, true, Hdr(v) ? Sdr : v, false); if (g.Length > 0) vf.Add(g); } O.Codec = keep;
      var ms = new MemoryStream(); var err = new StringBuilder(); double back = Loose(m) ? 3 : 0; var args = new List<string> { "-hide_banner", "-nostdin", "-v", "error", "-ss", U.N(Math.Max(0, at - back)), "-i", m.Path, "-map", "0:" + v.Index, "-vf", (back > 0 && at > 0 ? "trim=start=" + U.N(Math.Min(at, back) - m.Frame * 0.3) + "," : "") + string.Join(",", vf.ToArray()), "-frames:v", "1", "-q:v", "3", "-pix_fmt", "yuvj420p", "-c:v", "mjpeg", "-f", "image2pipe", "-" };
      Tool.Run(Tool.FF, args, tmp, Cancel, null, (x, n) => ms.Write(x, 0, n), err); if (ms.Length == 0) throw new CutError("장면을 그리지 못했습니다. " + Tool.Tail(err.ToString())); return ms.ToArray();
    } finally { try { Directory.Delete(tmp, true); } catch { } }
  }
  // 재생하면서 보는 꾸미기: 엔진에 걸 필터. marks 는 { 결과의 시작 시각, 구간 }
  public string Live(List<KeyValuePair<double, Seg>> parts, bool fade, string dir) {
    bool shape = O.Mode == "encode";
    var first = parts.Count == 0 ? null : Sources[parts[0].Value.Src]; if (first == null || first.Video == null || parts.Any(p => Sources[p.Value.Src].Video == null)) return ""; tmp = dir; main = MainOf(parts.Select(p => p.Value).ToList(), Sources); var v = main.Video; if (!shape) { O.Aspect = ""; O.Rotate = 0; O.Flip = false; O.Crop = ""; }
    var l = new List<Fx>(); foreach (var p in parts) foreach (var f in Fx) if (!f.Sound && f.On(p.Value.Src, p.Value.A, p.Value.B)) { double d = p.Key - p.Value.A; var c = f.Copy(); c.Src = -1; c.A = Math.Max(f.A, p.Value.A) + d; c.B = Math.Min(f.B, p.Value.B) + d; foreach (var q in c.Path) q[0] += d; l.Add(c); }
    bool tall = O.Aspect.Length > 0 || O.Rotate != 0 || O.Flip || O.Crop.Length > 0, dark = fade && (O.FadeEnds > 0 || O.FadeJoin > 0); if (!dark && !l.Any(x => x.Region || x.Stamp) && !tall && O.Bright == 0 && O.Contrast == 0 && O.Sat == 0) return ""; int uw = main.Turned ? v.H : v.W, uh = main.Turned ? v.W : v.H; var vf = new List<string>(); if (Yuv(v) && !Known(v.Space)) vf.Add("setparams=colorspace=" + Matrix(v)); int ro = (((int)Math.Round(v.Rotation) % 360) + 360) % 360; if (parts.Any(p => (int)Math.Round(Sources[p.Value.Src].Video.Rotation) != (int)Math.Round(v.Rotation))) return ""; if (ro == 90) vf.Add("transpose=2"); else if (ro == 180) vf.Add("hflip,vflip"); else if (ro == 270) vf.Add("transpose=1"); if (parts.Any(p => Sources[p.Value.Src].Video.W != v.W || Sources[p.Value.Src].Video.H != v.H)) vf.Add(Fit(uw, uh)); Func<string> id = () => Name("f"); O.Height = 0; O.Upscale = ""; PlanSize();
    var g1 = global::Fx.Graph(l, 0, main.Frame * 0.3, uw, uh, false, Hdr(v), Matrix(v), v.Range == "pc", FileOf, id); if (g1.Length > 0) vf.Add(g1); if (tall) { var turn = PreFilters(); if (turn.Length > 0) vf.Add(turn); var keep = Fx; Fx = l.Where(x => x.Kind == "focus").Select(x => { x.Src = 0; return x; }).ToList(); vf.Add(Frame(outW, outH, new Seg(), 0)); Fx = keep; } else { outW = uw; outH = uh; }
    if (!Hdr(v)) { var tint = Tint(); if (tint.Length > 0) vf.Add(tint); } var g2 = global::Fx.Graph(l, 0, main.Frame * 0.3, outW, outH, true, Hdr(v), Matrix(v), v.Range == "pc", FileOf, id); if (g2.Length > 0) vf.Add(g2);
    if (dark) for (int i = 0; i < parts.Count; i++) { double a = parts[i].Key, len = parts[i].Value.Len, sp = parts[i].Value.Speed, x = Math.Min(len / 2, (i == 0 ? O.FadeEnds : O.FadeJoin) * sp), y = Math.Min(len / 2, (i == parts.Count - 1 ? O.FadeEnds : O.FadeJoin) * sp); if (x > 0) vf.Add("fade=t=in:st=" + U.N(a) + ":d=" + U.N(x) + ":color=" + O.FadeColor + ":enable='between(t," + U.N(a) + "," + U.N(a + x) + ")'"); if (y > 0) vf.Add("fade=t=out:st=" + U.N(a + len - y) + ":d=" + U.N(y) + ":color=" + O.FadeColor + ":enable='between(t," + U.N(a + len - y) + "," + U.N(a + len) + ")'"); }
    return string.Join(",", vf.ToArray());
  }
  Result RunOne(List<Seg> segs, string output) {
    var sw = System.Diagnostics.Stopwatch.StartNew(); Cancel.Check(); if (segs.Count == 0) throw new CutError("남긴 구간이 없습니다.");
    var dir = Path.GetDirectoryName(output); Directory.CreateDirectory(dir); tmp = Path.Combine(dir, ".teureum-" + Guid.NewGuid().ToString("N").Substring(0, 8));
    foreach (var x in Directory.GetDirectories(dir, ".teureum-????????")) try { if (Directory.GetLastWriteTimeUtc(x) < DateTime.UtcNow.AddDays(-2)) Directory.Delete(x, true); } catch { }   // 정전 등으로 남은 내 임시 폴더
    var di = Directory.CreateDirectory(tmp); di.Attributes |= FileAttributes.Hidden;
    try {
      long need = (long)segs.Sum(s => Sources[s.Src].Size * Math.Min(1, s.Len / Sources[s.Src].Duration)) * 3 + (50L << 20);
      var drive = Path.GetPathRoot(Path.GetFullPath(output)); if (drive.Length == 3 && new DriveInfo(drive).AvailableFreeSpace < need) throw new CutError("저장할 드라이브에 빈 공간이 부족합니다. 약 " + U.Size(need) + " 필요합니다.");
      Result r;
      try { r = Make(segs, output); }
      catch (BadCut) { if (!smart) throw; O.Mode = "encode"; O.Codec = main.Video.Codec == "hevc" || main.Video.Codec == "av1" ? "hevc" : "h264"; O.Quality = 16; O.Speed = 1; O.Height = 0; O.Fps = 0; O.Rotate = 0; O.Flip = false; O.Crop = ""; O.Aspect = ""; O.Stab = false; O.Bright = O.Contrast = O.Sat = 0; files.Clear(); O.Upscale = ""; O.TargetMB = 0; sets.Clear(); entry = null; inBand = false; foreach (var x in Directory.GetFiles(tmp)) File.Delete(x); r = Make(segs, output); Note("이음매 확인에서 어긋남이 보여 전체를 고화질로 다시 만들었습니다"); }
      r.Seconds = sw.Elapsed.TotalSeconds; r.Note = string.Join(" · ", notes.ToArray()); return r;
    } finally { for (int i = 0; i < 5 && Directory.Exists(tmp); i++) try { Directory.Delete(tmp, true); } catch { Thread.Sleep(200); } }
  }
  Result Make(List<Seg> segs, string output) {
    var ext = Path.GetExtension(output).ToLowerInvariant(); bool video = O.Mode != "audio" && segs.Any(s => Sources[s.Src].Video != null); int n = segs.Count;
    if (video && segs.Any(s => Sources[s.Src].Video == null)) throw new CutError("영상과 소리 파일은 함께 이을 수 없습니다. 소리만 저장을 고르세요.");
    // 기준 영상 = 결과에서 가장 긴 규격
    if (video) main = MainOf(segs, Sources);
    else main = Sources[segs[0].Src];
    smart = video && O.Mode == "smart";
    if (smart && !Copies(main)) { smart = false; O.Codec = "h264"; O.Quality = Math.Min(O.Quality, 17); Note(!Yuv(main.Video) ? "RGB 영상이라 고화질 H.264로 다시 만들었습니다" : Interlaced(main.Video) ? "비월 주사 영상이라 고화질로 다시 만들었습니다" : main.Video.Codec.ToUpperInvariant() + " 영상이라 고화질 H.264로 다시 만들었습니다"); }
    if (smart && main.Video.Dovi) Note("Dolby Vision 정보는 자른 자리에서 기본 HDR로 보입니다");
    Progress(0.01, "구간 확인");
    var cut = new double[n][]; if (video) Each(n, 4, i => { var m = Sources[segs[i].Src]; double a = Snap(m, segs[i].A, false), b = Snap(m, segs[i].B, true); if (b - a < m.Frame * 0.5) b = a + m.Frame; cut[i] = new[] { a, b }; });
    else for (int i = 0; i < n; i++) { var m = Sources[segs[i].Src]; cut[i] = new[] { segs[i].A + m.Start, segs[i].B + m.Start }; }
    var at = new double[n]; double total = 0; for (int i = 0; i < n; i++) { at[i] = total; total += (cut[i][1] - cut[i][0]) / segs[i].Speed; }
    var wear = new Dress[n]; for (int i = 0; i < n; i++) { double len = cut[i][1] - cut[i][0], sp = segs[i].Speed, h1 = len / 2; wear[i] = new Dress { S = segs[i], A = cut[i][0], B = cut[i][1], Color = O.FadeColor == "white" ? "white" : "black", In = Math.Min(h1, (i == 0 ? O.FadeEnds : O.FadeJoin) * sp), Out = Math.Min(h1, (i == n - 1 ? O.FadeEnds : O.FadeJoin) * sp) }; }
    double speed = video && smart ? 1 : O.Speed, outLen = total / speed; if (smart) O.Speed = 1;
    vcodec = !video ? "" : smart ? main.Video.Codec : O.Codec; var res = new Result { Duration = outLen };
    if (video && (O.KeepSubs || O.BurnSubs) && Cues != null) foreach (int k in segs.Select(s => s.Src).Distinct()) {
      var m = Sources[k]; if (Cues[k] == null) { var b = SubFile.Best(m); if (b != null) Cues[k] = SubFile.Embedded(m, b, tmp, Cancel); }
      if (m.Subs.Any(x => !SubFile.TextCodec(x.Codec))) Note("그림으로 된 자막은 글자가 아니라서 빠졌습니다"); if (m.Subs.Count(x => SubFile.TextCodec(x.Codec)) > 1) Note("내장 자막은 고른 것 하나를 넣었습니다");
    }
    var tempMp4 = F("body.mp4"); var pcm = new List<object[]>(); copied.Clear();
    int tracks = segs.Max(s => Sources[s.Src].Audio.Count); if (!O.AllAudio || O.Mode == "audio") tracks = Math.Min(1, tracks); if (O.AudioFormat == "none") tracks = 0; if (O.Music.Length > 0) tracks = Math.Max(1, tracks);
    using (var w = new Mp4Writer(tempMp4)) {
      if (video) {
        if (smart) { long d = main.Video.Num == 1 ? main.Video.Den : 90000; if (d < 1 || d > 1000000) d = 90000; while (d < 20000) d *= d < 200 ? 100 : 10; scale = (int)d; if (vcodec == "h264") PickSps(segs); }
        else { scale = 90000; PlanSize(); encoderName = PickEncoder(); if (O.TargetMB > 0) { VideoKbps = (int)Math.Max(100, O.TargetMB * 8192 * 0.97 / outLen - tracks * O.AudioKbps); } }
        Template();
        // 작업 나누기: 인코딩은 60초(업스케일은 4초)마다 조각을 내어 진행률·메모리를 고르게 한다
        var jobs = new List<object[]>(); double chunk = smart || O.Stab && O.Upscale.Length == 0 ? 1e9 : O.Upscale.Length > 0 ? 4 : 60;
        for (int i = 0; i < n; i++) {
          double a = cut[i][0], b = cut[i][1]; int parts = Math.Max(1, (int)Math.Ceiling((b - a) / chunk)); var m = Sources[segs[i].Src]; double p0 = a;
          for (int q = 1; q <= parts; q++) { double p1 = q == parts ? b : Snap(m, a + (b - a) * q / parts - m.Start, false); if (p1 > p0) jobs.Add(new object[] { i, p0, p1, at[i] + (p0 - a) / segs[i].Speed }); p0 = p1; }
        }
        var got = new List<Piece>[jobs.Count]; double done = 0; bool hwEnc = !smart && !encoderName.StartsWith("lib"); int width = smart ? 3 : O.Upscale.Length > 0 ? 1 : hwEnc ? 2 : 1;
        Each(jobs.Count, width, q => {
          var j = jobs[q]; int i = (int)j[0]; double a = (double)j[1], b = (double)j[2], o = (double)j[3]; var m = Sources[segs[i].Src]; double last = 0, sp = segs[i].Speed; var dr = wear[i];
          Action<double> tick = s => { lock (gate) { double v = Math.Min((b - a) / sp, s * speed); done += v - last; last = v; Progress(0.03 + 0.82 * done / total, "영상 만드는 중"); } };
          if (smart) got[q] = Smart(m, a, b, o, dr);
          else { List<Cue> burn = O.BurnSubs && Cues[segs[i].Src] != null ? SubFile.Cut(Cues[segs[i].Src], a - m.Start, b - m.Start, 0, speed * sp).ToList() : null; got[q] = new List<Piece> { O.Upscale.Length > 0 ? Upscaled(m, a, b, o / speed, burn, dr) : Encode(m, a, b, false, o / speed, burn, tick, dr) }; }
          tick((b - a) / sp / speed + 1);
        });
        var all = got.SelectMany(x => x).Where(p => p.S.Count > 0).ToList(); foreach (var p in all) Collect(p);
        var t = new Mp4Track { Video = true, Scale = scale, Entry = FinalEntry(), W = smart ? main.Video.W : outW, H = smart ? main.Video.H : outH }; w.Tracks.Add(t);
        foreach (var p in all) { Put(w, t, p); if (p.Copy) res.Copied += p.Hi - p.Lo - p.Skip.Count(x => x < p.Hi); Drop(p); }
        if (smart && res.Copied == 0 && total > 3) Note("자를 수 있는 키프레임이 없어 구간을 고화질로 다시 만들었습니다"); t.End = (long)Math.Round(outLen * scale); res.Frames = t.Pts.Count; if (res.Frames == 0) throw new CutError("구간 안에 프레임이 없습니다.");
      }
      Progress(0.87, "소리 맞추는 중");
      for (int k = 0; k < tracks; k++) {
        if (CanCopy(segs, k) && (ext != ".m4a" && O.Mode != "audio" || M4a(segs, k))) { int had = w.Tracks.Count; CopyTrack(w, segs, cut, at, total, k); if (w.Tracks.Count > had) copied.Add(k); }
        else { int r, c; var p = Pcm(segs, cut, at, total, k, out r, out c); if (p != null) { if (k == 0 && O.Music.Length > 0) p = Mix(p, r, c, total); pcm.Add(new object[] { p, r, c, (O.AudioFormat == "none" ? null : segs.Select(s => Sources[s.Src].Audio.Count > k ? Sources[s.Src].Audio[k] : null).FirstOrDefault(x => x != null)) ?? new Track { Codec = "aac", Channels = c, Rate = r }, k }); } }
      }
      if (w.Tracks.Count > 0) w.Finish();
      if (w.Tracks.Count == 0 && pcm.Count == 0) throw new CutError("저장할 소리가 없습니다.");
      res.Duration = outLen; w.Dispose(); Finish(w, segs, cut, at, outLen, speed, pcm, ext, output, tempMp4, video, res);
    }
    return res;
  }
  void PickSps(List<Seg> segs) {   // 원본들이 쓰지 않는 SPS 번호
    var used = new HashSet<int>();
    foreach (int s in segs.Select(x => x.Src).Distinct()) {
      var m = Sources[s]; if (m.Video.Codec != "h264") continue; var n = Name("sps") + ".h264";
      Tool.FFmpeg(new[] { "-i", m.Path, "-map", "0:" + m.Video.Index, "-c", "copy", "-frames:v", "1", "-bsf:v", "h264_mp4toannexb", "-f", "h264", n }, tmp, Cancel, null);
      var b = File.ReadAllBytes(F(n)); foreach (var q in Nal.Split(b, b.Length)) { int t = b[q[0]] & 31; if (t != 7 && t != 8) continue; var x = new byte[q[1]]; Buffer.BlockCopy(b, q[0], x, 0, x.Length); int id = Nal.Id("h264", t, x); used.Add(id); if (Same(m, main)) { var k = t + ":" + id; List<byte[]> l; if (!sets.TryGetValue(k, out l)) sets[k] = l = new List<byte[]>(); if (!l.Any(y => y.SequenceEqual(x))) l.Add(x); } }
    }
    newSps = 31; while (newSps > 1 && used.Contains(newSps)) newSps--;
  }
  static string Esc(string s) { return s.Replace("\\", "\\\\").Replace("=", "\\=").Replace(";", "\\;").Replace("#", "\\#").Replace("\n", " "); }
  void Finish(Mp4Writer w, List<Seg> segs, double[][] cut, double[] at, double outLen, double speed, List<object[]> pcm, string ext, string output, string body, bool video, Result res) {
    Progress(0.92, "파일로 묶는 중"); var a = new List<string>(); int idx = 0; bool hasBody = w.Tracks.Count > 0;
    if (hasBody) { if (video && smart && main.Video.Rotation != 0) { a.Add("-display_rotation:v:0"); a.Add(U.N(main.Video.Rotation)); } a.Add("-i"); a.Add(body); idx++; }
    var pcmAt = new List<int>(); foreach (var p in pcm) { a.AddRange(new[] { "-f", "f32le", "-ar", "" + p[1], "-ac", "" + p[2], "-i", (string)p[0] }); pcmAt.Add(idx++); }
    // 챕터: 원본 챕터를 옮기거나 구간마다 하나
    var ch = new List<Chapter>();
    for (int i = 0; i < segs.Count; i++) {
      var m = Sources[segs[i].Src]; double x = cut[i][0] - m.Start, y = cut[i][1] - m.Start, sp = segs[i].Speed;
      if (O.SegChapters && segs.Count > 1) ch.Add(new Chapter { Start = at[i] / speed, End = (at[i] + (y - x) / sp) / speed, Title = segs[i].Name.Length > 0 ? segs[i].Name : "구간 " + (i + 1) });
      else foreach (var c in m.Chapters) { double s = Math.Max(c.Start, x), e = Math.Min(c.End, y); if (e - s > 0.5) ch.Add(new Chapter { Start = (at[i] + (s - x) / sp) / speed, End = (at[i] + (e - x) / sp) / speed, Title = c.Title }); }
    }
    var meta = new StringBuilder(";FFMETADATA1\n"); if (segs.Select(s => s.Src).Distinct().Count() == 1 && main.TitleTag.Length > 0) meta.Append("title=" + Esc(main.TitleTag) + "\n");
    foreach (var c in ch) meta.Append("[CHAPTER]\nTIMEBASE=1/1000\nSTART=" + (long)(c.Start * 1000) + "\nEND=" + (long)(c.End * 1000) + "\ntitle=" + Esc(c.Title) + "\n");
    File.WriteAllText(F("meta.txt"), meta.ToString(), new UTF8Encoding(false)); a.AddRange(new[] { "-f", "ffmetadata", "-i", "meta.txt" }); int mi = idx++;
    // 자막
    int si = -1; if (O.KeepSubs && !O.BurnSubs && video && Cues != null) {
      var l = new List<Cue>(); for (int i = 0; i < segs.Count; i++) { var m = Sources[segs[i].Src]; if (Cues[segs[i].Src] != null) l.AddRange(SubFile.Cut(Cues[segs[i].Src], cut[i][0] - m.Start, cut[i][1] - m.Start, at[i] / speed, speed * segs[i].Speed)); }
      if (l.Count > 0) { l = SubFile.Merge(l); SubFile.Write(F("out.srt"), l); if (ext == ".mkv") { a.AddRange(new[] { "-i", "out.srt" }); si = idx++; } else res.SubPath = Path.ChangeExtension(output, ".srt"); }
    }
    // 소리는 원본 순서대로: { 번호, body 안 순서 또는 -1, pcm 순서 또는 -1 }
    var order = copied.Select((k, i) => new[] { k, i, -1 }).Concat(pcm.Select((p, i) => new[] { (int)p[4], -1, i })).OrderBy(x => x[0]).ToList();
    if (video) { a.Add("-map"); a.Add("0:v"); } foreach (var x in order) { a.Add("-map"); a.Add(x[1] >= 0 ? "0:a:" + x[1] : "" + pcmAt[x[2]]); } if (si >= 0) { a.Add("-map"); a.Add("" + si); }
    a.AddRange(new[] { "-map_metadata", "" + mi, "-map_chapters", "" + mi, "-c", "copy" }); if (si >= 0) a.AddRange(new[] { "-c:s", "srt", "-metadata:s:s:0", "language=kor" });
    var info = new List<Track>(); var s0 = Sources[segs[0].Src];
    for (int i = 0; i < order.Count; i++) {
      var x = order[i]; if (x[1] >= 0) { info.Add(s0.Audio[x[0]]); continue; } var q = pcm[x[2]]; var t = (Track)q[3]; info.Add(t); int no = i;
      a.AddRange(AudioCodec(ext, t).Select(z => z == "-c:a" || z == "-b:a" ? z + ":" + no : z)); a.Add("-filter:a:" + i); a.Add(AudioFilter((string)q[0], (int)q[1], (int)q[2], outLen * speed));
    }
    for (int i = 0; i < info.Count; i++) if (info[i] != null) { if (info[i].Lang.Length > 0) a.AddRange(new[] { "-metadata:s:a:" + i, "language=" + info[i].Lang }); if (info[i].Title.Length > 0) a.AddRange(new[] { "-metadata:s:a:" + i, "title=" + info[i].Title, "-metadata:s:a:" + i, "handler_name=" + info[i].Title }); a.AddRange(new[] { "-disposition:a:" + i, i == 0 ? "default" : "0" }); }
    if (ext == ".mp4" || ext == ".mov" || ext == ".m4a") { a.AddRange(new[] { "-movflags", "+faststart" }); if (video && vcodec == "hevc") a.AddRange(new[] { "-tag:v", smart ? "hev1" : "hvc1" }); if (video && vcodec == "h264" && inBand) a.AddRange(new[] { "-tag:v", "avc3" }); }
    a.AddRange(new[] { "-strict", "-2", "-max_interleave_delta", "0" }); var fin = "final" + ext; a.Add(fin); Tool.FFmpeg(a, tmp, Cancel, null);
    if (O.Verify && video) { Progress(0.96, "결과 확인"); Check(F(fin), at, speed, outLen, res); }
    for (int i = 0; ; i++) { output = U.Free(output); try { File.Move(F(fin), output); break; } catch (IOException) { if (i > 4 || !File.Exists(output)) throw; } }   // 만드는 사이 같은 이름이 생겼으면 다음 번호로
    if (res.SubPath.Length > 0) res.SubPath = Path.ChangeExtension(output, ".srt"); res.Path = output; if (res.SubPath.Length > 0) { res.SubPath = U.Free(res.SubPath); File.Move(F("out.srt"), res.SubPath); } Progress(1, "완료");
  }
  // 저장본을 다시 열어 프레임 수와 이음매를 실제로 풀어 본다
  void Check(string f, double[] at, double speed, double len, Result res) {
    var j = Tool.ProbeJson(new[] { "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", f }, Cancel); long c = U.L(U.Get(U.Obj(U.Arr(U.Get(j, "streams")).First()), "nb_read_packets"));
    if (c != res.Frames) throw new BadCut("저장본의 프레임 수가 맞지 않습니다 (" + c + "/" + res.Frames + ").");
    var pts = at.Select(x => x / speed).Concat(new[] { Math.Max(0, len - 1) }).Distinct().ToList(); if (pts.Count > 24) { int step = pts.Count / 24 + 1; pts = pts.Where((x, i) => i % step == 0).ToList(); }
    Each(pts.Count, 3, i => { var err = new StringBuilder(); int rc = Tool.Run(Tool.FF, new[] { "-hide_banner", "-nostdin", "-v", "error", "-ss", U.N(Math.Max(0, pts[i] - 0.7)), "-t", "1.6", "-i", f, "-map", "0:v:0", "-f", "null", "-" }, tmp, Cancel, null, null, err); if (rc != 0 || err.ToString().Trim().Length > 0) throw new BadCut("이음매 확인 실패: " + Tool.Tail(err.ToString())); });
    res.Checked = true;
  }
}
