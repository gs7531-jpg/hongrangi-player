// 틀음 자르기: 공용 도구 (프로세스, JSON, 영상 정보). C# 5 문법만 쓴다.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;

class CutError : Exception { public CutError(string m) : base(m) { } }

static class U {
  public static readonly CultureInfo C = CultureInfo.InvariantCulture;
  public static string N(double v) { return v.ToString("0.######", C); }
  public static double D(object o) {
    if (o == null) return 0; double v;
    return double.TryParse(Convert.ToString(o, C), NumberStyles.Float, C, out v) && !double.IsNaN(v) && !double.IsInfinity(v) ? v : 0;
  }
  public static long L(object o) { return (long)Math.Round(D(o)); }
  public static string S(object o) { return o == null ? "" : Convert.ToString(o, C); }
  public static object Json(string s) { return new JavaScriptSerializer { MaxJsonLength = int.MaxValue, RecursionLimit = 200 }.DeserializeObject(s); }
  public static string ToJson(object o) { return new JavaScriptSerializer { MaxJsonLength = int.MaxValue }.Serialize(o); }
  public static Dictionary<string, object> Obj(object o) { return o as Dictionary<string, object> ?? new Dictionary<string, object>(); }
  public static IEnumerable<object> Arr(object o) { var e = o as IEnumerable; return e == null || o is string ? new object[0] : e.Cast<object>(); }
  public static object Get(Dictionary<string, object> d, string k) { object v; return d != null && d.TryGetValue(k, out v) ? v : null; }
  public static string Clock(double t, bool ms) {
    if (t < 0) t = 0;
    long m = (long)Math.Round(t * 1000); long s = m / 1000;
    var r = s >= 3600 ? string.Format("{0}:{1:00}:{2:00}", s / 3600, s / 60 % 60, s % 60) : string.Format("{0}:{1:00}", s / 60, s % 60);
    return ms ? r + "." + (m % 1000).ToString("000") : r;
  }
  public static double ParseClock(string s) {   // 1:02:03.4 / 62.5  → 초, 못 읽으면 -1
    double t = 0; var p = (s ?? "").Trim().Replace(',', '.').Split(':');
    if (p.Length > 3) return -1;
    foreach (var x in p) { double v; if (!double.TryParse(x, NumberStyles.AllowDecimalPoint, C, out v)) return -1; t = t * 60 + v; }
    return t;
  }
  public static string Size(long b) {
    if (b >= 1L << 30) return (b / (double)(1L << 30)).ToString("0.00", C) + " GB";
    if (b >= 1L << 20) return (b / (double)(1L << 20)).ToString("0.0", C) + " MB";
    return Math.Max(1, b / 1024) + " KB";
  }
  public static string Free(string path) {   // 이미 있는 파일은 절대 덮어쓰지 않는다
    if (!File.Exists(path)) return path;
    var dir = Path.GetDirectoryName(path); var n = Path.GetFileNameWithoutExtension(path); var x = Path.GetExtension(path);
    for (int i = 2; ; i++) { var p = Path.Combine(dir, n + " (" + i + ")" + x); if (!File.Exists(p)) return p; }
  }
}

class Cancel {
  volatile bool on; readonly List<Process> live = new List<Process>();
  public bool On { get { return on; } }
  public void Add(Process p) { lock (live) live.Add(p); if (on) Kill(p); }
  public void Remove(Process p) { lock (live) live.Remove(p); }
  static void Kill(Process p) { try { p.Kill(); } catch { } }
  public void Fire() { on = true; lock (live) foreach (var p in live) Kill(p); }
  public void Check() { if (on) throw new OperationCanceledException(); }
}

static class Tool {
  static string root;
  public static string Root { get { return root ?? (root = Path.GetDirectoryName(System.Reflection.Assembly.GetExecutingAssembly().Location)); } }
  static string Bin(string n) { return Path.Combine(Root, "cut", n); }
  public static string FF { get { return Bin("ffmpeg.exe"); } }
  public static string Probe { get { return Bin("ffprobe.exe"); } }
  public static string Upscaler { get { return Bin(@"upscale\realesrgan-ncnn-vulkan.exe"); } }

  public static string Quote(string a) {
    if (a.Length > 0 && a.IndexOfAny(new[] { ' ', '\t', '"', '&', '^', '(', ')', ';' }) < 0) return a;
    var b = new StringBuilder("\""); int bs = 0;
    foreach (char c in a) {
      if (c == '\\') { bs++; continue; }
      if (c == '"') { b.Append('\\', bs * 2 + 1); b.Append('"'); } else { b.Append('\\', bs); b.Append(c); }
      bs = 0;
    }
    b.Append('\\', bs * 2); return b.Append('"').ToString();
  }
  public static ProcessStartInfo Info(string exe, IEnumerable<string> args, string cwd) {
    return new ProcessStartInfo(exe, string.Join(" ", args.Select(Quote).ToArray())) {
      UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true, RedirectStandardInput = true,
      StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8, WorkingDirectory = cwd ?? Root };
  }
  // 표준 출력은 줄 단위 또는 바이트로 받는다. 오류 출력은 마지막 60줄만 간직한다.
  // 명령줄은 32,767자까지라서 긴 필터는 파일에 적어 넘긴다
  public static int Run(string exe, IEnumerable<string> args, string cwd, Cancel cancel, Action<string> line, Action<byte[], int> bytes, StringBuilder err) {
    var l = args.ToList(); var temp = new List<string>();
    try {
      if (exe == FF) for (int i = 0; i + 1 < l.Count; i++) if ((l[i] == "-vf" || l[i] == "-filter_complex") && l[i + 1].Length > 4000) {
        var f = Path.Combine(Path.GetTempPath(), "teureum-filter-" + Guid.NewGuid().ToString("N") + ".txt"); temp.Add(f); File.WriteAllText(f, l[i + 1], new UTF8Encoding(false)); l[i] = l[i] == "-vf" ? "-/filter:v" : "-/filter_complex"; l[i + 1] = f;
      }
      return Go(exe, l, cwd, cancel, line, bytes, err);
    } finally { foreach (var f in temp) try { File.Delete(f); } catch { } }
  }
  static int Go(string exe, IEnumerable<string> args, string cwd, Cancel cancel, Action<string> line, Action<byte[], int> bytes, StringBuilder err) {
    if (cancel != null) cancel.Check();
    if (!File.Exists(exe)) throw new CutError("필요한 파일이 없습니다: " + exe);
    using (var p = new Process { StartInfo = Info(exe, args, cwd) }) {
      p.Start();
      if (cancel != null) cancel.Add(p);
      try { p.PriorityClass = ProcessPriorityClass.BelowNormal; } catch { }
      try { p.StandardInput.Close(); } catch { }
      var tail = new Queue<string>();
      var t = new Thread(() => { string s; try { while ((s = p.StandardError.ReadLine()) != null) lock (tail) { tail.Enqueue(s); if (tail.Count > 60) tail.Dequeue(); } } catch { } }) { IsBackground = true };
      t.Start();
      if (bytes != null) {
        var buf = new byte[1 << 16]; int n; var st = p.StandardOutput.BaseStream;
        while ((n = st.Read(buf, 0, buf.Length)) > 0) bytes(buf, n);
      } else { string s; while ((s = p.StandardOutput.ReadLine()) != null) if (line != null) line(s); }
      p.WaitForExit(); t.Join(2000);
      if (cancel != null) { cancel.Remove(p); cancel.Check(); }
      if (err != null) lock (tail) foreach (var s in tail) err.AppendLine(s);
      return p.ExitCode;
    }
  }
  public static void FFmpeg(IEnumerable<string> args, string cwd, Cancel cancel, Action<double> onTime) {
    var err = new StringBuilder();
    var a = new List<string> { "-hide_banner", "-nostdin", "-v", "error", "-y" };
    if (onTime != null) a.AddRange(new[] { "-progress", "pipe:1", "-stats_period", "0.3" });
    a.AddRange(args);
    int rc = Run(FF, a, cwd, cancel, s => {
      if (onTime != null && s.StartsWith("out_time_us=")) { double v = U.D(s.Substring(12)); if (v > 0) onTime(v / 1e6); }
    }, null, err);
    if (rc != 0) throw new CutError(Tail(err.ToString()));
  }
  public static string Tail(string s) {
    var l = s.Split('\n').Select(x => x.Trim()).Where(x => x.Length > 0).ToArray();
    return string.Join("\n", l.Skip(Math.Max(0, l.Length - 4)).ToArray());
  }
  public static Dictionary<string, object> ProbeJson(IEnumerable<string> args, Cancel cancel) {
    var sb = new StringBuilder(); var err = new StringBuilder();
    var a = new List<string> { "-hide_banner", "-v", "error", "-of", "json" }; a.AddRange(args);
    int rc = Run(Probe, a, null, cancel, s => sb.AppendLine(s), null, err);
    if (rc != 0) throw new CutError(Tail(err.ToString()));
    return U.Obj(U.Json(sb.ToString()));
  }
}

class Track {
  public int Index; public string Codec = "", Profile = "", Lang = "", Title = "", PixFmt = "", FieldOrder = ""; public int Level;
  public int W, H, Rate, Channels; public string Sar = "1:1"; public double Fps, Rotation; public long Num, Den; public bool Default, HasExtra, Forced;
  public string Range = "", Space = "", Trc = "", Prim = ""; public bool Dovi;
  public double Tb { get { return Den == 0 ? 0 : (double)Num / Den; } }
  public string Label() { return (Title.Length > 0 ? Title : Lang.Length > 0 ? Lang : "소리") + " · " + Codec.ToUpperInvariant() + (Channels > 0 ? " " + (Channels == 6 ? "5.1" : Channels == 8 ? "7.1" : Channels == 2 ? "스테레오" : Channels == 1 ? "모노" : Channels + "채널") : ""); }
}
class Chapter { public double Start, End; public string Title; }

class Media {
  public string Path; public double Start, Duration; public long Size, Bitrate; public string Format = "", TitleTag = "";
  public Track Video; public List<Track> Audio = new List<Track>(), Subs = new List<Track>(); public List<Chapter> Chapters = new List<Chapter>();
  static void Ratio(string s, out long n, out long d) { n = 0; d = 1; var p = (s ?? "").Split('/', ':'); if (p.Length == 2) { n = U.L(p[0]); d = U.L(p[1]); } if (d == 0) { n = 0; d = 1; } }
  public static Media Open(string path, Cancel cancel) {
    if (!File.Exists(path)) throw new CutError("파일을 찾을 수 없습니다: " + path);
    var j = Tool.ProbeJson(new[] { "-show_streams", "-show_format", "-show_chapters", path }, cancel);
    var f = U.Obj(U.Get(j, "format")); var ft = U.Obj(U.Get(f, "tags"));
    var m = new Media { Path = path, Start = U.D(U.Get(f, "start_time")), Duration = U.D(U.Get(f, "duration")), Size = new FileInfo(path).Length, Bitrate = U.L(U.Get(f, "bit_rate")), Format = U.S(U.Get(f, "format_name")), TitleTag = U.S(U.Get(ft, "title")) };
    foreach (var o in U.Arr(U.Get(j, "streams"))) {
      var s = U.Obj(o); var tags = U.Obj(U.Get(s, "tags")); var disp = U.Obj(U.Get(s, "disposition")); long n, d;
      var t = new Track { Index = (int)U.L(U.Get(s, "index")), Codec = U.S(U.Get(s, "codec_name")), Profile = U.S(U.Get(s, "profile")), Level = (int)U.L(U.Get(s, "level")),
        Lang = U.S(U.Get(tags, "language")), Title = U.S(U.Get(tags, "title")), PixFmt = U.S(U.Get(s, "pix_fmt")), FieldOrder = U.S(U.Get(s, "field_order")),
        W = (int)U.L(U.Get(s, "width")), H = (int)U.L(U.Get(s, "height")), Rate = (int)U.L(U.Get(s, "sample_rate")), Channels = (int)U.L(U.Get(s, "channels")),
        Default = U.L(U.Get(disp, "default")) == 1, Forced = U.L(U.Get(disp, "forced")) == 1, HasExtra = U.L(U.Get(s, "extradata_size")) > 0,
        Range = U.S(U.Get(s, "color_range")), Space = U.S(U.Get(s, "color_space")), Trc = U.S(U.Get(s, "color_transfer")), Prim = U.S(U.Get(s, "color_primaries")) };
      if (t.Lang == "und") t.Lang = "";
      Ratio(U.S(U.Get(s, "time_base")), out n, out d); t.Num = n; t.Den = d;
      Ratio(U.S(U.Get(s, "avg_frame_rate")), out n, out d); t.Fps = (double)n / d; if (t.Fps <= 0 || t.Fps > 1000) { Ratio(U.S(U.Get(s, "r_frame_rate")), out n, out d); t.Fps = (double)n / d; }
      var sar = U.S(U.Get(s, "sample_aspect_ratio")); if (sar.Length > 0 && sar != "0:1") t.Sar = sar;
      foreach (var q in U.Arr(U.Get(s, "side_data_list"))) { var sd = U.Obj(q); if (sd.ContainsKey("rotation")) t.Rotation = U.D(sd["rotation"]); if (U.S(U.Get(sd, "side_data_type")).StartsWith("DOVI")) t.Dovi = true; }
      var ty = U.S(U.Get(s, "codec_type"));
      if (ty == "video" && U.L(U.Get(disp, "attached_pic")) == 0) { if (m.Video == null) m.Video = t; }
      else if (ty == "audio" && t.Channels > 0) m.Audio.Add(t); else if (ty == "subtitle") m.Subs.Add(t);
    }
    foreach (var o in U.Arr(U.Get(j, "chapters"))) { var c = U.Obj(o); m.Chapters.Add(new Chapter { Start = U.D(U.Get(c, "start_time")) - m.Start, End = U.D(U.Get(c, "end_time")) - m.Start, Title = U.S(U.Get(U.Obj(U.Get(c, "tags")), "title")) }); }
    if (m.Video == null && m.Audio.Count == 0) throw new CutError("영상이나 소리가 없는 파일입니다.");
    if (m.Duration <= 0) throw new CutError("길이를 알 수 없는 파일입니다.");
    return m;
  }
  public double Frame { get { return Video != null && Video.Fps > 0 ? 1 / Video.Fps : 0.04; } }
  public bool Turned { get { return Video != null && Math.Abs(Math.Round(Video.Rotation / 90)) % 2 == 1; } }
}
