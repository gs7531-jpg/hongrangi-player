// 창 없이 돌리는 입구: HongrangiCut.exe --job 작업.json 결과.json  (시험과 자동화용)
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

static class Cli {
  public static void Fill(Options o, Dictionary<string, object> d) {
    foreach (var f in typeof(Options).GetFields()) { object v; if (!d.TryGetValue(f.Name, out v) || v == null) continue;
      f.SetValue(o, f.FieldType == typeof(double) ? U.D(v) : f.FieldType == typeof(int) ? (int)U.L(v) : f.FieldType == typeof(bool) ? Convert.ToBoolean(v) : (object)U.S(v)); }
  }
  // 틀음에서 고른 반복 구간 바로 저장: --quick 영상 시작 끝 [자막]
  public static int Quick(string[] a) {
    var r = new Dictionary<string, object>();
    try {
      var m = Media.Open(a[1], null); var ext = Path.GetExtension(m.Path).ToLowerInvariant(); ext = m.Video == null ? ".m4a" : ext == ".mkv" || ext == ".webm" ? ".mkv" : ext == ".mov" ? ".mov" : ".mp4"; var o = new Options(); List<Cue> cues = null; if (a.Length > 4 && a[4].StartsWith("#")) { var st = m.Subs.FirstOrDefault(x => "#" + x.Index == a[4] && SubFile.TextCodec(x.Codec)); if (st != null) cues = SubFile.Embedded(m, st, Path.GetTempPath(), null); } else if (a.Length > 4 && File.Exists(a[4])) cues = SubFile.Read(a[4]); if (m.Video == null) o.Mode = "audio";
      var res = new Renderer { Sources = new List<Media> { m }, Cues = new List<List<Cue>> { cues }, O = o }.Run(new List<Seg> { new Seg { A = U.D(a[2]), B = Math.Min(m.Duration, U.D(a[3])) } }, U.Free(Path.Combine(Path.GetDirectoryName(m.Path), Path.GetFileNameWithoutExtension(m.Path) + "_자름" + ext)));
      r["ok"] = true; r["path"] = res.Path; r["note"] = res.Note; r["seconds"] = res.Seconds;
    } catch (Exception e) { r["ok"] = false; r["error"] = e.Message; }
    var b = new UTF8Encoding(false).GetBytes(U.ToJson(r)); using (var s = Console.OpenStandardOutput()) s.Write(b, 0, b.Length); return (bool)r["ok"] ? 0 : 1;
  }
  public static int Run(string job, string outp) {
    var r = new Dictionary<string, object>();
    try {
      var j = U.Obj(U.Json(File.ReadAllText(job, Encoding.UTF8))); var o = new Options(); Fill(o, U.Obj(U.Get(j, "options")));
      var src = U.Arr(U.Get(j, "sources")).Select(x => Media.Open(U.S(x), null)).ToList(); var subs = U.Arr(U.Get(j, "subs")).Select(x => U.S(x)).ToList();
      var cues = src.Select((m, i) => i < subs.Count && subs[i].Length > 0 ? SubFile.Read(subs[i]) : null).ToList();
      var segs = U.Arr(U.Get(j, "segs")).Select(x => { var a = U.Arr(x).ToArray(); return new Seg { Src = (int)U.L(a[0]), A = U.D(a[1]), B = U.D(a[2]), Speed = a.Length > 3 ? U.D(a[3]) : 1 }; }).ToList();
      var fx = U.Arr(U.Get(j, "fx")).Select(x => Fx.Load(x)).Where(x => x != null).ToList(); foreach (var f in fx) if (f.Style == "follow") { double lost; f.Path = Follow.Run(src[f.Src], f.A, Math.Min(f.B, src[f.Src].Duration), f.X, f.Y, f.W, f.H, null, null, out lost); r["path_" + fx.IndexOf(f)] = f.Path.Select(p => (object)p).ToArray(); r["lost"] = lost; }
      var res = new Renderer { Sources = src, Cues = cues, Fx = fx, O = o }.Run(segs, U.Free(U.S(U.Get(j, "output"))));
      r["ok"] = true; r["path"] = res.Path; r["sub"] = res.SubPath; r["note"] = res.Note; r["frames"] = res.Frames; r["copied"] = res.Copied; r["checked"] = res.Checked; r["seconds"] = res.Seconds; r["duration"] = res.Duration;
    } catch (Exception e) { r["ok"] = false; r["error"] = e.Message; if (!(e is CutError)) r["trace"] = e.ToString(); }
    File.WriteAllText(outp, U.ToJson(r), new UTF8Encoding(false)); return (bool)r["ok"] ? 0 : 1;
  }
}
