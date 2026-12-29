// 시간 막대: 장면 띠, 소리 파형, 남긴 구간, 고른 구간, 재생 위치
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading;
using System.Windows;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;

class Timeline : FrameworkElement {
  public Media M; public Wave W; public List<Seg> Segs = new List<Seg>(); public int Src; public Seg Active; public List<double[]> Ghost = new List<double[]>(); public List<Mark> Marks = new List<Mark>();
  public List<Fx> Fxs = new List<Fx>(); public Fx FxOn;
  public double Pos, SelA = -1, SelB = -1, From, Span = 1;
  public event Action<double> Seek; public event Action Selected; public event Action<Seg, bool> Edited; public event Action EditBegin;
  static Brush B(string c) { var b = (Brush)new BrushConverter().ConvertFromString(c); b.Freeze(); return b; }
  static Pen P(string c, double w) { var p = new Pen(B(c), w); p.Freeze(); return p; }
  static readonly Brush bg = B("#141925"), cover = B("#C8141925"), wave = B("#FFC69C"), waveOff = B("#4A566F"), dim = B("#8E9AB2"), sel = B("#40FFAA77"), ghost = B("#59FF6F61"), hot = B("#FFAA77"), fxB = B("#7CC4FF"), white = B("#FFF6E8");
  static readonly Pen line = P("#2B3447", 1), edge = P("#FFAA77", 2), actP = P("#FFF6E8", 2), headP = P("#FFFFFF", 1.6), markP = P("#7FA7FF", 1);
  const double R = 22, F = 58; double WaveTop { get { return R + F + 4; } } double H { get { return ActualHeight - 6; } }
  static readonly Typeface face = new Typeface("Malgun Gothic");
  int drag; Seg dSeg; double dAt; Point down; double panFrom;
  public Timeline() { Focusable = false; ClipToBounds = true; }
  public double X(double t) { return (t - From) / Span * ActualWidth; } public double T(double x) { return Math.Max(0, Math.Min(M == null ? 0 : M.Duration, From + x / Math.Max(1, ActualWidth) * Span)); }
  public void Show(Media m, Wave w, int src) { M = m; W = w; Src = src; From = 0; Span = m.Duration; SelA = SelB = -1; Pos = 0; Ghost.Clear(); InvalidateVisual(); }
  public void Reveal(double t) { if (M == null || drag != 0) return; if (t < From || t > From + Span) { From = Math.Max(0, Math.Min(M.Duration - Span, t - Span * 0.1)); } }
  FormattedText Txt(string s, double z, Brush b) { return new FormattedText(s, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, face, z, b, VisualTreeHelper.GetDpi(this).PixelsPerDip); }

  // 장면 띠: 보이는 칸만 뒤에서 뽑는다
  public void Forget() { thumbs.Clear(); lock (want) want.Clear(); }
  readonly Dictionary<string, BitmapSource> thumbs = new Dictionary<string, BitmapSource>(); readonly List<string> want = new List<string>(); bool busy; Cancel thumbCancel = new Cancel();
  double Cell { get { double a = M.Video == null ? 1.6 : (M.Turned ? (double)M.Video.H / M.Video.W : (double)M.Video.W / M.Video.H); return Math.Max(30, Math.Min(150, F * a)); } }
  double Grid() { double raw = Span * Cell / Math.Max(1, ActualWidth), g = M.Duration; while (g / 2 >= raw * 0.75) g /= 2; return g; }
  void Pump() {
    if (busy) return; string k = null; lock (want) if (want.Count > 0) { k = want[0]; want.RemoveAt(0); } if (k == null) return; busy = true; var m = M; var c = thumbCancel;
    ThreadPool.QueueUserWorkItem(_ => { BitmapSource bmp = null; try { var b = Analyze.Thumb(m, U.D(k.Substring(k.IndexOf('|') + 1)), 116, c); if (b.Length > 0) bmp = Decode(b); } catch { }
      Dispatcher.BeginInvoke(new Action(() => { busy = false; thumbs[k] = bmp; InvalidateVisual(); Pump(); })); });
  }
  public static BitmapSource Decode(byte[] b) { var i = new BitmapImage(); i.BeginInit(); i.CacheOption = BitmapCacheOption.OnLoad; i.StreamSource = new MemoryStream(b); i.EndInit(); i.Freeze(); return i; }
  public void Close() { thumbCancel.Fire(); }

  protected override void OnRender(DrawingContext g) {
    double w = ActualWidth, h = H; g.DrawRectangle(Brushes.Transparent, null, new Rect(0, 0, w, ActualHeight)); g.DrawRoundedRectangle(bg, null, new Rect(0, R, w, Math.Max(0, h - R)), 6, 6); if (M == null || w < 10 || h < WaveTop) return;
    // 눈금
    double[] steps = { 0.1, 0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600, 7200 }; double st = steps.FirstOrDefault(s => s / Span * w >= 84); if (st == 0) st = 7200;
    for (double t = Math.Ceiling(From / st) * st; t <= From + Span + 1e-6; t += st) { double x = X(t); if (x > w - 30) break; g.DrawLine(line, new Point(x, R - 6), new Point(x, R)); g.DrawText(Txt(st < 1 ? U.Clock(t, true).TrimEnd('0').TrimEnd('.') : U.Clock(t, false), 11, dim), new Point(x + 4, 3)); }
    g.PushClip(new RectangleGeometry(new Rect(0, R, w, h - R), 6, 6));
    if (M.Video != null) {
      double gr = Grid(), cw = gr / Span * w; lock (want) want.Clear();
      for (double t = Math.Floor(From / gr) * gr; t < From + Span; t += gr) { var k = Src + "|" + U.N(Math.Round(Math.Min(t + gr * 0.05, M.Duration - 0.1), 2)); double x = X(t); BitmapSource b; if (!thumbs.TryGetValue(k, out b)) { lock (want) want.Add(k); continue; } if (b == null) continue; double bw = F * b.PixelWidth / b.PixelHeight; g.PushClip(new RectangleGeometry(new Rect(x, R, cw, F))); for (double q = x; q < x + cw; q += bw) g.DrawImage(b, new Rect(q, R, bw, F)); g.Pop(); }
      if (thumbs.Count > 1500) thumbs.Clear(); Pump();
    }
    var mine = Segs.Where(s => s.Src == Src).OrderBy(s => s.A).ToList();
    // 파형
    if (W != null) { double mid = (WaveTop + h) / 2, amp = (h - WaveTop) / 2 - 3; var on = new StreamGeometry(); var off = new StreamGeometry(); int q = 0;
      lock (W) using (var c1 = on.Open()) using (var c2 = off.Open()) for (double x = 0; x < w; x += 2) { double a = From + x / w * Span, b = From + (x + 2) / w * Span; int i = (int)(a / Wave.Step), j = Math.Max(i + 1, (int)(b / Wave.Step)); if (i >= W.Peak.Count) break; float v = 0; int jump = Math.Max(1, (j - i) / 40); for (int k = i; k < j && k < W.Peak.Count; k += jump) v = Math.Max(v, W.Peak[k]);
        while (q < mine.Count && mine[q].B <= a) q++; var c = q < mine.Count && mine[q].A <= b ? c1 : c2; double y = Math.Max(0.6, Math.Pow(v, 0.7) * amp); c.BeginFigure(new Point(x + 0.5, mid - y), false, false); c.LineTo(new Point(x + 0.5, mid + y), true, false); }
      on.Freeze(); off.Freeze(); g.DrawGeometry(null, new Pen(wave, 1.3), on); g.DrawGeometry(null, new Pen(waveOff, 1.3), off); }
    // 뺀 곳은 어둡게
    double last = 0; foreach (var s in mine) { if (s.A > last) Fill(g, cover, last, s.A, R, h); last = Math.Max(last, s.B); } if (last < M.Duration) Fill(g, cover, last, M.Duration, R, h);
    foreach (var x in Ghost) Fill(g, ghost, x[0], x[1], WaveTop, h);
    foreach (var f in Fxs) if (f.Kind != "focus" && f.Kind != "crop" && f.On(Src, 0, M.Duration)) Fill(g, f == FxOn ? white : fxB, f.A, Math.Min(f.B, M.Duration), WaveTop - 3, WaveTop + (f == FxOn ? 2 : 1));
    foreach (var m in Marks) { double x = X(m.T); if (x >= 0 && x <= w) g.DrawLine(markP, new Point(x, R + F), new Point(x, R + F + 8)); }
    foreach (var s in mine) { double a = X(s.A), b = X(s.B); if (b < 0 || a > w) continue; g.DrawRoundedRectangle(null, s == Active ? actP : edge, new Rect(new Point(a + 1, R + 1), new Point(Math.Max(a + 2, b - 1), h - 1)), 5, 5); }
    if (SelA >= 0 && SelB > SelA) { Fill(g, sel, SelA, SelB, R, h); foreach (double t in new[] { SelA, SelB }) g.DrawRectangle(white, null, new Rect(X(t) - 1.5, R, 3, h - R)); }
    g.Pop(); double px = X(Pos); if (px >= -1 && px <= w + 1) { g.DrawLine(headP, new Point(px, R - 4), new Point(px, h)); var tri = new StreamGeometry(); using (var c = tri.Open()) { c.BeginFigure(new Point(px - 6, R - 11), true, true); c.LineTo(new Point(px + 6, R - 11), true, false); c.LineTo(new Point(px, R - 3), true, false); } g.DrawGeometry(Brushes.White, null, tri); }
    if (Span < M.Duration * 0.999) { double a = From / M.Duration * w, b = Math.Max(24, Span / M.Duration * w); g.DrawRoundedRectangle(line.Brush, null, new Rect(0, h + 2, w, 4), 2, 2); g.DrawRoundedRectangle(dim, null, new Rect(a, h + 2, b, 4), 2, 2); }
  }
  void Fill(DrawingContext g, Brush b, double s, double e, double y0, double y1) { double x0 = Math.Max(0, X(s)), x1 = Math.Min(ActualWidth, X(e)); if (x1 > x0) g.DrawRectangle(b, null, new Rect(x0, y0, x1 - x0, y1 - y0)); }
  // 손잡이: 1 고른 구간 시작, 2 끝, 3 구간 시작, 4 구간 끝
  int Hit(Point p, out Seg s) {
    s = null; if (M == null || p.Y < R) return 0; if (SelB > SelA && SelA >= 0) { if (Math.Abs(X(SelA) - p.X) < 6) return 1; if (Math.Abs(X(SelB) - p.X) < 6) return 2; }
    foreach (var q in Segs.Where(x => x.Src == Src)) { if (Math.Abs(X(q.A) - p.X) < 6) { s = q; return 3; } if (Math.Abs(X(q.B) - p.X) < 6) { s = q; return 4; } } return 0;
  }
  protected override void OnMouseLeftButtonDown(MouseButtonEventArgs e) {
    if (M == null) return; down = e.GetPosition(this); CaptureMouse(); if (down.Y > H) { drag = 7; panFrom = From; return; } if (down.Y < R) { drag = 5; Go(down.X); return; }
    drag = Hit(down, out dSeg); if (drag == 0) { drag = 6; dAt = T(down.X); } else if (drag > 2 && EditBegin != null) EditBegin();
  }
  void Go(double x) { Pos = T(x); InvalidateVisual(); if (Seek != null) Seek(Pos); }
  double Snap(double t) { double r = t, best = 7 * Span / Math.Max(1, ActualWidth); foreach (double x in Marks.Select(m => m.T).Concat(new[] { Pos })) if (Math.Abs(x - t) < best) { best = Math.Abs(x - t); r = x; } double f = M.Frame; return M.Video == null ? r : r == t ? Math.Round(t / f) * f : r; }
  protected override void OnMouseMove(MouseEventArgs e) {
    var p = e.GetPosition(this); if (M == null) return; if (drag == 0) { Seg s; Cursor = p.Y < R || p.Y > H ? Cursors.Hand : Hit(p, out s) > 0 ? Cursors.SizeWE : Cursors.Arrow; return; }
    double t = Snap(T(p.X)), f = M.Frame; if (drag == 7) { From = Math.Max(0, Math.Min(M.Duration - Span, panFrom + (p.X - down.X) / ActualWidth * M.Duration)); InvalidateVisual(); return; }
    if (drag == 5) { Go(p.X); return; }
    if (drag == 6) { if (Math.Abs(p.X - down.X) < 5 && SelB <= SelA) return; double a = Snap(dAt); SelA = Math.Min(a, t); SelB = Math.Max(a, t); }
    else if (drag == 1) SelA = Math.Min(t, SelB - f); else if (drag == 2) SelB = Math.Max(t, SelA + f); else if (drag == 3) dSeg.A = Math.Max(0, Math.Min(t, dSeg.B - f)); else if (drag == 4) dSeg.B = Math.Min(M.Duration, Math.Max(t, dSeg.A + f));
    if (drag < 5 && Seek != null) Seek(drag == 1 || drag == 3 ? t : Math.Max(0, t - f)); if (drag > 2 && drag < 5) { if (Edited != null) Edited(dSeg, false); } else if (Selected != null) Selected(); InvalidateVisual();
  }
  protected override void OnMouseLeftButtonUp(MouseButtonEventArgs e) {
    ReleaseMouseCapture(); int d = drag; drag = 0; var p = e.GetPosition(this); if (M == null) return;
    if (d == 6 && Math.Abs(p.X - down.X) < 5) { SelA = SelB = -1; Go(p.X); double t = Pos; var s = Segs.FirstOrDefault(x => x.Src == Src && t >= x.A && t < x.B); if (Edited != null) Edited(s, false); if (Selected != null) Selected(); }
    else if ((d == 3 || d == 4) && Edited != null) Edited(dSeg, true);
  }
  protected override void OnMouseWheel(MouseWheelEventArgs e) {
    if (M == null) return; if ((Keyboard.Modifiers & ModifierKeys.Shift) != 0) From -= Math.Sign(e.Delta) * Span * 0.12; else { double x = e.GetPosition(this).X, t = T(x); Zoom(e.Delta > 0 ? 0.75 : 1 / 0.75, t, x / ActualWidth); return; }
    From = Math.Max(0, Math.Min(M.Duration - Span, From)); InvalidateVisual();
  }
  public void Zoom(double k, double t, double at) { Span = Math.Max(Math.Min(1, M.Duration), Math.Min(M.Duration, Span * k)); From = Math.Max(0, Math.Min(M.Duration - Span, t - at * Span)); InvalidateVisual(); }
}
