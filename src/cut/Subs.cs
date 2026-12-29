// 자막 읽기(SRT·VTT·SMI·ASS·내장), 자른 구간에 맞춰 시각 옮기기, SRT 쓰기
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;

class Cue { public double A, B; public string Text; public int Who = -1; public List<double[]> Words; public List<string> WordText; }

static class SubFile {
  public static readonly string[] Ext = { ".srt", ".smi", ".sami", ".vtt", ".ass", ".ssa" };
  static string Decode(string path) {
    var b = File.ReadAllBytes(path);
    if (b.Length > 2 && b[0] == 0xEF && b[1] == 0xBB) return Encoding.UTF8.GetString(b, 3, b.Length - 3);
    if (b.Length > 1 && b[0] == 0xFF && b[1] == 0xFE) return Encoding.Unicode.GetString(b, 2, b.Length - 2);
    if (b.Length > 1 && b[0] == 0xFE && b[1] == 0xFF) return Encoding.BigEndianUnicode.GetString(b, 2, b.Length - 2);
    try { return new UTF8Encoding(false, true).GetString(b); } catch { return Encoding.GetEncoding(949).GetString(b); }
  }
  static double T(string h, string m, string s, string f) { return U.D(h) * 3600 + U.D(m) * 60 + U.D(s) + U.D("0." + f); }
  static string Plain(string s) {
    s = Regex.Replace(s, @"\{\\[^}]*\}", ""); s = Regex.Replace(s, @"<br\s*/?>", "\n", RegexOptions.IgnoreCase); s = Regex.Replace(s, "<[^>]*>", "");
    s = System.Web.HttpUtility.HtmlDecode(s).Replace('\u00a0', ' ');
    return string.Join("\n", s.Replace("\r", "").Split('\n').Select(x => x.Trim()).Where(x => x.Length > 0).ToArray());
  }
  public static List<Cue> Read(string path) {
    var t = Decode(path); var x = Path.GetExtension(path).ToLowerInvariant(); var r = new List<Cue>();
    if (x == ".smi" || x == ".sami") {
      var cls = new Dictionary<string, List<Cue>>(StringComparer.OrdinalIgnoreCase);
      foreach (Match m in Regex.Matches(t, @"<SYNC\s+Start\s*=\s*""?(-?\d+)""?[^>]*>(.*?)(?=<SYNC|</BODY|\z)", RegexOptions.IgnoreCase | RegexOptions.Singleline))
        foreach (Match p in Regex.Matches(m.Groups[2].Value, @"(?:<P(?:\s+Class\s*=\s*""?(\w+)""?)?[^>]*>)?(.*?)(?=<P[\s>]|\z)", RegexOptions.IgnoreCase | RegexOptions.Singleline)) {
          if (p.Length == 0) continue;
          var k = p.Groups[1].Value; List<Cue> l; if (!cls.TryGetValue(k, out l)) cls[k] = l = new List<Cue>();
          double at = U.D(m.Groups[1].Value) / 1000; if (l.Count > 0 && l[l.Count - 1].B < 0) l[l.Count - 1].B = at;
          var s = Plain(p.Groups[2].Value.Replace("\n", " ")); if (s.Length > 0) l.Add(new Cue { A = at, B = -1, Text = s });
        }
      if (cls.Count > 0) r = cls.OrderByDescending(k => k.Key.ToUpperInvariant().Contains("KR") ? 1 : 0).ThenByDescending(k => k.Value.Count).First().Value;
      foreach (var c in r) if (c.B < 0) c.B = c.A + 4;
    } else if (x == ".ass" || x == ".ssa") {
      foreach (Match m in Regex.Matches(t, @"^Dialogue:\s*[^,]*,\s*(\d+):(\d+):(\d+)[.:](\d+),\s*(\d+):(\d+):(\d+)[.:](\d+),(?:[^,]*,){6}(.*)$", RegexOptions.Multiline)) {
        if (Regex.IsMatch(m.Groups[9].Value, @"\\p[1-9]")) continue;
        var s = Plain(m.Groups[9].Value.Replace("\\N", "\n").Replace("\\n", "\n").Replace("\\h", " ")); var g = m.Groups;
        if (s.Length > 0) r.Add(new Cue { A = T(g[1].Value, g[2].Value, g[3].Value, g[4].Value), B = T(g[5].Value, g[6].Value, g[7].Value, g[8].Value), Text = s });
      }
    } else {
      foreach (Match m in Regex.Matches(t.Replace("\r", "") + "\n\n", @"(?:(\d+):)?(\d+):(\d+)[,.](\d+)\s*-->\s*(?:(\d+):)?(\d+):(\d+)[,.](\d+)[^\n]*\n(.*?)(?=\n\s*\n|\n\d+\n(?:\d+:)?\d+:\d+[,.]\d+\s*-->)", RegexOptions.Singleline)) {
        var g = m.Groups; var s = Plain(g[9].Value);
        if (s.Length > 0) r.Add(new Cue { A = T(g[1].Value, g[2].Value, g[3].Value, g[4].Value), B = T(g[5].Value, g[6].Value, g[7].Value, g[8].Value), Text = s });
      }
    }
    return r.Where(c => c.B > c.A).OrderBy(c => c.A).ToList();
  }
  // 영상 옆의 자막: 같은 이름이거나 "이름.언어.srt"
  public static List<string> Beside(string media) {
    var r = new List<string>();
    try {
      var dir = Path.GetDirectoryName(media); var n = Path.GetFileNameWithoutExtension(media);
      foreach (var f in Directory.GetFiles(dir)) {
        if (!Ext.Contains(Path.GetExtension(f).ToLowerInvariant())) continue;
        var s = Path.GetFileNameWithoutExtension(f);
        if (s.Equals(n, StringComparison.OrdinalIgnoreCase) || s.StartsWith(n + ".", StringComparison.OrdinalIgnoreCase)) r.Add(f);
      }
    } catch { }
    return r.OrderBy(f => f.Length).ToList();
  }
  public static bool TextCodec(string c) { return c == "subrip" || c == "ass" || c == "ssa" || c == "mov_text" || c == "webvtt" || c == "text"; }
  public static Track Best(Media m) { return m.Subs.Where(x => TextCodec(x.Codec)).OrderByDescending(x => x.Lang == "kor" || x.Lang == "ko" ? 1 : 0).FirstOrDefault(); }
  public static List<Cue> Embedded(Media m, Track t, string tmp, Cancel cancel) {
    var o = Path.Combine(tmp, "emb" + t.Index + "_" + Guid.NewGuid().ToString("N").Substring(0, 6) + ".srt");
    Tool.FFmpeg(new[] { "-i", m.Path, "-map", "0:" + t.Index, "-c:s", "srt", o }, tmp, cancel, null);
    try { return Read(o); } finally { try { File.Delete(o); } catch { } }
  }
  // cues 를 [a,b) 구간만 남겨 offset 위치로 옮긴다
  public static IEnumerable<Cue> Cut(IEnumerable<Cue> cues, double a, double b, double offset, double speed) {
    foreach (var c in cues) {
      double s = Math.Max(c.A, a), e = Math.Min(c.B, b);
      if (e - s < 0.08) continue;
      var q = new Cue { A = offset + (s - a) / speed, B = offset + (e - a) / speed, Text = c.Text }; if (c.Words != null) { q.Words = c.Words.Select(w => new[] { offset + (w[0] - a) / speed, offset + (w[1] - a) / speed }).ToList(); q.WordText = c.WordText; }
      yield return q;
    }
  }
  public static List<Cue> Merge(List<Cue> l) {   // 이어진 구간에서 둘로 갈라진 같은 대사는 다시 하나로
    var r = new List<Cue>();
    foreach (var c in l.OrderBy(x => x.A)) {
      var p = r.Count > 0 ? r[r.Count - 1] : null;
      if (p != null && p.Text == c.Text && c.A - p.B < 0.05) p.B = Math.Max(p.B, c.B); else r.Add(c);
    }
    return r;
  }
  static string Stamp(double t) { long m = Math.Max(0, (long)Math.Round(t * 1000)); return string.Format("{0:00}:{1:00}:{2:00},{3:000}", m / 3600000, m / 60000 % 60, m / 1000 % 60, m % 1000); }
  public static void Write(string path, IEnumerable<Cue> cues) {
    var b = new StringBuilder(); int i = 1;
    foreach (var c in cues) b.Append(i++).Append("\r\n").Append(Stamp(c.A)).Append(" --> ").Append(Stamp(c.B)).Append("\r\n").Append(c.Text.Replace("\n", "\r\n")).Append("\r\n\r\n");
    File.WriteAllText(path, b.ToString(), new UTF8Encoding(false));
  }
}
