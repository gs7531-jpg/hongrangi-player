// 꾸미기 칸: 가리기·글자·그림·소리 끄기 목록, 화면에서 자리 잡기, 화면 모양·색·전환·음악, 바로 보기
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

partial class CutWindow {
  public List<Fx> Fxs = new List<Fx>(); public Fx FxOn; string music = ""; readonly string liveDir = Path.Combine(Path.GetTempPath(), "teureum-look-" + Guid.NewGuid().ToString("N").Substring(0, 8));
  static readonly string[] keep = { "aspect", "fillBg", "fadeJoin", "fadeColor", "subStyle", "subPos", "cropX", "bright", "contrast", "sat", "musicDb", "stab", "fadeEnds", "duck", "shift" }, habit = { "codec", "quality", "engine", "keepDate", "subStyle", "subPos" };
  readonly DispatcherTimer liveTimer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(160) }, stillTimer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(90) };
  static string PrefFile { get { var d = File.Exists(Path.Combine(Tool.Root, "installed.ini")) ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "HongrangiPlayer") : Path.Combine(Tool.Root, "portable_config"); return Directory.Exists(d) ? Path.Combine(d, "cut-window.json") : null; } }

  void LookInit() {
    try { Directory.CreateDirectory(liveDir); } catch { }
    foreach (var k in new[] { "mosaic", "blur", "fill", "text", "image", "mute", "beep", "crop" }) { var q = k; On("fx_" + k, () => AddFx(q, null)); }
    On("fxDel", DelFx); On("fxPlace", () => Place(!stageOn)); On("fxFollow", FollowFx); On("fxRange", FxRange); On("focus", FocusFx); On("lookReset", () => { foreach (var n in new[] { "bright", "contrast", "sat" }) G<Slider>(n).Value = 0; }); On("musicPick", MusicPick); On("musicOff", () => { music = ""; LookChanged(); }); On("fastDo", FastSilence); On("rate", () => { rate = rates[(Array.IndexOf(rates, rate) + 1) % rates.Length]; Rate(); });
    G<ListBox>("fxList").SelectionChanged += (s, e) => { if (filling) return; var i = G<ListBox>("fxList").SelectedItem as ListBoxItem; if (i != null) PickFx((Fx)i.Tag); };
    foreach (var n in new[] { "aspect", "fillBg", "fadeJoin", "fadeColor", "rotate" }) Cb(n).SelectionChanged += (s, e) => LookChanged(); foreach (var n in new[] { "stab", "fadeEnds", "duck", "flip" }) Ck(n).Click += (s, e) => LookChanged(); foreach (var n in new[] { "cropX", "bright", "contrast", "sat", "musicDb" }) G<Slider>(n).ValueChanged += (s, e) => LookChanged(); Tx("shift").TextChanged += (s, e) => LookChanged();
    Cb("ext").SelectionChanged += (s, e) => { if (!filling) Modes(); };
    Tx("fxText").TextChanged += (s, e) => { if (filling || FxOn == null) return; Touch(); FxOn.Text = Tx("fxText").Text; Lettering(FxOn); FxShown(); }; Cb("fxColor").SelectionChanged += (s, e) => { if (filling || FxOn == null) return; Touch(); FxOn.Color = TagOf(Cb("fxColor")); Lettering(FxOn); FxShown(); }; Cb("fxStyle").SelectionChanged += (s, e) => { if (filling || FxOn == null) return; Touch(); FxOn.Style = TagOf(Cb("fxStyle")); Lettering(FxOn); FxShown(); };
    G<Slider>("fxPower").ValueChanged += (s, e) => { if (filling || FxOn == null) return; Touch(); FxOn.Power = G<Slider>("fxPower").Value; FxShown(); };
    Ck("fxMove").Click += (s, e) => { if (FxOn == null) return; Snapshot(); if (Ck("fxMove").IsChecked == true) FxOn.Put(pos, FxOn.X, FxOn.Y); else { var p = FxOn.At(pos); FxOn.X = p[0]; FxOn.Y = p[1]; FxOn.Path.Clear(); } FxShown(); }; Ck("fxAll").Click += (s, e) => { if (FxOn == null) return; Snapshot(); if (Ck("fxAll").IsChecked == true) { FxOn.Src = -1; FxOn.A = 0; FxOn.B = 1e9; } else { FxOn.Src = cur; FxOn.A = 0; FxOn.B = S.M.Duration; } FxShown(); };
    foreach (var n in new[] { "fxA", "fxB" }) { bool a = n == "fxA"; var t = Tx(n); t.KeyDown += (s, e) => { if (e.Key == Key.Enter) { FxTime(t.Text, a); Focus_(); e.Handled = true; } }; t.LostKeyboardFocus += (s, e) => FxTime(t.Text, a); }
    Cb("segSpeed").SelectionChanged += (s, e) => { if (filling) return; var q = Picked() ?? tl.Active; double v = U.D(TagOf(Cb("segSpeed"))); if (q == null || v <= 0 || q.Speed == v) return; Snapshot(); q.Speed = v; tl.Active = q; Refresh(); };
    Tx("clock").PreviewMouseWheel += (s, e) => { if (S == null) return; double d = (Keyboard.Modifiers & ModifierKeys.Shift) != 0 ? 1 : S.M.Frame; Goto(pos + Math.Sign(e.Delta) * d); e.Handled = true; };
    liveTimer.Tick += (s, e) => { liveTimer.Stop(); LiveNow(); }; stillTimer.Tick += (s, e) => { stillTimer.Stop(); StillNow(); };
    var c = G<Canvas>("stageBox"); G<FrameworkElement>("stage").SizeChanged += (s, e) => StageLay(); c.MouseLeftButtonDown += StageDown; c.MouseMove += StageMove; c.MouseLeftButtonUp += (s, e) => { c.ReleaseMouseCapture(); if (stageDrag > 0) { stageDrag = 0; FxShown(); } };
    c.Children.Add(stageRect); c.Children.Add(stageImg); c.Children.Add(stageTag); c.Children.Add(stageGrip); FxPanel(); try { if (PrefFile != null && File.Exists(PrefFile)) Put(U.Obj(U.Json(File.ReadAllText(PrefFile))), habit); } catch { }
  }
  void SavePref() { try { if (PrefFile != null && !Mute) File.WriteAllText(PrefFile, U.ToJson(Take(habit)), new UTF8Encoding(false)); } catch { } }
  Dictionary<string, object> Take(string[] names) { var r = new Dictionary<string, object>(); foreach (var n in names) { var e = root.FindName(n); r[n] = e is ComboBox ? (object)TagOf((ComboBox)e) : e is Slider ? (object)((Slider)e).Value : e is CheckBox ? (object)(((CheckBox)e).IsChecked == true) : ((TextBox)e).Text; } return r; }
  void Put(Dictionary<string, object> d, string[] names) {
    filling = true; foreach (var n in names) { object v; if (d == null || !d.TryGetValue(n, out v) || v == null) continue; var e = root.FindName(n); if (e is ComboBox) { foreach (ComboBoxItem i in ((ComboBox)e).Items) if ((string)i.Tag == U.S(v)) ((ComboBox)e).SelectedItem = i; } else if (e is Slider) ((Slider)e).Value = U.D(v); else if (e is CheckBox) ((CheckBox)e).IsChecked = v is bool && (bool)v; else ((TextBox)e).Text = U.S(v); } filling = false;
  }
  void LookClear() { Fxs.Clear(); FxOn = null; music = ""; Place(false); Put(new Dictionary<string, object> { { "aspect", "" }, { "fillBg", "blur" }, { "fadeJoin", "0" }, { "fadeColor", "black" }, { "cropX", 0.5 }, { "bright", 0.0 }, { "contrast", 0.0 }, { "sat", 0.0 }, { "musicDb", -16.0 }, { "stab", false }, { "fadeEnds", false }, { "duck", true }, { "shift", "0" } }, keep); touched = false; shapeWas = 0; tl.Fxs = Fxs; tl.FxOn = null; FxRows(); FxPanel(); LookText(); LookChanged(); Hush(); }

  // ------------------------------------------------------------ 목록
  void Touch() { if (touched) return; touched = true; Snapshot(); } bool touched;
  double Ratio(bool shape) {
    if (S == null || S.M.Video == null) return 16.0 / 9; var a = shape ? TagOf(Cb("aspect")) : ""; if (a.Length > 0) { var q = a.Split(':'); return U.D(q[0]) / U.D(q[1]); }
    var l = Segs.Where(s => Src[s.Src].M.Video != null).ToList(); var m = shape && l.Count > 0 ? Renderer.MainOf(l, Src.Select(s => s.M).ToList()) : S.M; var v = m.Video; var p = v.Sar.Split(':'); double sr = U.D(p[0]) / Math.Max(1, U.D(p[1])), w = v.W * (sr <= 0 ? 1 : sr), h = v.H; if (m.Turned) { double x = w; w = h; h = x; }
    if (shape) { var c = Fxs.FirstOrDefault(f => f.Kind == "crop"); if (c != null) { w *= c.W; h *= c.H; } if (U.D(TagOf(Cb("rotate"))) % 180 != 0 && Rb("mEnc").IsChecked == true) { double x = w; w = h; h = x; } } return w / h;
  }
  public void AddFx(string kind, string file) {
    if (S == null) throw new CutError("먼저 영상을 여세요."); var f = new Fx { Kind = kind, Src = cur }; bool sel = tl.SelA >= 0 && tl.SelB > tl.SelA; if (!f.Sound && S.M.Video == null) throw new CutError("영상이 있는 파일에서 쓸 수 있습니다."); if (f.Sound && !sel) throw new CutError("아래 시간 막대를 끌어 소리를 끌 부분을 먼저 고르세요."); if (kind == "crop") { var old = Fxs.FirstOrDefault(x => x.Kind == "crop"); if (old != null) { PickFx(old); Place(true); return; } }
    if (kind == "image" && file == null) { var d = new Microsoft.Win32.OpenFileDialog { Title = "넣을 그림 고르기", Filter = "그림|*.png;*.jpg;*.jpeg;*.bmp;*.webp" }; if (d.ShowDialog(this) != true) return; file = d.FileName; }
    f.A = sel ? tl.SelA : 0; f.B = sel ? tl.SelB : S.M.Duration; if (kind == "crop") { f.Src = -1; f.A = 0; f.B = 1e9; f.X = f.Y = 0.1; f.W = f.H = 0.8; } if (kind == "fill") f.Color = "#000000"; if (kind == "text") { f.Text = "제목을 적으세요"; f.H = 0.1; f.Y = 0.08; Lettering(f); f.X = (1 - f.W) / 2; } if (kind == "image") { var b = new BitmapImage(); try { b.BeginInit(); b.CacheOption = BitmapCacheOption.OnLoad; b.UriSource = new Uri(file); b.EndInit(); } catch (Exception) { throw new CutError("읽을 수 없는 그림입니다."); } f.File = file; f.W = 0.2; f.H = f.W * b.PixelHeight / b.PixelWidth * Ratio(true); if (f.H > 0.9) { f.W *= 0.9 / f.H; f.H = 0.9; } f.X = 0.96 - f.W; f.Y = 0.05; }
    Snapshot(); Fxs.Add(f); FxOn = f; Clear(); if (!f.Sound && (pos < f.A || pos >= Math.Min(f.B, S.M.Duration))) Goto(f.A); FxShown(); if (f.Sound) Say(f.Kind == "beep" ? "이 부분에 삐 소리를 넣습니다." : "이 부분의 소리를 끕니다."); else { Place(true); Say(kind == "crop" ? "남길 부분에 상자를 맞추세요." : "상자를 끌어 옮기고, 오른쪽 아래 모서리로 크기를 바꾸세요."); } if (kind == "text") { Tx("fxText").Focus(); Tx("fxText").SelectAll(); }
  }
  void PickFx(Fx f) { touched = false; FxOn = f; if (f != null && f.Src >= 0 && f.Src != cur && f.Src < Src.Count) { cur = f.Src; ShowSource(true); } if (f != null && !f.Sound && (pos < f.A || pos >= Math.Min(f.B, S.M.Duration))) Goto(Math.Min(S.M.Duration, f.A)); if (f == null || f.Sound) Place(false); FxPanel(); if (stageOn) StillNow(); tl.FxOn = f; tl.InvalidateVisual(); }
  void DelFx() { if (FxOn == null) return; Snapshot(); Fxs.Remove(FxOn); FxOn = null; Place(false); FxShown(); }
  void FxShown() { touched = touched && FxOn != null; FxRows(); FxPanel(); tl.Fxs = Fxs; tl.FxOn = FxOn; tl.InvalidateVisual(); StageLay(); Modes(); Live(); }
  void FxTime(string s, bool a) { if (FxOn == null || filling) return; double t = U.ParseClock(s); if (t < 0 || S == null) { FxPanel(); return; } double nA = a ? t : FxOn.A, nB = a ? FxOn.B : Math.Min(t, S.M.Duration); if (nB - nA < S.M.Frame || Math.Abs(nA - FxOn.A) < 0.0006 && Math.Abs(nB - FxOn.B) < 0.0006) { FxPanel(); return; } Snapshot(); FxOn.A = nA; FxOn.B = nB; FxShown(); }
  void FxRange() { if (FxOn == null) return; if (tl.SelB <= tl.SelA || tl.SelA < 0) throw new CutError("아래 시간 막대를 끌어 구간을 먼저 고르세요."); Snapshot(); FxOn.Src = cur; FxOn.A = tl.SelA; FxOn.B = tl.SelB; Clear(); FxShown(); }
  void FxRows() {
    var l = G<ListBox>("fxList"); filling = true; l.Items.Clear(); foreach (var f in Fxs) { var g = new Grid { Height = 40, Margin = new Thickness(10, 0, 10, 0), Background = Brushes.Transparent }; g.ColumnDefinitions.Add(new ColumnDefinition()); g.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto }); g.Children.Add(new TextBlock { Text = f.Kind == "crop" ? "화면 잘라내기" : f.Label(), TextTrimming = TextTrimming.CharacterEllipsis }); var t = new TextBlock { Text = f.Src < 0 ? "전체" : U.Clock(f.A, false) + " – " + U.Clock(f.B, false), Foreground = (Brush)root.FindResource("Dim"), FontSize = 12, Margin = new Thickness(8, 0, 0, 0) }; Grid.SetColumn(t, 1); g.Children.Add(t); var i = new ListBoxItem { Content = g, Tag = f, Cursor = Cursors.Hand }; l.Items.Add(i); if (f == FxOn) l.SelectedItem = i; } filling = false; G<FrameworkElement>("fxNone").Visibility = Fxs.Count == 0 ? Visibility.Visible : Visibility.Collapsed;
  }
  void Vis(string n, bool on) { G<FrameworkElement>(n).Visibility = on ? Visibility.Visible : Visibility.Collapsed; }
  void FxPanel() {
    var f = FxOn; Vis("fxBox", f != null); if (f == null) return; bool was = filling; filling = true; Vis("fxText", f.Kind == "text"); Vis("fxColorRow", f.Kind == "text" || f.Kind == "fill"); Vis("fxStyle", f.Kind == "text"); Vis("fxPowerRow", f.Kind == "mosaic" || f.Kind == "blur"); Vis("fxPlaceRow", !f.Sound); Vis("fxFollow", f.Region || f.Kind == "focus"); Vis("fxMove", !f.Sound && f.Kind != "crop"); Vis("fxAll", f.Stamp && Src.Count > 1); Vis("fxTime", f.Kind != "crop" && f.Src >= 0);
    if (Tx("fxText").Text != f.Text) Tx("fxText").Text = f.Text; foreach (ComboBoxItem i in Cb("fxColor").Items) if ((string)i.Tag == f.Color) Cb("fxColor").SelectedItem = i; foreach (ComboBoxItem i in Cb("fxStyle").Items) if ((string)i.Tag == f.Style) Cb("fxStyle").SelectedItem = i; G<Slider>("fxPower").Value = f.Power; Ck("fxMove").IsChecked = f.Path.Count > 0; Ck("fxAll").IsChecked = f.Src < 0; if (!Tx("fxA").IsKeyboardFocused) Tx("fxA").Text = U.Clock(f.A, true); if (!Tx("fxB").IsKeyboardFocused) Tx("fxB").Text = U.Clock(Math.Min(f.B, S == null ? f.B : S.M.Duration), true); Tb("fxInfo").Text = f.Path.Count > 1 ? "움직이는 자리 " + f.Path.Count + "곳을 이어서 따라갑니다." : f.Region ? "상자를 얼굴이나 번호판에 맞추고 ‘따라가기’를 누르면 움직여도 계속 가립니다." : ""; Vis("fxInfo", Tb("fxInfo").Text.Length > 0); filling = was;
  }
  // 글자를 그림으로 만든다. 내용이 같으면 같은 파일을 쓴다
  void Lettering(Fx f) {
    if (f.Kind != "text") return; var text = f.Text.Replace("\r", ""); if (text.Trim().Length == 0) text = " "; int was = Math.Max(1, f.File.Length == 0 ? 1 : lines), n = text.Split('\n').Length; double each = f.H / was; const double z = 120; var c = (Color)ColorConverter.ConvertFromString(f.Color); var ft = new FormattedText(text, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, new Typeface(new FontFamily("Malgun Gothic"), FontStyles.Normal, FontWeights.Bold, FontStretches.Normal), z, new SolidColorBrush(c), 1.0) { TextAlignment = TextAlignment.Center, LineHeight = z * 1.3 }; double tw = Math.Min(7000, ft.WidthIncludingTrailingWhitespace + 4), pad = f.Style == "box" ? 44 : 16; ft.MaxTextWidth = tw; double w = tw + pad * 2, h = ft.Height + pad * (f.Style == "box" ? 1 : 2); double k = Math.Min(1, 3600 / w);
    double lum = (c.R * 0.3 + c.G * 0.59 + c.B * 0.11) / 255; var back = lum > 0.35 ? Colors.Black : Colors.White; var v = new DrawingVisual(); using (var g = v.RenderOpen()) { g.PushTransform(new ScaleTransform(k, k)); var at = new Point(pad, f.Style == "box" ? pad / 2 : pad); if (f.Style == "box") g.DrawRoundedRectangle(new SolidColorBrush(Color.FromArgb(185, back.R, back.G, back.B)), null, new Rect(0, 0, w, h), 18, 18); if (f.Style == "line") g.DrawGeometry(null, new Pen(new SolidColorBrush(back), 18) { LineJoin = PenLineJoin.Round }, ft.BuildGeometry(at)); g.DrawText(ft, at); }
    var b = new RenderTargetBitmap(Math.Max(2, (int)Math.Ceiling(w * k)), Math.Max(2, (int)Math.Ceiling(h * k)), 96, 96, PixelFormats.Pbgra32); b.Render(v); var e = new PngBitmapEncoder(); e.Frames.Add(BitmapFrame.Create(b)); string key; using (var s = System.Security.Cryptography.SHA256.Create()) key = BitConverter.ToString(s.ComputeHash(Encoding.UTF8.GetBytes(text + "|" + f.Color + "|" + f.Style))).Replace("-", "").Substring(0, 20); var p = Path.Combine(liveDir, "t" + key + ".png"); if (!File.Exists(p)) using (var o = File.Create(p)) e.Save(o);
    f.File = p; lines = n; double cx = f.X + f.W / 2; f.H = each * n; f.W = f.H * b.PixelWidth / b.PixelHeight / Ratio(true); if (f.W > 0.96) { f.H *= 0.96 / f.W; f.W = 0.96; } if (f.H > 0.96) { f.W *= 0.96 / f.H; f.H = 0.96; } double dx = Math.Max(0, Math.Min(1 - f.W, cx - f.W / 2)) - f.X; f.X += dx; foreach (var q in f.Path) q[1] = Math.Max(0, Math.Min(1 - f.W, q[1] + dx)); f.Y = Math.Min(f.Y, 1 - f.H); foreach (var q in f.Path) q[2] = Math.Min(q[2], 1 - f.H);
  }
  int lines = 1; double shapeWas;
  // 화면 비율이 바뀌면 글자와 그림이 찌그러지지 않게 높이를 다시 맞춘다
  void Reshape() { if (S == null || S.M.Video == null) { shapeWas = 0; return; } double r = Ratio(true); if (shapeWas > 0 && Math.Abs(r - shapeWas) > 0.001) foreach (var f in Fxs.Where(x => x.Stamp)) { double k = r / shapeWas; if (k > 1) f.W /= k; else f.H *= k; f.X = Math.Min(f.X, 1 - f.W); f.Y = Math.Min(f.Y, 1 - f.H); foreach (var q in f.Path) { q[1] = Math.Min(q[1], 1 - f.W); q[2] = Math.Min(q[2], 1 - f.H); } } shapeWas = r; }

  // ------------------------------------------------------------ 대상 따라가기
  Cancel followCancel;
  void FollowFx() {
    if (followCancel != null) { followCancel.Fire(); return; } var f = FxOn; if (f == null || S == null) return; var m = Src[f.Src < 0 ? cur : f.Src].M; double from = pos >= f.A && pos < f.B - 0.1 ? pos : f.A, to = Math.Min(f.B, m.Duration); var p = f.At(from); var c = followCancel = new Cancel(); Bt("fxFollow").Content = "멈추기"; int last = -1; Say("상자 안의 대상을 따라가는 중입니다.");
    ThreadPool.QueueUserWorkItem(_ => { string bad = null; List<double[]> r = null; double lost = 0; try { r = Follow.Run(m, from, to, p[0], p[1], f.W, f.H, c, v => { int n = (int)(v * 100); if (n != last) { last = n; Ui(() => { if (followCancel == c) Say("대상을 따라가는 중  " + n + "%"); }); } }, out lost); } catch (OperationCanceledException) { bad = "멈췄습니다."; } catch (Exception e) { bad = e.Message; }
      Ui(() => { followCancel = null; Bt("fxFollow").Content = "따라가기"; if (bad != null) { Say(bad); return; } if (!Fxs.Contains(f)) return; Snapshot(); f.Path = f.Path.Where(q => q[0] < from - 0.02).Concat(r).ToList(); FxShown(); if (f.Kind == "focus") LookChanged(); Say(lost > 0.03 ? "대상을 놓친 곳이 있습니다. 그 장면으로 가서 상자를 다시 맞추고 한 번 더 누르세요." : "끝까지 따라갔습니다. 재생해서 확인하세요."); }); });
  }
  void FocusFx() {
    if (S == null || S.M.Video == null) throw new CutError("먼저 영상을 여세요."); if (TagOf(Cb("aspect")) == "") throw new CutError("먼저 화면 비율을 고르세요."); foreach (ComboBoxItem i in Cb("fillBg").Items) if ((string)i.Tag == "crop") Cb("fillBg").SelectedItem = i;
    var f = Fxs.FirstOrDefault(x => x.Kind == "focus" && x.Src == cur); if (f == null) { Snapshot(); f = new Fx { Kind = "focus", Src = cur, A = 0, B = S.M.Duration, X = 0.4, Y = 0.25, W = 0.16, H = 0.3 }; Fxs.Add(f); } FxOn = f; FxShown(); Place(true); Say("화면에 담을 사람에게 상자를 맞추고 ‘따라가기’를 누르세요.");
  }

  // ------------------------------------------------------------ 자리 잡기
  bool stageOn; int stageDrag; Point stageAt; double[] stageFrom; readonly System.Windows.Shapes.Rectangle stageRect = new System.Windows.Shapes.Rectangle { Stroke = Brushes.White, StrokeThickness = 2, Fill = new SolidColorBrush(Color.FromArgb(70, 255, 170, 119)), RadiusX = 3, RadiusY = 3 }, stageGrip = new System.Windows.Shapes.Rectangle { Width = 16, Height = 16, Fill = Brushes.White, Stroke = new SolidColorBrush(Color.FromRgb(255, 140, 70)), StrokeThickness = 3, RadiusX = 3, RadiusY = 3 }; readonly Image stageImg = new Image { Stretch = Stretch.Fill }; readonly TextBlock stageTag = new TextBlock { Foreground = Brushes.White, FontSize = 12, FontWeight = FontWeights.Bold }; string stageFile = "";
  public void Place(bool on) {
    if (on && (FxOn == null || FxOn.Sound || S == null)) return; if (on == stageOn) { if (on) StillNow(); return; } stageOn = on; Vis("stage", on); Bt("fxPlace").Content = on ? "자리 잡기 끝내기" : "자리 잡기"; if (on) { if (inPreview) LeavePreview(pos); if (mp != null) mp.Pause(true); host.Visibility = Visibility.Hidden; StillNow(); } else { if (S != null) host.Visibility = Visibility.Visible; G<Image>("stagePic").Source = null; Live(); }
  }
  int stillNo; bool stillBusy, stillMore;
  void StillNow() {
    if (!stageOn || S == null || FxOn == null) return; if (stillBusy) { stillMore = true; return; } stillBusy = true; int no = ++stillNo; var o = LookOptions(); if (o.Mode != "encode") { o.Aspect = ""; } bool shape = FxOn.Stamp; var r = new Renderer { Sources = Src.Select(s => s.M).ToList(), Cues = null, O = o }; int src = cur; double t = pos; foreach (var x in Fxs.Where(x => x.Kind == "focus")) r.Fx.Add(x.Copy());
    ThreadPool.QueueUserWorkItem(_ => { BitmapSource b = null; string bad = null; try { b = Timeline.Decode(r.Still(src, t, shape, false, 1280)); } catch (Exception e) { bad = e.Message; } Ui(() => { stillBusy = false; if (stageOn) { if (b != null) { G<Image>("stagePic").Source = b; StageLay(); } else Say(bad); } if (stillMore) { stillMore = false; StillNow(); } }); });
  }
  void StageLay() {
    var pic = G<Image>("stagePic").Source as BitmapSource; var c = G<Canvas>("stageBox"); var g = G<FrameworkElement>("stage"); if (!stageOn || pic == null || FxOn == null) { c.Visibility = Visibility.Hidden; return; } double k = Math.Min(g.ActualWidth / pic.PixelWidth, g.ActualHeight / pic.PixelHeight); c.Visibility = Visibility.Visible; c.Width = pic.PixelWidth * k; c.Height = pic.PixelHeight * k; var f = FxOn; var p = f.At(pos); double x = p[0] * c.Width, y = p[1] * c.Height, w = f.W * c.Width, h = f.H * c.Height;
    if (f.Stamp && stageFile != f.File) { stageFile = f.File; try { var b = new BitmapImage(); b.BeginInit(); b.CacheOption = BitmapCacheOption.OnLoad; b.UriSource = new Uri(f.File); b.EndInit(); stageImg.Source = b; } catch { stageImg.Source = null; } } stageImg.Visibility = f.Stamp ? Visibility.Visible : Visibility.Collapsed; stageRect.Fill = f.Stamp ? Brushes.Transparent : f.Kind == "fill" ? new SolidColorBrush((Color)ColorConverter.ConvertFromString(f.Color)) : (Brush)new SolidColorBrush(Color.FromArgb(70, 255, 170, 119));
    foreach (FrameworkElement e in new FrameworkElement[] { stageRect, stageImg }) { Canvas.SetLeft(e, x); Canvas.SetTop(e, y); e.Width = Math.Max(1, w); e.Height = Math.Max(1, h); } Canvas.SetLeft(stageGrip, x + w - 8); Canvas.SetTop(stageGrip, y + h - 8); stageTag.Text = f.Stamp ? "" : f.Kind == "crop" ? "남길 부분" : f.Label(); Canvas.SetLeft(stageTag, x + 6); Canvas.SetTop(stageTag, y + 4);
  }
  void StageDown(object s, MouseButtonEventArgs e) { var c = G<Canvas>("stageBox"); StageGrab(e.GetPosition(c)); c.CaptureMouse(); e.Handled = true; }
  void StageMove(object s, MouseEventArgs e) { var c = G<Canvas>("stageBox"); var p = e.GetPosition(c); if (stageDrag > 0 && e.LeftButton == MouseButtonState.Pressed) StageDrag(p); else { int h = StageHit(p); c.Cursor = h == 2 ? Cursors.SizeNWSE : h == 1 ? Cursors.SizeAll : Cursors.Cross; } }
  int StageHit(Point p) { var c = G<Canvas>("stageBox"); var f = FxOn; if (f == null) return 0; var q = f.At(pos); double x = q[0] * c.Width, y = q[1] * c.Height, w = f.W * c.Width, h = f.H * c.Height; return Math.Abs(p.X - x - w) < 14 && Math.Abs(p.Y - y - h) < 14 ? 2 : p.X >= x && p.X <= x + w && p.Y >= y && p.Y <= y + h ? 1 : 0; }
  public void StageGrab(Point p) { if (FxOn == null) return; Snapshot(); stageDrag = StageHit(p); if (stageDrag == 0) stageDrag = FxOn.Stamp ? 1 : 3; stageAt = p; var q = FxOn.At(pos); stageFrom = new[] { q[0], q[1], FxOn.W, FxOn.H }; }
  public void StageDrag(Point p) {
    var c = G<Canvas>("stageBox"); var f = FxOn; if (f == null || c.Width < 1) return; double dx = (p.X - stageAt.X) / c.Width, dy = (p.Y - stageAt.Y) / c.Height, x = stageFrom[0], y = stageFrom[1];
    if (stageDrag == 1) { x += dx; y += dy; } else if (stageDrag == 2) { double w = Math.Max(0.02, Math.Min(1 - x, stageFrom[2] + dx)), h = Math.Max(0.02, Math.Min(1 - y, stageFrom[3] + dy)); if (f.Stamp) { double k = Math.Max(0.1, Math.Max(w / stageFrom[2], h / stageFrom[3])); k = Math.Min(k, Math.Min((1 - x) / stageFrom[2], (1 - y) / stageFrom[3])); w = stageFrom[2] * k; h = stageFrom[3] * k; } f.W = w; f.H = h; } else { double a = Math.Max(0, Math.Min(1, stageAt.X / c.Width)), b = Math.Max(0, Math.Min(1, stageAt.Y / c.Height)), e = Math.Max(0, Math.Min(1, p.X / c.Width)), g = Math.Max(0, Math.Min(1, p.Y / c.Height)); if (Math.Abs(e - a) < 0.015 || Math.Abs(g - b) < 0.015) return; x = Math.Min(a, e); y = Math.Min(b, g); f.W = Math.Abs(e - a); f.H = Math.Abs(g - b); }
    if (f.Path.Count > 0 && f.Kind != "crop") f.Put(pos, x, y); else { f.X = Math.Max(0, Math.Min(1 - f.W, x)); f.Y = Math.Max(0, Math.Min(1 - f.H, y)); } StageLay();
  }
  public void StageDrop() { stageDrag = 0; FxShown(); }

  // ------------------------------------------------------------ 화면 모양·색·전환·음악
  void LookChanged() { if (!IsLoaded || filling) return; Reshape(); Modes(); LookText(); if (stageOn) { stillTimer.Stop(); stillTimer.Start(); } Live(); }
  void LookText() {
    var a = TagOf(Cb("aspect")); Vis("fillRow", a != ""); Vis("cropRow", a != "" && TagOf(Cb("fillBg")) == "crop"); Vis("fadeColorRow", Ck("fadeEnds").IsChecked == true || TagOf(Cb("fadeJoin")) != "0"); Vis("musicRow", music.Length > 0); Bt("musicPick").Content = music.Length > 0 ? Path.GetFileName(music) : "음악 고르기"; Tb("musicDbT").Text = (int)G<Slider>("musicDb").Value + " dB"; Vis("musicOff", music.Length > 0);
    foreach (var n in new[] { "bright", "contrast", "sat" }) Tb(n + "T").Text = ((int)Math.Round(G<Slider>(n).Value * 100)).ToString("+0;-0;0"); Bt("lookReset").IsEnabled = new[] { "bright", "contrast", "sat" }.Any(n => Math.Abs(G<Slider>(n).Value) > 0.005);
  }
  // 무손실로는 할 수 없는 꾸미기가 있는가
  string Needs() { return TagOf(Cb("aspect")) != "" ? "화면 비율" : Fxs.Any(f => f.Kind == "crop") ? "화면 잘라내기" : Ck("stab").IsChecked == true ? "흔들림 줄이기" : new[] { "bright", "contrast", "sat" }.Any(n => Math.Abs(G<Slider>(n).Value) > 0.005) ? "색" : ""; }
  static double Tidy(double v) { return Math.Abs(v) <= 0.005 ? 0 : v; }
  Options LookOptions() {
    var o = new Options(); bool enc = Rb("mEnc").IsChecked == true || Needs() != ""; o.Mode = Rb("mAud").IsChecked == true ? "audio" : enc ? "encode" : "smart"; o.Codec = TagOf(Cb("codec")); if (o.Mode == "encode") { o.Aspect = TagOf(Cb("aspect")); o.Fill = TagOf(Cb("fillBg")); o.CropX = G<Slider>("cropX").Value; o.Bright = Tidy(G<Slider>("bright").Value); o.Contrast = Tidy(G<Slider>("contrast").Value); o.Sat = Tidy(G<Slider>("sat").Value); o.Stab = Ck("stab").IsChecked == true; if (Rb("mEnc").IsChecked == true) { o.Rotate = (int)U.D(TagOf(Cb("rotate"))); o.Flip = Ck("flip").IsChecked == true; } var c = Fxs.FirstOrDefault(f => f.Kind == "crop"); if (c != null) o.Crop = "f:" + U.N(c.X) + ":" + U.N(c.Y) + ":" + U.N(c.W) + ":" + U.N(c.H); }
    o.FadeEnds = Ck("fadeEnds").IsChecked == true ? 0.8 : 0; o.FadeJoin = U.D(TagOf(Cb("fadeJoin"))); o.FadeColor = TagOf(Cb("fadeColor")); o.SubStyle = TagOf(Cb("subStyle")); o.SubPos = TagOf(Cb("subPos")); return o;
  }
  void ReadLook(Options o) {   // 저장할 설정에 꾸미기를 더한다
    var l = LookOptions(); foreach (var n in new[] { "Aspect", "Fill", "CropX", "Crop", "Bright", "Contrast", "Sat", "Stab", "FadeEnds", "FadeJoin", "FadeColor", "SubStyle", "SubPos" }) { var f = typeof(Options).GetField(n); f.SetValue(o, f.GetValue(l)); }
    o.Music = music; o.MusicDb = Math.Round(G<Slider>("musicDb").Value); o.Duck = Ck("duck").IsChecked == true; double v; if (!double.TryParse(Tx("shift").Text.Trim().Replace(',', '.'), NumberStyles.AllowLeadingSign | NumberStyles.AllowDecimalPoint, U.C, out v) || Math.Abs(v) > 60) throw new CutError("소리 싱크는 -60에서 60초 사이로 적어 주세요."); o.AudioShift = v; if (music.Length > 0 && !File.Exists(music)) throw new CutError("배경음악 파일을 찾을 수 없습니다. 꾸미기에서 다시 골라 주세요.");
  }
  void MusicPick() { var d = new Microsoft.Win32.OpenFileDialog { Title = "배경음악 고르기", Filter = "음악|*.mp3;*.m4a;*.flac;*.wav;*.ogg;*.opus;*.aac;*.wma|모든 파일|*.*" }; if (d.ShowDialog(this) == true) SetMusic(d.FileName); }
  public void SetMusic(string f) { if (Media.Open(f, null).Audio.Count == 0) throw new CutError("소리가 없는 파일입니다."); music = f; dirty = true; LookChanged(); Say("저장할 때 영상 길이에 맞춰 음악을 섞습니다."); }
  void FastSilence() {
    var q = Sil(); if (q.Count == 0) return; Snapshot(); double was = Segs.Sum(s => s.Out); var r = new List<Seg>(); foreach (var s in Segs) { if (s.Src != cur) { r.Add(s); continue; } double a = s.A; foreach (var x in q.Where(x => x[1] > s.A && x[0] < s.B).OrderBy(x => x[0])) { double b = Math.Max(a, x[0]), e = Math.Min(s.B, x[1]); if (e - b < S.M.Frame * 4) continue; if (b - a >= S.M.Frame * 2) r.Add(s.Part(a, b)); else b = a; var z = s.Part(b, e); z.Speed = s.Speed >= 4 ? s.Speed : s.Speed * 4; r.Add(z); a = e; } if (s.B - a >= S.M.Frame * 2) r.Add(s.Part(a, s.B)); } Segs = r; tl.Active = null; Refresh(); Quiet(); Say("말 없는 곳을 4배로 빨리 감습니다. " + U.Clock(was - Segs.Sum(s => s.Out), true) + " 짧아집니다. 되돌리기는 Ctrl+Z");
  }

  // ------------------------------------------------------------ 재생하면서 바로 보기
  double rate = 1, rateNow = 1; bool hush; string liveNow = ""; int liveNo;
  static readonly double[] rates = { 0.5, 1, 1.5, 2, 3, 4 };
  void RateBy(int d) { rate = rates[Math.Max(0, Math.Min(rates.Length - 1, Array.IndexOf(rates, rate) + d))]; Rate(); Say("미리보기 " + rate.ToString("0.#", U.C) + "배"); }
  void Rate() { var s = inPreview ? tl.Active : null; double r = rate * (s == null ? 1 : s.Speed); Bt("rate").Content = rate.ToString("0.#", U.C) + "배"; if (mp != null && Math.Abs(r - rateNow) > 0.001) { rateNow = r; mp.Do("set_property", "speed", r); } }
  void Hush() { bool h = Fxs.Any(f => f.Sound && f.On(cur, pos, pos + 0.001)); if (h != hush && mp != null) { hush = h; mp.Do("set_property", "mute", h); } }
  void Live() { liveTimer.Stop(); liveTimer.Start(); }
  void LiveNow() {
    if (mp == null || S == null || stageOn) return; var parts = new List<KeyValuePair<double, Seg>>(); if (inPreview && !AnyLoose()) { double acc = 0; foreach (var s in Segs) { parts.Add(new KeyValuePair<double, Seg>(acc, s)); acc += s.Len; } } else if (inPreview) foreach (var s in Segs.Where(x => x.Src == cur)) parts.Add(new KeyValuePair<double, Seg>(s.A, s)); else parts.Add(new KeyValuePair<double, Seg>(0, new Seg { Src = cur, A = 0, B = S.M.Duration }));
    var r = new Renderer { Sources = Src.Select(s => s.M).ToList(), O = LookOptions(), Fx = Fxs.Select(f => f.Copy()).ToList() }; int no = ++liveNo; bool fade = inPreview; int first = Segs.Count > 0 && parts.Count > 0 ? Segs.IndexOf(parts[0].Value) : 0, all = Segs.Count;
    ThreadPool.QueueUserWorkItem(_ => { string g = ""; try { g = r.Live(parts, fade, liveDir); } catch (Exception) { } Ui(() => { if (no != liveNo || mp == null || g == liveNow) return; liveNow = g; mp.Do("set_property", "video-rotate", g.Length > 0 ? "no" : (object)0); mp.Do("set_property", "hwdec", g.Length > 0 ? "auto-copy-safe" : "auto-safe"); mp.Do("set_property", "vf", g.Length == 0 ? new object[0] : new object[] { new Dictionary<string, object> { { "name", "lavfi" }, { "label", "look" }, { "enabled", true }, { "params", new Dictionary<string, object> { { "graph", g } } } } }); }); });
  }
  void LookMoved() { Hush(); if (inPreview) Rate(); if (stageOn) { StageLay(); stillTimer.Stop(); stillTimer.Start(); } }

  object[] FxJson() { return Fxs.Select(f => (object)f.Save()).ToArray(); }
  void FxRead(IEnumerable<object> o, string work) {   // work 가 있으면 남에게 받았을 수 있는 작업 파일이다: 글자는 새로 그리고 그림은 허용된 자리의 것만 쓴다
    Fxs = o.Select(Fx.Load).Where(f => f != null && f.Src < Math.Max(1, Src.Count)).ToList(); FxOn = null; if (work == null) return; foreach (var f in Fxs.Where(x => x.Kind == "text")) { double x = f.X, y = f.Y, w = f.W, h = f.H; f.File = ""; f.Style = f.Style == "box" || f.Style == "none" ? f.Style : "line"; lines = 1; Lettering(f); f.X = x; f.Y = y; f.W = w; f.H = h; } Fxs.RemoveAll(f => f.Kind == "image" && !(Safe(f.File, work) && File.Exists(f.File)));
  }
}
