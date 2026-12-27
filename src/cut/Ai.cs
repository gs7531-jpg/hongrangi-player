// 이 PC 안에서만 도는 AI: 번역, 정리(요약·챕터·명장면·퀴즈), 화자 구분. 준비물 내려받기.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;

class Quiz { public string Q; public string[] Choice; public int Answer; public double T; public bool Open; }
class Digest { public string Title = "", Summary = ""; public List<string> Points = new List<string>(); public List<Chapter> Chapters = new List<Chapter>(); public List<Chapter> High = new List<Chapter>(); public List<Quiz> Quizzes = new List<Quiz>(); }

static class Ai {
  public static string Home { get { var t = Environment.GetEnvironmentVariable("TEUREUM_DATA"); return string.IsNullOrEmpty(t) ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Teureum") : t; } }
  static string Lm { get { return Path.Combine(Home, @"models\study-q4.gguf"); } }
  static string Mt { get { return Path.Combine(Home, @"models\index-3a0eca6\Index-Translate-2B.Q5_K_M.gguf"); } }
  static string Voice { get { return Path.Combine(Home, @"models\speaker"); } }
  static List<Dictionary<string, object>> Confs() { var r = new List<Dictionary<string, object>>(); foreach (var n in new[] { "cut.json", "study.json" }) try { r.Add(U.Obj(U.Json(File.ReadAllText(Path.Combine(Home, n), Encoding.UTF8).TrimStart('\ufeff')))); } catch { } return r; }
  // 필요한 라이브러리가 다 든 파이썬만 쓴다. 틀음 Study에서 직접 연결한 파이썬에는 없을 수 있다.
  static bool Fit(string py) { try { if (!File.Exists(py)) return false; var d = Path.GetDirectoryName(Path.GetFullPath(py)); if (Path.GetFileName(d).Equals("Scripts", StringComparison.OrdinalIgnoreCase)) d = Path.GetDirectoryName(d); var lib = Path.Combine(d, @"Lib\site-packages"); return new[] { "faster_whisper", "sherpa_onnx", "llama_cpp" }.All(x => Directory.Exists(Path.Combine(lib, x))) && (Directory.Exists(Path.Combine(lib, "llama_cpp_python-0.3.36.dist-info")) || Directory.Exists(Path.Combine(Home, @"study3-llama-036\llama_cpp"))); } catch { return false; } }
  public static string Python { get { return Confs().Select(j => U.S(U.Get(j, "python")).Replace("pythonw.exe", "python.exe")).FirstOrDefault(Fit); } }
  public static string Asr { get { foreach (var p in Confs().Select(j => U.S(U.Get(j, "quality"))).Concat(new[] { Path.Combine(Home, @"models\turbo-0a363e") })) if (p.Length > 0 && File.Exists(Path.Combine(p, "model.bin"))) return p; return null; } }
  public static bool HasAsr { get { return Python != null && Asr != null; } }
  public static bool HasLm { get { return Python != null && File.Exists(Lm); } }
  public static bool HasMt { get { return Python != null && File.Exists(Mt); } }
  public static bool HasVoice { get { return Python != null && File.Exists(Path.Combine(Voice, "embedding.onnx")) && File.Exists(Path.Combine(Voice, "segmentation.onnx")); } }

  static string Script { get {
#if UITEST
      var t = Environment.GetEnvironmentVariable("TCUT_AI"); if (!string.IsNullOrEmpty(t)) return t;
#endif
      return Path.Combine(Tool.Root, @"cut\ai.py"); } }
  static void Run(string mode, string model, string src, string arg, List<Cue> cues, Cancel c, Action<Dictionary<string, object>> got) {
    var tmp = Path.Combine(Path.GetTempPath(), "teureum-" + Guid.NewGuid().ToString("N") + ".json"); string bad = null; bool done = false; var err = new StringBuilder();
    try {
      File.WriteAllText(tmp, U.ToJson(cues.Select(q => new Dictionary<string, object> { { "a", q.A }, { "b", q.B }, { "t", q.Text } }).ToArray()), new UTF8Encoding(false));
      var a = new List<string> { "-I", "-B", "-X", "utf8", Script, mode, model }; if (src == null) { a.Add(tmp); a.Add(arg); } else { a.Add(src); a.Add(arg); a.Add(tmp); }
      int rc = Tool.Run(Python, a, null, c, s => { if (!s.StartsWith("{")) return; var j = U.Obj(U.Json(s)); if (j.ContainsKey("error")) bad = U.S(j["error"]); else if (j.ContainsKey("done")) done = true; else got(j); }, null, err);
      if (bad != null || rc != 0 || !done) throw new CutError("AI 작업을 끝내지 못했습니다. " + (bad ?? Tool.Tail(err.ToString())));
    } finally { try { File.Delete(tmp); } catch { } }
  }
  public static void Translate(List<Cue> cues, string lang, Cancel c, Action<int, string> line, Action<double> tick) { Run("translate", Mt, null, lang, cues, c, j => { if (j.ContainsKey("t")) line((int)U.L(j["i"]), U.S(j["t"])); else tick(U.D(U.Get(j, "p"))); }); }
  public static void Speakers(Media m, List<Cue> cues, int count, Cancel c, Action<int, int> who, Action<double> tick) {
    var wav = Path.Combine(Path.GetTempPath(), "teureum-" + Guid.NewGuid().ToString("N") + ".wav");
    try { Tool.FFmpeg(new[] { "-i", m.Path, "-map", "0:" + m.Audio[0].Index, "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", "-af", "aresample=async=1:first_pts=0", wav }, null, c, null); Run("speakers", Voice, wav, count.ToString(), cues, c, j => { if (j.ContainsKey("s")) who((int)U.L(j["i"]), (int)U.L(j["s"])); else tick(U.D(U.Get(j, "p"))); }); }
    finally { try { File.Delete(wav); } catch { } }
  }
  public static void Read(List<Cue> cues, double dur, string lang, Cancel c, Action<Digest> show, Action<double> tick) {
    var d = new Digest(); Func<object, int> at = o => Math.Max(0, Math.Min(cues.Count - 1, (int)U.L(o)));
    Run("digest", Lm, null, lang, cues, c, j => {
      if (j.ContainsKey("p")) { tick(U.D(j["p"])); return; }
      if (j.ContainsKey("all")) { var x = U.Obj(j["all"]); d.Title = U.S(U.Get(x, "title")).Trim(); d.Summary = U.S(U.Get(x, "summary")).Trim(); d.Points = U.Arr(U.Get(x, "points")).Select(p => U.S(p).Trim()).Where(p => p.Length > 0).ToList(); show(d); return; }
      var r = U.Obj(U.Get(j, "part")); double gap = Math.Max(8, dur / 60);
      foreach (var o in U.Arr(U.Get(r, "chapters")).Select(U.Obj).OrderBy(x => U.L(U.Get(x, "line")))) { double t = d.Chapters.Count == 0 ? 0 : cues[at(U.Get(o, "line"))].A; var n = U.S(U.Get(o, "title")).Trim(); if (n.Length == 0 || d.Chapters.Count > 0 && t - d.Chapters[d.Chapters.Count - 1].Start < gap) continue; if (d.Chapters.Count > 0) d.Chapters[d.Chapters.Count - 1].End = t; d.Chapters.Add(new Chapter { Start = t, End = dur, Title = n }); }
      foreach (var o in U.Arr(U.Get(r, "highlights")).Select(U.Obj)) { int a = at(U.Get(o, "first")), b = at(U.Get(o, "last")); if (b < a) { int z = a; a = b; b = z; } if (b - a > 14) b = a + 14; double x = Math.Max(0, cues[a].A - 0.2), y = Math.Min(dur, cues[b].B + 0.3); if (d.High.All(h => y <= h.Start || x >= h.End)) d.High.Add(new Chapter { Start = x, End = y, Title = U.S(U.Get(o, "why")).Trim() }); }
      d.High.Sort((x, y) => x.Start.CompareTo(y.Start));
      foreach (var o in U.Arr(U.Get(r, "quiz")).Select(U.Obj)) { var ch = U.Arr(U.Get(o, "choices")).Select(x => U.S(x).Trim()).ToArray(); int n = (int)U.L(U.Get(o, "answer")); var q = U.S(U.Get(o, "question")).Trim(); if (q.Length > 0 && ch.Length == 4 && ch.Distinct().Count() == 4 && ch.All(x => x.Length > 0) && n >= 0 && n < 4) d.Quizzes.Add(new Quiz { Q = q, Choice = ch, Answer = n, T = cues[at(U.Get(o, "line"))].A }); }
      show(d);
    });
  }
  public static string Text(Digest d) {
    var b = new StringBuilder(); Action<string> l = s => b.Append(s).Append("\r\n"); if (d.Title.Length > 0) { l(d.Title); l(""); } if (d.Summary.Length > 0) { l(d.Summary); l(""); } foreach (var p in d.Points) l("- " + p);
    if (d.Chapters.Count > 0) { l(""); l("챕터"); foreach (var c in d.Chapters) l(U.Clock(c.Start, false) + "  " + c.Title); } if (d.High.Count > 0) { l(""); l("명장면"); foreach (var c in d.High) l(U.Clock(c.Start, false) + " - " + U.Clock(c.End, false) + "  " + c.Title); }
    if (d.Quizzes.Count > 0) { l(""); l("퀴즈"); int i = 1; foreach (var q in d.Quizzes) { l(i++ + ". " + q.Q); for (int k = 0; k < 4; k++) l("   " + "①②③④"[k] + " " + q.Choice[k]); } l(""); l("정답  " + string.Join("  ", d.Quizzes.Select((q, k) => k + 1 + ". " + "①②③④"[q.Answer]).ToArray())); } return b.ToString();
  }

  // ------------------------------------------------------------ 준비하기 (사용자가 단추를 눌렀을 때만)
  class Item { public string Path, Url, Hash; public long Size; public Item(string p, string u, string h, long s) { Path = p; Url = u; Hash = h; Size = s; } }
  const string HF = "https://huggingface.co/", TB = HF + "mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf/", SP = "https://github.com/k2-fsa/sherpa-onnx/releases/download/";
  static readonly Item Py = new Item("python.zip", "https://api.nuget.org/v3-flatcontainer/python/3.12.10/python.3.12.10.nupkg", "BBDA4DCF688A94211B62D50968A91B38F305D0B8D1ECD90269F74A86F8A0A4FCEBB7CA162A0753A47691EB3DF0C964009BD3D8194C6FD19AFAE8D5FD01E1CC0F", 14515433);
  static readonly Item[] Hear = {
    new Item(@"models\turbo-0a363e\config.json", TB + "config.json", "b0253ea6c0d3bea6b1e19e91a02acfd3b53f4467362efcb5a3e6b16c9b3a9b7e", 3000), new Item(@"models\turbo-0a363e\preprocessor_config.json", TB + "preprocessor_config.json", "7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711", 400),
    new Item(@"models\turbo-0a363e\tokenizer.json", TB + "tokenizer.json", "297b13372ac43916285644fb9687add3cc62ee2a1adb60da3dc25cc94c1871fd", 2700000), new Item(@"models\turbo-0a363e\vocabulary.json", TB + "vocabulary.json", "c69260f2ab26d659b7c398f9a2b2b48ed0df16c3b47d7326782fd9cba71690c1", 1100000),
    new Item(@"models\turbo-0a363e\model.bin", TB + "model.bin", "e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da", 1617884929),
    new Item(@"models\speaker\embedding.onnx", SP + "speaker-recongition-models/3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx", "53cab20ba8f2eb2f6e2d89ecc18e88ef3222169b61b4419cbc13666744a4574b", 28281165),
    new Item(@"models\speaker\segmentation.onnx", HF + "csukuangfj/sherpa-onnx-pyannote-segmentation-3-0/resolve/9403a6902bb58e3d5ae8c7e77c3422de279db2e0/model.onnx", "220ad67ca923bef2fa91f2390c786097bf305bceb5e261d4af67b38e938e1079", 5992913) };
  static readonly Item[] Talk = { new Item(@"models\index-3a0eca6\Index-Translate-2B.Q5_K_M.gguf", HF + "IndexTeam/Index-Translate-2B-GGUF/resolve/3a0eca6ce931d88d00614d427ab3ed8ff0743902/Index-Translate-2B.Q5_K_M.gguf", "2a869b5e374ff6121ee5191629fba8ff4a081951d56eec90d89771d7971465ee", 1454787072) };
  static readonly Item[] Think = { new Item(@"models\study-q4.gguf", HF + "unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf", "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597", 2497281120) };
  static readonly string[] Pip = { "faster-whisper==1.2.1", "ctranslate2==4.8.5", "av==18.1.0", "sherpa-onnx==2.0.4", "https://github.com/abetlen/llama-cpp-python/releases/download/v0.3.36/llama_cpp_python-0.3.36-py3-none-win_amd64.whl#sha256=ae5e88a2cf464e5a2dde7c8898c2d5c71cc24d03cac6396bf7509456bde0b9fb" };
  static List<Item> Missing(bool hear, bool talk, bool think) { return (hear ? Hear : new Item[0]).Where(i => !(Asr != null && i.Path.Contains("turbo"))).Concat(talk ? Talk : new Item[0]).Concat(think ? Think : new Item[0]).Where(i => !File.Exists(Path.Combine(Home, i.Path))).ToList(); }
  public static long Need(bool hear, bool talk, bool think) { return Missing(hear, talk, think).Sum(i => Math.Max(0, i.Size - Part(i))) + (Python == null ? 160000000 : 0); }
  static long Part(Item i) { var f = new FileInfo(Path.Combine(Home, i.Path) + ".part"); return f.Exists ? f.Length : 0; }
  static bool Same(string f, string hash, Cancel c) { using (var h = hash.Length > 64 ? (HashAlgorithm)SHA512.Create() : SHA256.Create()) using (var s = File.OpenRead(f)) { var b = new byte[1 << 20]; int n; while ((n = s.Read(b, 0, b.Length)) > 0) { c.Check(); h.TransformBlock(b, 0, n, b, 0); } h.TransformFinalBlock(b, 0, 0); return BitConverter.ToString(h.Hash).Replace("-", "").Equals(hash, StringComparison.OrdinalIgnoreCase); } }
  static void Fetch(Item it, string to, Cancel c, Action<long> add) {
    Directory.CreateDirectory(Path.GetDirectoryName(to)); var part = to + ".part"; long shown = File.Exists(part) ? new FileInfo(part).Length : 0; if (shown == it.Size && Same(part, it.Hash, c)) { File.Move(part, to); return; }
    for (int turn = 0; ; turn++) try {
        long have = File.Exists(part) ? new FileInfo(part).Length : 0; var q = (HttpWebRequest)WebRequest.Create(it.Url); q.UserAgent = "Teureum"; q.Timeout = q.ReadWriteTimeout = 60000; if (have > 0) q.AddRange(have);
        using (var r = (HttpWebResponse)q.GetResponse()) using (var s = r.GetResponseStream()) using (var f = new FileStream(part, r.StatusCode == HttpStatusCode.PartialContent ? FileMode.Append : FileMode.Create)) { if (f.Position > shown) { add(f.Position - shown); shown = f.Position; } var b = new byte[1 << 17]; int n; while ((n = s.Read(b, 0, b.Length)) > 0) { c.Check(); f.Write(b, 0, n); if (f.Position > shown) { add(f.Position - shown); shown = f.Position; } } }
        if (!Same(part, it.Hash, c)) { File.Delete(part); throw new IOException("받은 파일이 원본과 다릅니다."); } File.Move(part, to); return;
      } catch (Exception e) { if (e is OperationCanceledException) throw; var w = e as WebException; if (w != null && w.Response is HttpWebResponse && (int)((HttpWebResponse)w.Response).StatusCode == 416) File.Delete(part); if (turn >= 4) throw new CutError("내려받지 못했습니다. 다시 누르면 이어서 받습니다. " + e.Message); for (int i = 0; i < 20 * (turn + 1); i++) { c.Check(); System.Threading.Thread.Sleep(100); } }
  }
  public static void Prepare(bool hear, bool talk, bool think, Cancel c, Action<double, string> tick) {
    ServicePointManager.SecurityProtocol |= (SecurityProtocolType)3072; ServicePointManager.DefaultConnectionLimit = 8; Directory.CreateDirectory(Home); long all = Need(hear, talk, think), got = 0; var free = new DriveInfo(Path.GetPathRoot(Path.GetFullPath(Home))).AvailableFreeSpace; if (free < all * 1.1 + 1500000000) throw new CutError("저장 공간이 모자랍니다. " + U.Size((long)(all * 1.1) + 1500000000) + "가 필요합니다.");
    string what = "실행 환경을 받는 중"; Action<long> add = n => { got += n; tick(Math.Min(0.99, (double)got / all), what); }; tick(0, what);
    if (Python == null) {
      var baseDir = Path.Combine(Home, "python312"); var zip = Path.Combine(Home, Py.Path); if (!File.Exists(Path.Combine(baseDir, "python.exe"))) { if (!File.Exists(zip) || !Same(zip, Py.Hash, c)) { File.Delete(zip); Fetch(Py, zip, c, add); }
        var tmp = baseDir + ".new"; if (Directory.Exists(tmp)) Directory.Delete(tmp, true); var top = Path.GetFullPath(tmp) + Path.DirectorySeparatorChar; using (var z = ZipFile.OpenRead(zip)) foreach (var e in z.Entries) { if (!e.FullName.StartsWith("tools/") || e.Name.Length == 0) continue; var f = Path.GetFullPath(Path.Combine(tmp, Uri.UnescapeDataString(e.FullName.Substring(6)))); if (!f.StartsWith(top, StringComparison.OrdinalIgnoreCase)) continue; Directory.CreateDirectory(Path.GetDirectoryName(f)); e.ExtractToFile(f, true); c.Check(); } Directory.Move(tmp, baseDir); } File.Delete(zip);
      what = "실행 환경을 준비하는 중"; tick((double)got / all, what); var env = Path.Combine(Home, "cut-runtime"); var py = Path.Combine(env, @"Scripts\python.exe"); var err = new StringBuilder();
      Action<string, IEnumerable<string>> go = (x, a) => { err.Clear(); if (Tool.Run(x, a, null, c, s => { }, null, err) != 0) throw new CutError("실행 환경을 준비하지 못했습니다. " + Tool.Tail(err.ToString())); };
      if (!File.Exists(py) || Tool.Run(py, new[] { "-I", "-m", "pip", "--version" }, null, c, s => { }, null, err) != 0) go(Path.Combine(baseDir, "python.exe"), new[] { "-I", "-m", "venv", "--clear", env }); go(py, new[] { "-I", "-m", "pip", "--isolated", "--disable-pip-version-check", "install", "--no-input", "--only-binary=:all:", "--no-cache-dir", "--progress-bar", "off" }.Concat(Pip)); go(py, new[] { "-I", "-c", "import av, faster_whisper, ctranslate2, sherpa_onnx, llama_cpp" });
      File.WriteAllText(Path.Combine(Home, "cut.json"), U.ToJson(new Dictionary<string, object> { { "python", Path.Combine(env, @"Scripts\pythonw.exe") }, { "quality", Asr ?? Path.Combine(Home, @"models\turbo-0a363e") } }), new UTF8Encoding(false)); got = Math.Max(got, 160000000);
    }
    what = "AI 모델을 받는 중"; foreach (var i in Missing(hear, talk, think)) Fetch(i, Path.Combine(Home, i.Path), c, add); tick(1, "준비를 마쳤습니다.");
  }
}
