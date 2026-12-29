// 꾸미기: 가리기(모자이크·흐림·색), 글자와 그림, 소리 끄기. 시간은 원본 파일의 시각, 자리는 바로 세운 화면의 비율(0~1)
//  · 무손실로 저장할 때도 꾸민 부분의 프레임만 다시 만들고 나머지는 원본 그대로 옮긴다.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

class Fx {
  public int Src = -1; public double A, B = 1e9; public string Kind = "mosaic";   // mosaic | blur | fill | text | image | mute | beep | focus,  Src -1 은 모든 영상
  public double X = 0.35, Y = 0.35, W = 0.3, H = 0.3; public List<double[]> Path = new List<double[]>();   // { 시각, 왼쪽, 위 }
  public string Text = "", File = "", Color = "#FFFFFF", Style = "line"; public double Power = 0.5;
  public bool Region { get { return Kind == "mosaic" || Kind == "blur" || Kind == "fill"; } }
  public bool Stamp { get { return Kind == "text" || Kind == "image"; } }
  public bool Sound { get { return Kind == "mute" || Kind == "beep"; } }
  public bool On(int src, double a, double b) { return (Src < 0 || Src == src) && A < b - 1e-6 && B > a + 1e-6; }
  public Fx Copy() { var f = (Fx)MemberwiseClone(); f.Path = Path.Select(p => p.ToArray()).ToList(); return f; }
  public double[] At(double t) {
    if (Path.Count == 0) return new[] { X, Y }; var p = Path[0]; if (t <= p[0]) return new[] { p[1], p[2] };
    foreach (var q in Path.Skip(1)) { if (t < q[0]) { double k = (t - p[0]) / Math.Max(1e-6, q[0] - p[0]); return new[] { p[1] + (q[1] - p[1]) * k, p[2] + (q[2] - p[2]) * k }; } p = q; } return new[] { p[1], p[2] };
  }
  public void Put(double t, double x, double y) { X = Math.Max(0, Math.Min(1 - W, x)); Y = Math.Max(0, Math.Min(1 - H, y)); Path.RemoveAll(p => Math.Abs(p[0] - t) < 0.02); Path.Add(new[] { t, X, Y }); Path = Path.OrderBy(p => p[0]).ToList(); }
  public object[] Save() { return new object[] { Src, A, B, Kind, X, Y, W, H, Path.Select(p => (object)p.Select(v => (object)v).ToArray()).ToArray(), Text, File, Color, Style, Power }; }
  public static Fx Load(object o) {
    var a = U.Arr(o).ToArray(); if (a.Length < 14) return null; var f = new Fx { Src = (int)U.L(a[0]), A = U.D(a[1]), B = U.D(a[2]), Kind = U.S(a[3]), X = U.D(a[4]), Y = U.D(a[5]), W = U.D(a[6]), H = U.D(a[7]), Text = U.S(a[9]), File = U.S(a[10]), Color = U.S(a[11]), Style = U.S(a[12]), Power = U.D(a[13]) };
    f.W = Math.Max(0.01, Math.Min(1, f.W)); f.H = Math.Max(0.01, Math.Min(1, f.H)); f.X = Math.Max(0, Math.Min(1 - f.W, f.X)); f.Y = Math.Max(0, Math.Min(1 - f.H, f.Y)); f.Power = Math.Max(0, Math.Min(1, f.Power));
    foreach (var p in U.Arr(a[8]).Take(50000)) { var q = U.Arr(p).Select(U.D).ToArray(); if (q.Length == 3) f.Path.Add(new[] { q[0], Math.Max(0, Math.Min(1 - f.W, q[1])), Math.Max(0, Math.Min(1 - f.H, q[2])) }); } f.Path = f.Path.OrderBy(p => p[0]).ToList();
    if (!new[] { "mosaic", "blur", "fill", "text", "image", "mute", "beep", "focus", "crop" }.Contains(f.Kind) || !System.Text.RegularExpressions.Regex.IsMatch(f.Color, "^#[0-9A-Fa-f]{6}$")) return null; return f;
  }
  public string Label() { switch (Kind) { case "mosaic": return "모자이크"; case "blur": return "흐리게"; case "fill": return "색으로 덮기"; case "text": return "글자  " + Text.Replace("\n", " "); case "image": return "그림  " + System.IO.Path.GetFileName(File); case "mute": return "소리 끄기"; case "beep": return "삐 소리"; case "crop": return "화면 잘라내기"; default: return "따라갈 사람"; } }

  // ffmpeg 식: 시각에 따라 꺾은선으로 움직이는 값. at 은 화면의 첫 시각
  static string Move(Fx f, int k, double at) { return f.Path.Count == 0 ? U.N(k == 1 ? f.X : f.Y) : f.Path.Count == 1 ? U.N(f.Path[0][k]) : Leg(f.Path, k, at, 0, f.Path.Count - 1); }
  static string Leg(List<double[]> p, int k, double at, int i, int j) {
    if (j - i > 1) { int m = (i + j) / 2; string l = Leg(p, k, at, i, m), r = Leg(p, k, at, m, j); return l == r ? l : "if(lt(t," + U.N(p[m][0] - at) + ")," + l + "," + r + ")"; }
    double d = p[j][0] - p[i][0], v = (p[j][k] - p[i][k]) / Math.Max(1e-6, d); return U.N(p[i][k]) + (Math.Abs(v) < 1e-7 ? "" : (v < 0 ? "-" : "+") + Math.Abs(v).ToString("0.########", U.C) + "*clip(t-(" + U.N(p[i][0] - at) + "),0," + U.N(d) + ")");
  }
  static string When(Fx f, double at, double eps) { return ":enable='gte(t," + U.N(f.A - at - eps) + ")*lt(t," + U.N(Math.Min(f.B, 1e7) - at - eps) + ")'"; }
  // 한 영상에 차례로 거는 필터 묶음. w,h 는 지금 화면의 화소, hdr 이면 글자와 그림을 눈부시지 않게 낮춘다
  public static string Graph(IEnumerable<Fx> list, double at, double eps, int w, int h, bool stamp, bool hdr, string matrix, bool full, Func<Fx, string> file, Func<string> id) {
    var r = new List<string>();
    foreach (var f in list) {
      if (f.Region && !stamp) {
        string a = id(), b = id(), c = id(); int bw = Math.Max(4, (int)(f.W * w / 2) * 2), bh = Math.Max(4, (int)(f.H * h / 2) * 2); var x = Move(f, 1, at); var y = Move(f, 2, at);
        double side = Math.Min(bw, bh); int cell = Math.Max(4, (int)(side * (0.06 + 0.2 * f.Power))); var c3 = f.Color.Replace("#", "0x");
        var how = f.Kind == "mosaic" ? "pixelize=w=" + cell + ":h=" + cell : f.Kind == "blur" ? "gblur=sigma=" + U.N(Math.Max(3, side * (0.05 + 0.15 * f.Power))) + ":steps=2" : "drawbox=c=" + c3 + ":t=fill";
        r.Add("split[" + a + "][" + b + "];[" + b + "]crop=" + bw + ":" + bh + ":x='iw*(" + x + ")':y='ih*(" + y + ")'," + how + "[" + c + "];[" + a + "][" + c + "]overlay=x='W*(" + x + ")':y='H*(" + y + ")':format=auto" + When(f, at, eps));
      } else if (f.Stamp && stamp) {
        string a = id(), b = id(); int iw = Math.Max(2, (int)Math.Round(f.W * w)), ih = Math.Max(2, (int)Math.Round(f.H * h));
        r.Add("null[" + a + "];movie=" + file(f) + ",format=rgba,scale=" + iw + ":" + ih + ":flags=lanczos" + (hdr ? ",colorchannelmixer=rr=0.58:gg=0.58:bb=0.58" : "") + ",scale=out_color_matrix=" + matrix + ":out_range=" + (full ? "pc" : "tv") + ",format=" + (hdr ? "yuva420p10le" : "yuva420p") + "[" + b + "];[" + a + "][" + b + "]overlay=x='W*(" + Move(f, 1, at) + ")':y='H*(" + Move(f, 2, at) + ")':format=auto" + When(f, at, eps));
      }
    }
    return string.Join(",", r.ToArray());
  }
  // 세로 화면에서 잘라 볼 가로 자리: 대상의 한가운데가 보이게
  public static string Focus(Fx f, double at) { return "clip((" + Move(f, 1, at) + "+" + U.N(f.W / 2) + ")*iw-ow/2,0,iw-ow)"; }
}

// 대상 따라가기: 작은 흑백 화면에서 처음 고른 모양과 가장 닮은 자리를 찾아간다
static class Follow {
  // 점수가 낮으면 그 자리에 머물며 더 넓게 찾는다. lost 는 놓친 비율
  public static List<double[]> Run(Media m, double from, double to, double x, double y, double w, double h, Cancel c, Action<double> tick, out double lost) {
    double aw = m.Turned ? m.Video.H : m.Video.W, ah = m.Turned ? m.Video.W : m.Video.H; var sp = m.Video.Sar.Split(':'); double sr = U.D(sp[0]) / Math.Max(1, U.D(sp[1])); if (sr <= 0) sr = 1; if (m.Turned) ah *= sr; else aw *= sr;
    int W = aw >= ah ? 512 : Math.Max(64, (int)(512 * aw / ah) / 2 * 2), H = aw >= ah ? Math.Max(64, (int)(512 * ah / aw) / 2 * 2) : 512; double fps = Math.Min(15, m.Video.Fps > 0 ? m.Video.Fps : 15);
    int tw = Math.Max(8, (int)(w * W)), th = Math.Max(8, (int)(h * H)); tw = Math.Min(tw, W); th = Math.Min(th, H); int px = (int)(x * W), py = (int)(y * H); px = Math.Max(0, Math.Min(W - tw, px)); py = Math.Max(0, Math.Min(H - th, py));
    int sx = Math.Max(1, tw / 24), sy = Math.Max(1, th / 24), nx = (tw - 1) / sx + 1, ny = (th - 1) / sy + 1, n = nx * ny; var first = new double[n]; var now = new double[n]; var buf = new byte[W * H]; int have = 0, k = 0, miss = 0, run = 0; var path = new List<double[]>(); double vx = 0, vy = 0;
    Func<double[], int, int, double> score = (t, ox, oy) => { double s = 0, ss = 0, d = 0; int q = 0; for (int j = 0; j < ny; j++) { int o = (oy + j * sy) * W + ox; for (int i = 0; i < nx; i++) { double v = buf[o + i * sx]; s += v; ss += v * v; d += v * t[q++]; } } double e = ss - s * s / n; return e < n * 2 ? -1 : d / Math.Sqrt(e); };   // t 는 평균 0, 크기 1
    Action<double[], int, int> take = (t, ox, oy) => { int q = 0; double s = 0; for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) { t[q] = buf[(oy + j * sy) * W + ox + i * sx]; s += t[q++]; } s /= n; double e = 0; for (q = 0; q < n; q++) { t[q] -= s; e += t[q] * t[q]; } e = Math.Sqrt(Math.Max(e, 1e-6)); for (q = 0; q < n; q++) t[q] /= e; };
    Action frame = () => {
      double t = from + k / fps; if (k == 0) { take(first, px, py); take(now, px, py); path.Add(new[] { t, x, y }); k++; return; }
      int r = Math.Max(10, (int)(Math.Max(tw, th) * 0.5)) + run * 6; r = Math.Min(r, 160); int gx = (int)Math.Round(px + vx), gy = (int)Math.Round(py + vy), bx = px, by = py; double best = -2; Func<int, int, double> both = (ox, oy) => Math.Max(score(now, ox, oy), score(first, ox, oy)) - 0.0004 * (Math.Abs(ox - gx) + Math.Abs(oy - gy));
      int step = r > 48 ? 3 : 2; for (int oy = Math.Max(0, gy - r); oy <= Math.Min(H - th, gy + r); oy += step) for (int ox = Math.Max(0, gx - r); ox <= Math.Min(W - tw, gx + r); ox += step) { double s = both(ox, oy); if (s > best) { best = s; bx = ox; by = oy; } }
      int cx = bx, cy = by; for (int oy = Math.Max(0, cy - step); oy <= Math.Min(H - th, cy + step); oy++) for (int ox = Math.Max(0, cx - step); ox <= Math.Min(W - tw, cx + step); ox++) { double s = both(ox, oy); if (s > best) { best = s; bx = ox; by = oy; } }
      if (best < 0.55) { miss++; run++; vx = vy = 0; } else { vx = (bx - px) * 0.7; vy = (by - py) * 0.7; px = bx; py = by; run = 0; if (best > 0.8) { var g = new double[n]; take(g, px, py); double e = 0; for (int q = 0; q < n; q++) { now[q] = now[q] * 0.85 + g[q] * 0.15; e += now[q] * now[q]; } e = Math.Sqrt(e); for (int q = 0; q < n; q++) now[q] /= e; } }
      path.Add(new[] { t, Math.Max(0, Math.Min(1 - w, x + (px - (double)(int)(x * W)) / W)), Math.Max(0, Math.Min(1 - h, y + (py - (double)(int)(y * H)) / H)) }); k++; if (tick != null) tick((t - from) / Math.Max(0.1, to - from));
    };
    double pre = Renderer.Loose(m) ? 15 : 0.5, abs = from + m.Start, ss0 = from - pre; var a = new List<string> { "-hide_banner", "-nostdin", "-v", "error" }; if (ss0 > 0) { a.Add("-ss"); a.Add(U.N(ss0)); }
    a.AddRange(new[] { "-copyts", "-t", U.N(to - from + pre + 1), "-i", m.Path, "-map", "0:" + m.Video.Index, "-an", "-sn", "-vf", "trim=start=" + U.N(abs - m.Frame * 0.3) + ":end=" + U.N(to + m.Start) + ",setpts=PTS-" + U.N(abs) + "/TB,fps=" + U.N(fps) + ",scale=" + W + ":" + H + ":flags=area,format=gray", "-f", "rawvideo", "-" });
    var err = new StringBuilder(); int rc = Tool.Run(Tool.FF, a, null, c, null, (b, len) => { int i = 0; while (i < len) { int z = Math.Min(len - i, buf.Length - have); Buffer.BlockCopy(b, i, buf, have, z); have += z; i += z; if (have == buf.Length) { have = 0; frame(); } } }, err);
    if (path.Count == 0) throw new CutError("따라갈 화면을 읽지 못했습니다. " + Tool.Tail(err.ToString())); lost = path.Count < 2 ? 0 : (double)miss / (path.Count - 1);
    for (double tol = 0.0015; ; tol = Math.Min(0.006, tol * 1.5)) { var s = Thin(path, tol); if (s.Count <= 300 || tol >= 0.006) return s; }   // 벗어남은 화면의 0.6%를 넘지 않는다
  }
  // 거의 곧게 움직인 곳의 점을 덜어 낸다
  static List<double[]> Thin(List<double[]> p, double tol) {
    if (p.Count < 3) return p.ToList(); var keep = new bool[p.Count]; keep[0] = keep[p.Count - 1] = true; var st = new Stack<int[]>(); st.Push(new[] { 0, p.Count - 1 });
    while (st.Count > 0) { var q = st.Pop(); int a = q[0], b = q[1], at = -1; double worst = tol; for (int i = a + 1; i < b; i++) { double k = (p[i][0] - p[a][0]) / Math.Max(1e-9, p[b][0] - p[a][0]), d = Math.Max(Math.Abs(p[a][1] + (p[b][1] - p[a][1]) * k - p[i][1]), Math.Abs(p[a][2] + (p[b][2] - p[a][2]) * k - p[i][2])); if (d > worst) { worst = d; at = i; } } if (at > 0) { keep[at] = true; st.Push(new[] { a, at }); st.Push(new[] { at, b }); } }
    return p.Where((x, i) => keep[i]).ToList();
  }
}

// 화면에 새기는 자막의 모양
static class AssFile {
  static string T(double t) { long c = Math.Max(0, (long)Math.Round(t * 100)); return string.Format("{0}:{1:00}:{2:00}.{3:00}", c / 360000, c / 6000 % 60, c / 100 % 60, c % 100); }
  static string Esc(string s) { return s.Replace("\\", "＼").Replace("{", "(").Replace("}", ")").Replace("\r", "").Replace("\n", "\\N"); }
  static string Flat(string s) { return new string(s.Where(ch => !char.IsWhiteSpace(ch)).ToArray()); }
  // 대사 안의 낱말과 시각. 받아쓴 시각이 없거나 글을 고쳤으면 글자 수로 나눈다
  static List<KeyValuePair<double, string>> Words(Cue c) {
    var r = new List<KeyValuePair<double, string>>(); if (c.Words != null && c.WordText != null && c.Words.Count == c.WordText.Count && Flat(string.Concat(c.WordText.ToArray())) == Flat(c.Text)) { for (int i = 0; i < c.Words.Count; i++) r.Add(new KeyValuePair<double, string>(c.Words[i][0], c.WordText[i])); return r; }
    var w = System.Text.RegularExpressions.Regex.Matches(c.Text, @"\S+\s*").Cast<System.Text.RegularExpressions.Match>().Select(x => x.Value).ToList(); double all = Math.Max(1, w.Sum(x => x.Trim().Length)), at = c.A; foreach (var x in w) { r.Add(new KeyValuePair<double, string>(at, x)); at += (c.B - c.A) * x.Trim().Length / all; } return r;
  }
  public static void Write(string path, IEnumerable<Cue> cues, int w, int h, string style, string pos, bool hdr) {
    double m = Math.Min(w, h), fs = m * (style == "big" || style == "word" ? 0.088 : 0.066) * 1.0; int an = pos == "top" ? 8 : pos == "middle" ? 5 : 2; bool box = style == "box"; string white = hdr ? "&H00949494" : "&H00FFFFFF", hot = hdr ? "&H00208F94" : "&H0033DDFF", white2 = white.Substring(4), hot2 = hot.Substring(4);
    var b = new StringBuilder("[Script Info]\nScriptType: v4.00+\nPlayResX: " + w + "\nPlayResY: " + h + "\nWrapStyle: 0\nScaledBorderAndShadow: yes\nYCbCr Matrix: None\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n");
    b.Append("Style: D,Malgun Gothic," + U.N(Math.Round(fs)) + "," + (style == "yellow" ? hot : white) + "," + white + "," + (box ? "&H50000000" : "&H00000000") + ",&H50000000,-1,0,0,0,100,100,0,0," + (box ? 3 : 1) + "," + U.N(box ? m * 0.012 : m * (style == "big" || style == "word" ? 0.0085 : 0.005)) + ",0," + an + "," + (int)(w * 0.06) + "," + (int)(w * 0.06) + "," + (int)(h * (h > w ? 0.16 : 0.076)) + ",1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n");
    foreach (var c in cues) {
      if (style != "word") { b.Append("Dialogue: 0," + T(c.A) + "," + T(c.B) + ",D,,0,0,0,," + Esc(c.Text) + "\n"); continue; }
      var l = Words(c); for (int i = 0; i < l.Count; i++) { double s = i == 0 ? c.A : Math.Max(c.A, l[i].Key), e = i + 1 < l.Count ? Math.Min(c.B, l[i + 1].Key) : c.B; if (e - s < 0.01) continue; b.Append("Dialogue: 0," + T(s) + "," + T(e) + ",D,,0,0,0,,"); for (int k = 0; k < l.Count; k++) b.Append(k == i ? "{\\1c&H" + hot2 + "&}" + Esc(l[k].Value) + "{\\1c&H" + white2 + "&}" : Esc(l[k].Value)); b.Append("\n"); }
    }
    File.WriteAllText(path, b.ToString(), new UTF8Encoding(false));
  }
}
