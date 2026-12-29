// 틀음 자르기 창
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Threading;

[assembly: AssemblyTitle("틀음 자르기")]
[assembly: AssemblyProduct("틀음")]
[assembly: AssemblyCompany("홍이랑")]
[assembly: AssemblyVersion("1.9.0.0")]
[assembly: AssemblyFileVersion("1.9.0.0")]

class Source { public Media M; public Wave W; public List<Cue> Cues; public string SubName = ""; public List<string> SubChoices = new List<string>(); public List<Mark> Marks = new List<Mark>(); public Digest Dig; public List<Cue> Orig; public readonly Dictionary<string, List<Cue>> Made = new Dictionary<string, List<Cue>>(); }
class Job { public double Limit; public bool Date; public string Name, Out, State = "차례를 기다리는 중"; public double P; public List<Seg> Segs; public List<Fx> Fx; public Options O; public Renderer R; public Result Res; public string Error; public List<Source> Src; public ProgressBar Bar; public TextBlock Text; public Button Act, Open, Send; }

partial class CutWindow : Window {
  [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int n);
  readonly FrameworkElement root; readonly Timeline tl = new Timeline(); readonly VideoHost host = new VideoHost(); Player mp; bool mpReady; string pending; double pendingSeek = -1;
  public readonly List<Source> Src = new List<Source>(); public List<Seg> Segs = new List<Seg>(); int cur = -1; bool paused = true, inPreview, filling; double pos;
  readonly Stack<string> undo = new Stack<string>(), redo = new Stack<string>(); readonly List<Job> queue = new List<Job>(); Thread worker; readonly Cancel bg = new Cancel(); Cancel listenCancel, sceneCancel; public bool Mute;
  T G<T>(string n) where T : class { var e = root.FindName(n) as T; if (e == null) throw new InvalidOperationException(n); return e; }
  Button Bt(string n) { return G<Button>(n); } TextBlock Tb(string n) { return G<TextBlock>(n); } TextBox Tx(string n) { return G<TextBox>(n); } ComboBox Cb(string n) { return G<ComboBox>(n); } CheckBox Ck(string n) { return G<CheckBox>(n); } RadioButton Rb(string n) { return G<RadioButton>(n); }
  static string TagOf(ComboBox c) { var i = c.SelectedItem as ComboBoxItem; return i == null || i.Tag == null ? "" : i.Tag.ToString(); }
  Source S { get { return cur >= 0 && cur < Src.Count ? Src[cur] : null; } }
  void Say(string s) { Tb("status").Text = s; }
  void Ui(Action a) { Dispatcher.BeginInvoke(a); }
  void On(string n, Action a) { Bt(n).Click += (s, e) => Try(a); }
  void Try(Action a) { try { a(); } catch (CutError e) { Say(e.Message); } }

  public CutWindow() {
    using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("ui.xaml")) root = (FrameworkElement)XamlReader.Load(s);
    Content = root; Title = "틀음 자르기"; Width = 1320; Height = 860; MinWidth = 1080; MinHeight = 680; WindowStartupLocation = WindowStartupLocation.CenterScreen; Background = new SolidColorBrush(Color.FromRgb(0x10, 0x14, 0x1D)); AllowDrop = true;
    try { Icon = System.Windows.Interop.Imaging.CreateBitmapSourceFromHIcon(System.Drawing.Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location).Handle, Int32Rect.Empty, System.Windows.Media.Imaging.BitmapSizeOptions.FromEmptyOptions()); } catch { }
    try { var f = Path.Combine(Tool.Root, @"portable_config\fonts\"); if (File.Exists(f + "SongMyung-Regular.ttf")) Tb("brand").FontFamily = new FontFamily(new Uri(f), "./#Song Myung"); } catch { }
    SourceInitialized += (s, e) => { int on = 1; try { DwmSetWindowAttribute(new WindowInteropHelper(this).Handle, 20, ref on, 4); } catch { } };
    G<ContentControl>("timeline").Content = tl; host.Ready += StartPlayer; var wa = SystemParameters.WorkArea; if (Width > wa.Width) Width = wa.Width; if (Height > wa.Height) Height = wa.Height;
    Drop += (s, e) => { var f = e.Data.GetData(DataFormats.FileDrop) as string[]; if (f != null) AddFiles(ByName(f)); }; Closing += OnClose; PreviewKeyDown += Keys_;
    On("add", Browse); On("joinAdd", Browse); On("start0", () => Start(0)); On("start1", () => Start(1)); On("start2", () => Start(2)); On("go", Go); On("segClear", ClearAll); On("times", Times); On("snap", Snap); On("full", Full); Drags(G<ListBox>("segList")); for (int i = 0; i < 3; i++) { int k = i; Rb("mode" + i).Checked += (s, e) => { if (!filling) Mode(k); }; } Cb("splitBy").SelectionChanged += (s, e) => { if (!IsLoaded) return; var k = TagOf(Cb("splitBy")); Tx("splitN").Text = k == "n" ? "2" : k == "min" ? "10" : k == "sec" ? "60" : k == "mb" ? "100" : "3"; SplitText(); }; Tx("splitN").KeyDown += (s, e) => { if (e.Key == Key.Enter) { Try(SplitEven); e.Handled = true; } }; Cb("sortBy").SelectionChanged += (s, e) => { int k = Cb("sortBy").SelectedIndex; if (k > 0) { Try(() => Sort(k)); Cb("sortBy").SelectedIndex = 0; Focus_(); } }; On("undo", Undo); On("redo", Redo); On("play", Toggle); On("fBack", () => Step(-1)); On("fNext", () => Step(1)); On("setIn", () => Mark_(true)); On("setOut", () => Mark_(false)); On("keep", Keep); On("cutOut", CutSel); On("split", SplitHere); On("preview", Preview); On("store", Store); On("load", OpenWork);
    On("segUp", () => Move(-1)); On("segDown", () => Move(1)); On("segDel", DeleteSeg); On("segSplit", SplitEven); On("listen", Listen); On("translate", Translate); On("who", Speakers); On("cueOut", CueSave); On("cueFix", CueFix); On("digest", ReadAll); On("digOut", DigestSave); On("sheetClose", CloseSheet); On("cueCut", () => CueEdit(true)); On("cueKeep", () => CueEdit(false)); On("silDo", SilenceCut); On("filDo", FillerCut); On("hiDo", Highlights); On("scDo", FindScenes); On("scPrev", () => Jump(-1)); On("scNext", () => Jump(1)); On("scCut", BlackCut); On("browse", PickFolder); On("save", Save);
    for (int i = 0; i < 6; i++) { int k = i; Rb("tab" + i).Checked += (s, e) => { CloseSheet(); if (k != 5) Place(false); for (int q = 0; q < 6; q++) G<FrameworkElement>("page" + q).Visibility = q == k ? Visibility.Visible : Visibility.Collapsed; if (k == 2) Quiet(); else { tl.Ghost.Clear(); tl.InvalidateVisual(); } }; }
    tl.Seek += t => { if (inPreview) LeavePreview(t); else if (mp != null) mp.Seek(t); Pos(t); }; tl.Selected += SelText; tl.EditBegin += Snapshot; tl.Edited += (s, done) => { tl.Active = s; if (done) Refresh(); else { SegRows(true); } };
    var list = G<ListBox>("segList"); list.SelectionChanged += (s, e) => { if (filling) return; var q = Picked(); tl.Active = q; SpeedPick(); tl.InvalidateVisual(); }; list.MouseDoubleClick += (s, e) => { var q = Picked(); if (q != null) GoSeg(q); };
    G<ListBox>("cueList").SelectionChanged += (s, e) => CueText(); G<ListBox>("cueList").MouseDoubleClick += (s, e) => { var c = CueSel().FirstOrDefault(); if (c != null) Goto(c.A); }; Tx("cueFind").TextChanged += (s, e) => CueRows(); Cb("subPick").SelectionChanged += (s, e) => { if (!filling) Try(PickSub); };
    foreach (var n in new[] { "silDb", "silMin", "silPad" }) G<Slider>(n).ValueChanged += (s, e) => Quiet();
    foreach (var n in new[] { "mSmart", "mEnc", "mAud", "oneFile", "eachFile" }) Rb(n).Checked += (s, e) => Modes(); foreach (var n in new[] { "quality", "subs", "audio", "height" }) Cb(n).SelectionChanged += (s, e) => { if (!filling) Modes(); };
    LookInit(); Tx("clock").KeyDown += (s, e) => { if (e.Key == Key.Enter) { double t = U.ParseClock(Tx("clock").Text); if (t >= 0) Goto(t); Focus_(); e.Handled = true; } }; Loaded += (s, e) => { Modes(); Refresh(); LookText(); SilText(); SelText(); Focus_(); };
    SizeChanged += (s, e) => { bool tight = ActualWidth < 1290 && !big; Bt("rate").Visibility = Bt("snap").Visibility = Bt("full").Visibility = Tb("total").Visibility = tight ? Visibility.Collapsed : Visibility.Visible; Bt("split").Content = tight ? "나누기" : "여기서 나누기"; };
  }
  void SpeedPick() { var q = Picked() ?? tl.Active; var c = Cb("segSpeed"); bool was = filling; filling = true; c.IsEnabled = q != null; double v = q == null ? 1 : q.Speed; foreach (ComboBoxItem i in c.Items) if (U.D(i.Tag) == v) c.SelectedItem = i; filling = was; }
  void Focus_() { Keyboard.ClearFocus(); FocusManager.SetFocusedElement(this, this); Focusable = true; Focus(); }
  public FrameworkElement Root { get { return root; } } public Timeline Line { get { return tl; } } public Player Mp { get { return mp; } } public IEnumerable<Job> Jobs { get { return queue; } }

  // ------------------------------------------------------------ 재생
  void StartPlayer() {
    ThreadPool.QueueUserWorkItem(_ => { try { var p = new Player(); p.Changed += (n, v) => Ui(() => Prop(n, v)); p.Event += e => Ui(() => { if (e == "file-loaded" && pendingSeek >= 0) { mp.Seek(pendingSeek); pendingSeek = -1; } }); p.Dir = liveDir; p.Start(host.Child, Mute); Ui(() => { mp = p; mpReady = true; Live(); if (pending != null) { mp.Load(pending, AnyLoose()); pending = null; } }); } catch (Exception e) { Ui(() => Say(e.Message)); } });
  }
  void LoadUrl(string u, double at) { pendingSeek = at; if (mpReady) mp.Load(u, AnyLoose()); else pending = u; Rate(); Live(); }
  bool AnyLoose() { return Src.Any(s => Renderer.Loose(s.M)); }
  void Prop(string n, object v) {
    if (n == "pause" && v is bool) { paused = (bool)v; Bt("play").Content = paused ? "\uE768" : "\uE769"; Bt("play").ToolTip = paused ? "재생 (Space)" : "잠시 멈춤 (Space)"; }
    if (n == "time-pos" && v != null && pendingSeek < 0) { double t = U.D(v); if (inPreview && hop >= 0) Hop(t); else if (inPreview) { double acc = 0; foreach (var s in Segs) { if (t < acc + s.Len || s == Segs[Segs.Count - 1]) { if (s.Src != cur) { cur = s.Src; ShowSource(false); } Pos(s.A + t - acc); tl.Active = s; break; } acc += s.Len; } } else Pos(t); }
  }
  void Pos(double t) { pos = t; tl.Pos = t; tl.Reveal(t); tl.InvalidateVisual(); LookMoved(); if (!Tx("clock").IsKeyboardFocused) Tx("clock").Text = U.Clock(t, true); }
  void Toggle() { if (S == null || mp == null) return; Place(false); if (paused && !inPreview && pos >= S.M.Duration - S.M.Frame * 2) mp.Seek(0); mp.Pause(!paused); }
  void Step(int d) { if (S == null || mp == null) return; if (inPreview) LeavePreview(pos); mp.Pause(true); if (S.M.Video != null) mp.Do(d > 0 ? "frame-step" : "frame-back-step"); else mp.Seek(Math.Max(0, pos + d * 0.05)); }
  void Goto(double t) { if (S == null) return; t = Math.Max(0, Math.Min(S.M.Duration, t)); if (inPreview) LeavePreview(t); else if (mp != null) mp.Seek(t); Pos(t); }
  void Preview() {
    if (Segs.Count == 0) return; Place(false); if (inPreview) { LeavePreview(pos); return; } inPreview = true; Bt("preview").Content = "원본 보기"; Say("저장될 결과를 이어서 재생합니다."); hop = -1;
    if (AnyLoose()) { HopTo(0); if (mp != null) mp.Pause(false); return; }
    LoadUrl(Player.Edl(Segs.Select(s => new KeyValuePair<string, double[]>(Src[s.Src].M.Path, new[] { s.A + Src[s.Src].M.Start, s.Len }))), 0); if (mp != null) mp.Pause(false);
  }
  // 색인이 없는 형식(TS 등)은 원본을 재생하며 구간 사이를 건너뛴다
  int hop = -1; bool hopIn;
  void HopTo(int k) { hop = k; hopIn = false; var s = Segs[k]; tl.Active = s; if (k == 0 || s.Src != cur) { if (s.Src != cur) { cur = s.Src; ShowSource(false); } LoadUrl(S.M.Path, s.A); } else mp.Seek(s.A); }
  void Hop(double t) {
    if (hop >= Segs.Count) { LeavePreview(pos); return; } var s = Segs[hop]; if (!hopIn) { if (t < s.A - 0.15 || t >= s.B) return; hopIn = true; }
    if (t < s.B - S.M.Frame * 0.6) { Pos(t); return; } if (hop + 1 < Segs.Count) HopTo(hop + 1); else mp.Pause(true);
  }
  void LeavePreview(double t) { inPreview = false; hop = -1; Rate(); Bt("preview").Content = "결과 보기"; if (mp != null) mp.Pause(true); LoadUrl(S.M.Path, t); Say(""); }

  // ------------------------------------------------------------ 파일
  void Browse() { var d = new Microsoft.Win32.OpenFileDialog { Multiselect = true, Title = new[] { "자를 영상이나 음악 고르기", "합칠 영상을 모두 고르기", "나눌 영상이나 음악 고르기" }[mode], Filter = "영상과 음악|*.mp4;*.mkv;*.mov;*.avi;*.webm;*.ts;*.m2ts;*.mts;*.wmv;*.flv;*.m4v;*.mpg;*.mpeg;*.vob;*.3gp;*.asf;*.tp;*.mp3;*.m4a;*.flac;*.wav;*.ogg;*.opus;*.aac;*.wma|모든 파일|*.*" }; if (d.ShowDialog(this) == true) AddFiles(ByName(d.FileNames)); }
  public void AddFiles(string[] files) { AddFiles(files, null); }
  public void AddFiles(string[] files, Action then) {
    var work = files.FirstOrDefault(f => f.EndsWith(".teureumcut", StringComparison.OrdinalIgnoreCase)); if (work != null) { ReadWork(work); return; } Say("파일을 읽는 중…");
    ThreadPool.QueueUserWorkItem(_ => { var ok = new List<Media>(); string bad = null; foreach (var f in files) try { if (SubFile.Ext.Contains(Path.GetExtension(f).ToLowerInvariant())) { var q = f; Ui(() => UseSub(q)); continue; } ok.Add(Media.Open(f, bg)); } catch (OperationCanceledException) { return; } catch (Exception e) { bad = Path.GetFileName(f) + ": " + e.Message; }
      Ui(() => { if (ok.Count > 0) Snapshot(); foreach (var m in ok) AddMedia(m, true); if (Src.Count == ok.Count) dirty = false; if (ok.Count > 0) { cur = Src.Count - ok.Count; ShowSource(true); Refresh(); } Say(bad ?? (Src.Count > 1 ? (Rb("eachFile").IsChecked == true ? "파일마다 따로 처리합니다." : "여러 파일이 목록 순서대로 이어집니다.") : "")); if (then != null) then(); }); });
  }
  Source AddMedia(Media m, bool seg) {
    var s = new Source { M = m }; Src.Add(s); int i = Src.Count - 1; if (seg) Segs.Add(new Seg { Src = i, A = 0, B = m.Duration }); s.SubChoices.AddRange(SubFile.Beside(m.Path)); s.W = new Wave();
    ThreadPool.QueueUserWorkItem(_ => { try { int n = 0; var w = Analyze.Load(m, bg, p => { if (++n % 40 == 0) Ui(() => { if (S == s) tl.InvalidateVisual(); }); }, s.W); Ui(() => { if (S == s) { G<Slider>("silDb").Value = Math.Max(-58, Math.Min(-18, w.Floor() + 8)); tl.InvalidateVisual(); Quiet(); } }); } catch { } });
    ThreadPool.QueueUserWorkItem(_ => { try { List<Cue> c = null; string name = ""; foreach (var f in s.SubChoices) { c = SubFile.Read(f); if (c.Count > 0) { name = f; break; } } if (name == "") { var t = SubFile.Best(m); if (t != null) { c = SubFile.Embedded(m, t, Path.GetTempPath(), bg); name = "#" + t.Index; } } if (name != "" && c.Count > 0) Ui(() => { if (s.Cues == null) { s.Cues = c; s.SubName = name; if (S == s) { SubMenu(); CueRows(); } } }); } catch { } });
    if (Src.Count == 1) { Tx("folder").Text = Path.GetDirectoryName(m.Path); AutoName(); } return s;
  }
  void ShowSource(bool load) {
    G<FrameworkElement>("empty").Visibility = Src.Count > 0 ? Visibility.Collapsed : Visibility.Visible; if (S == null) return; host.Visibility = Visibility.Visible; if (G<ContentControl>("video").Content == null) G<ContentControl>("video").Content = host; Chips();
    if (tl.M != S.M) tl.Show(S.M, S.W, cur); tl.Marks = S.Marks; tl.Segs = Segs; Tb("total").Text = "/ " + U.Clock(S.M.Duration, false); if (load) { inPreview = false; Bt("preview").Content = "결과 보기"; LoadUrl(S.M.Path, 0); Pos(0); } SelText(); SubMenu(); CueRows(); Quiet(); SceneText(); DigestRows(); Modes(); Title = Path.GetFileName(S.M.Path) + " - 틀음 자르기";
  }
  void Chips() {
    var p = G<StackPanel>("files"); p.Children.Clear();
    for (int i = 0; i < Src.Count; i++) { int k = i; var b = new RadioButton { Style = (Style)root.FindResource("Pick"), IsChecked = i == cur, Margin = new Thickness(0, 0, 6, 0), VerticalAlignment = VerticalAlignment.Center, MaxWidth = 230, GroupName = "files", ToolTip = Src[i].M.Path + "\n" + Spec(Src[i].M) + "\n" + U.Clock(Src[i].M.Duration, false) + "  ·  " + U.Size(Src[i].M.Size), Content = new TextBlock { Text = (Src.Count > 1 ? (i + 1) + "  " : "") + Path.GetFileName(Src[i].M.Path), TextTrimming = TextTrimming.CharacterEllipsis } }; b.Click += (s, e) => { cur = k; ShowSource(true); }; p.Children.Add(b); }
  }

  // ------------------------------------------------------------ 구간
  object[] SegJson() { return Segs.Select(s => (object)new object[] { s.Src, s.A, s.B, s.Name, s.Speed }).ToArray(); }
  string State() { return U.ToJson(new object[] { SegJson(), FxJson() }); }
  void SegRead(IEnumerable<object> l) { Segs = l.Select(o => { var a = U.Arr(o).ToArray(); double v = a.Length > 4 ? U.D(a[4]) : 1; return new Seg { Src = (int)U.L(a[0]), A = U.D(a[1]), B = U.D(a[2]), Name = U.S(a[3]), Speed = v >= 0.1 && v <= 100 ? v : 1 }; }).ToList(); tl.Active = null; }
  void Restore(string j) { var a = U.Arr(U.Json(j)).ToArray(); int k = Fxs.IndexOf(FxOn); SegRead(U.Arr(a[0])); FxRead(U.Arr(a[1]), null); if (k >= 0 && k < Fxs.Count) FxOn = Fxs[k]; else Place(false); Refresh(); FxShown(); }
  void Snapshot() { dirty = true; touched = true; undo.Push(State()); redo.Clear(); } void Undo() { if (undo.Count == 0) return; splitLimit = 0; redo.Push(State()); Restore(undo.Pop()); } void Redo() { if (redo.Count == 0) return; undo.Push(State()); Restore(redo.Pop()); }
  void Refresh() { tl.Segs = Segs; SegRows(false); tl.InvalidateVisual(); Bt("undo").IsEnabled = undo.Count > 0; Bt("redo").IsEnabled = redo.Count > 0; Bt("save").IsEnabled = Segs.Count > 0; CueMarks(); JoinText(); SpeedPick(); Modes(); if (IsLoaded) Reshape(); if (inPreview) LeavePreview(pos); }
  Seg Picked() { var i = G<ListBox>("segList").SelectedItem as ListBoxItem; return i == null ? null : i.Tag as Seg; }
  void SegRows(bool textOnly) {
    var l = G<ListBox>("segList"); double sum = Segs.Sum(s => s.Out); Tb("segInfo").Text = Segs.Count == 0 ? (mode == 1 ? "합칠 영상이 없습니다" : "남긴 구간이 없습니다") : (mode == 1 ? "합칠 영상 " : mode == 2 ? "나눈 조각 " : "남긴 구간 ") + Segs.Count + "개  ·  모두 " + U.Clock(sum, false); filling = true;
    if (textOnly && l.Items.Count == Segs.Count) { foreach (ListBoxItem i in l.Items) { var s = (Seg)i.Tag; Row(i, s); if (s == tl.Active) { l.SelectedItem = i; l.ScrollIntoView(i); } } }
    else { l.Items.Clear(); foreach (var s in Segs) { var i = new ListBoxItem { Tag = s, Cursor = Cursors.Hand }; Row(i, s); l.Items.Add(i); if (s == tl.Active) l.SelectedItem = i; } } filling = false;
  }
  void Row(ListBoxItem i, Seg s) {
    var g = new Grid { Height = 46, Margin = new Thickness(10, 0, 12, 0), Background = Brushes.Transparent }; foreach (var w in new[] { 26.0, -1, 70 }) g.ColumnDefinitions.Add(new ColumnDefinition { Width = w < 0 ? new GridLength(1, GridUnitType.Star) : new GridLength(w) });
    var dim = (Brush)root.FindResource("Dim"); var n = new TextBlock { Text = (Segs.IndexOf(s) + 1).ToString(), Foreground = (Brush)root.FindResource("Hot"), FontWeight = FontWeights.Bold }; var t = new StackPanel { VerticalAlignment = VerticalAlignment.Center }; var md = Src[s.Src].M; bool whole = s.A <= 0.001 && s.B >= md.Duration - 0.001; t.Children.Add(new TextBlock { Text = mode == 1 ? Path.GetFileName(md.Path) : U.Clock(s.A, true) + "  –  " + U.Clock(s.B, true), TextTrimming = TextTrimming.CharacterEllipsis }); if (mode == 1) t.Children.Add(new TextBlock { Text = (whole ? "" : U.Clock(s.A, true) + " – " + U.Clock(s.B, true) + "  ·  ") + Spec(md), Foreground = dim, FontSize = 11, TextTrimming = TextTrimming.CharacterEllipsis });
    else if (Src.Count > 1 || s.Name.Length > 0) t.Children.Add(new TextBlock { Text = s.Name.Length > 0 ? s.Name : Path.GetFileName(Src[s.Src].M.Path), Foreground = dim, FontSize = 11, TextTrimming = TextTrimming.CharacterEllipsis }); var d = new TextBlock { Text = (s.Speed != 1 ? s.Speed.ToString("0.##", U.C) + "배  " : "") + U.Clock(s.Out, s.Out < 60 && s.Speed == 1), Foreground = dim, HorizontalAlignment = HorizontalAlignment.Right };
    Grid.SetColumn(t, 1); Grid.SetColumn(d, 2); g.Children.Add(n); g.Children.Add(t); g.Children.Add(d); i.Content = g;
  }
  void GoSeg(Seg s) { if (s.Src != cur) { cur = s.Src; ShowSource(true); pendingSeek = s.A; } tl.Active = s; Goto(s.A); if (tl.Span < tl.M.Duration * 0.999 || s.Len < tl.M.Duration / 40) { tl.Span = Math.Min(tl.M.Duration, Math.Max(2, s.Len * 1.6)); tl.From = Math.Max(0, Math.Min(tl.M.Duration - tl.Span, s.A - s.Len * 0.3)); } tl.InvalidateVisual(); }
  void SelText() { Tb("selInfo").Text = tl.SelA < 0 ? "" : tl.SelB > tl.SelA ? U.Clock(tl.SelA, true) + " – " + U.Clock(tl.SelB, true) + "  (" + U.Clock(tl.SelB - tl.SelA, true) + ")" : U.Clock(tl.SelA, true) + " 부터"; bool on = tl.SelB > tl.SelA && tl.SelA >= 0; Bt("keep").IsEnabled = Bt("cutOut").IsEnabled = on; }
  void Mark_(bool start) { if (S == null) return; double f = S.M.Frame; if (start) { if (tl.SelB <= pos) tl.SelB = -1; tl.SelA = pos; if (tl.SelB < 0) Say("끝낼 자리에서 ‘끝 O’를 누르세요."); } else { double b = Math.Min(S.M.Duration, S.M.Video != null ? pos + f : pos); if (tl.SelA < 0 || tl.SelA >= b) tl.SelA = 0; tl.SelB = b; Say(""); } SelText(); tl.InvalidateVisual(); }
  bool Untouched(int src) { var l = Segs.Where(s => s.Src == src).ToList(); return l.Count == 1 && l[0].A <= 0.001 && l[0].B >= Src[src].M.Duration - 0.001; }
  void KeepRanges(int src, List<double[]> r, bool replace) {
    int at = Segs.FindIndex(s => s.Src == src); if (replace || Untouched(src)) Segs.RemoveAll(s => s.Src == src); else at = Segs.FindLastIndex(s => s.Src == src) + 1; if (at < 0 || at > Segs.Count) at = Segs.Count;
    foreach (var x in r) { var hit = Segs.Where(s => s.Src == src && s.A < x[1] && s.B > x[0]).ToList(); if (hit.Count > 0) { hit[0].A = Math.Min(x[0], hit.Min(s => s.A)); hit[0].B = Math.Max(x[1], hit.Max(s => s.B)); foreach (var h in hit.Skip(1)) Segs.Remove(h); tl.Active = hit[0]; } else { var s = new Seg { Src = src, A = x[0], B = x[1] }; at = Math.Min(at, Segs.Count); Segs.Insert(at++, s); tl.Active = s; } }
  }
  public static List<Seg> Subtract(List<Seg> l, int src, List<double[]> cut, double min) {
    foreach (var c in cut) { var r = new List<Seg>(); foreach (var s in l) { if (s.Src != src || c[1] <= s.A || c[0] >= s.B) { r.Add(s); continue; } if (c[0] - s.A >= min) r.Add(s.Part(s.A, c[0])); if (s.B - c[1] >= min) r.Add(s.Part(c[1], s.B)); } l = r; } return l;
  }
  void Remove(List<double[]> cut, string what) { if (S == null || cut.Count == 0) return; Snapshot(); double before = Segs.Sum(s => s.Len); Segs = Subtract(Segs, cur, cut, S.M.Frame * 2); tl.Active = null; Refresh(); Say(what + " " + cut.Count + "곳, " + U.Clock(before - Segs.Sum(s => s.Len), true) + " 줄었습니다. 되돌리기는 Ctrl+Z"); }
  void Clear() { tl.SelA = tl.SelB = -1; SelText(); tl.InvalidateVisual(); }
  void Keep() { if (S == null || tl.SelB <= tl.SelA || tl.SelA < 0) return; Snapshot(); KeepRanges(cur, new List<double[]> { new[] { tl.SelA, tl.SelB } }, false); Clear(); Refresh(); Say(""); }
  void CutSel() { if (tl.SelB <= tl.SelA || tl.SelA < 0) return; var r = new List<double[]> { new[] { tl.SelA, tl.SelB } }; Clear(); Remove(r, "뺀 곳"); }
  void SplitHere() { var s = Segs.FirstOrDefault(x => x.Src == cur && pos > x.A + 0.01 && pos < x.B - 0.01); if (s == null) return; Snapshot(); var n = s.Part(pos, s.B); s.B = pos; Segs.Insert(Segs.IndexOf(s) + 1, n); tl.Active = n; Refresh(); }
  void Move(int d) { var s = Picked(); if (s == null) return; int i = Segs.IndexOf(s), j = i + d; if (j < 0 || j >= Segs.Count) return; Snapshot(); Segs.RemoveAt(i); Segs.Insert(j, s); tl.Active = s; Refresh(); }
  void DeleteSeg() { var s = Picked() ?? tl.Active; if (s == null) return; int i = Segs.IndexOf(s); if (i < 0) return; Snapshot(); Segs.RemoveAt(i); tl.Active = Segs.Count > 0 ? Segs[Math.Min(i, Segs.Count - 1)] : null; Refresh(); }
  // ------------------------------------------------------------ 자르기 · 합치기 · 나누기
  [DllImport("shlwapi.dll", CharSet = CharSet.Unicode)] static extern int StrCmpLogicalW(string a, string b);
  static string[] ByName(string[] f) { var l = f.ToList(); l.Sort((a, b) => StrCmpLogicalW(Path.GetFileName(a), Path.GetFileName(b))); return l.ToArray(); }
  int mode; static readonly string[] tail = { "_자름", "_합침", "_나눔" }; double splitLimit; string autoName = "";
  public void Mode(int k) {
    mode = k; filling = true; Rb("mode" + k).IsChecked = true; Rb(k == 2 ? "eachFile" : "oneFile").IsChecked = true; filling = false; Rb("tab0").Content = new[] { "구간", "합칠 영상", "나누기" }[k]; Rb("tab0").IsChecked = true;
    G<FrameworkElement>("joinBox").Visibility = k == 1 ? Visibility.Visible : Visibility.Collapsed; G<FrameworkElement>("splitBox").Visibility = k == 2 ? Visibility.Visible : Visibility.Collapsed; AutoName(); SplitText(); Refresh(); if (Src.Count > 0) Say(new[] { "아래 시간 막대를 끌어 구간을 고른 뒤 ‘남기기’나 ‘잘라내기’를 누르세요.", "위에서부터 차례로 이어집니다. 줄을 끌어 순서를 바꾸세요.", "나눌 방법을 고르고 ‘나누기’를 누르세요. S를 누르면 지금 위치에서 나눕니다." }[k]);
  }
  void AutoName() { if (Src.Count == 0) return; var t = Tx("fname").Text; if (t.Length > 0 && t != autoName) return; Tx("fname").Text = autoName = Path.GetFileNameWithoutExtension(Src[Segs.Count > 0 ? Segs[0].Src : 0].M.Path) + tail[mode]; }
  void Start(int k) { Mode(k); Browse(); }
  public void ClearAll() { if (Src.Count == 0) return; if (dirty && !Mute && MessageBox.Show(this, "고른 구간과 대사를 모두 지우고 새로 시작할까요? 되돌릴 수 없습니다.", "틀음 자르기", MessageBoxButton.YesNo, MessageBoxImage.None) != MessageBoxResult.Yes) return; if (sceneCancel != null) sceneCancel.Fire(); if (listenCancel != null) listenCancel.Fire(); if (aiCancel != null) aiCancel.Fire(); inPreview = false; if (mp != null) { mp.Pause(true); mp.Do("stop"); } Src.Clear(); Segs.Clear(); undo.Clear(); redo.Clear(); cur = -1; LookClear(); tl.M = null; tl.Forget(); Tx("fname").Text = autoName = ""; Tb("total").Text = ""; Title = "틀음 자르기"; G<StackPanel>("files").Children.Clear(); G<ContentControl>("video").Content = null; host.Visibility = Visibility.Collapsed; ShowSource(false); Clear(); CueRows(); DigestRows(); SceneText(); splitLimit = 0; autoAud = false; Cb("ext").Tag = null; Rb("mSmart").IsChecked = true; Refresh(); dirty = false; Say(""); }
  void Sort(int by) {
    if (by < 1 || Segs.Count < 2) return; Snapshot(); Comparison<Seg> c = (a, b) => by == 1 ? StrCmpLogicalW(Path.GetFileName(Src[a.Src].M.Path), Path.GetFileName(Src[b.Src].M.Path)) : by == 2 ? File.GetCreationTimeUtc(Src[a.Src].M.Path).CompareTo(File.GetCreationTimeUtc(Src[b.Src].M.Path)) : File.GetLastWriteTimeUtc(Src[a.Src].M.Path).CompareTo(File.GetLastWriteTimeUtc(Src[b.Src].M.Path));
    if (by == 4) Segs.Reverse(); else { var l = Segs.Select((s, i) => new KeyValuePair<int, Seg>(i, s)).ToList(); l.Sort((a, b) => { int r = c(a.Value, b.Value); return r != 0 ? r : a.Key.CompareTo(b.Key); }); Segs = l.Select(x => x.Value).ToList(); } Refresh();
  }
  static string Spec(Media m) { var v = m.Video; return v == null ? "소리  ·  " + (m.Audio.Count > 0 ? m.Audio[0].Codec.ToUpperInvariant() : "") : (m.Turned ? v.H + "×" + v.W : v.W + "×" + v.H) + "  ·  " + (v.Codec == "h264" ? "H.264" : v.Codec == "hevc" ? "H.265" : v.Codec.ToUpperInvariant()) + "  ·  " + v.Fps.ToString("0.##", U.C) + "fps"; }
  void JoinText() {
    if (mode != 1) return; string t; if (Segs.Count < 2) t = "영상을 둘 이상 넣으면 하나로 이어집니다."; else { var vids = Segs.Where(s => Src[s.Src].M.Video != null).ToList(); if (vids.Count == 0) t = "소리 파일을 하나로 잇습니다."; else if (vids.Count < Segs.Count) t = "영상과 소리 파일이 섞여 있습니다. 한 종류만 남겨 주세요."; else { var all = Src.Select(s => s.M).ToList(); var main = Renderer.MainOf(Segs, all); int odd = Segs.Count(s => !Renderer.Same(all[s.Src], main)); bool enc = Rb("mEnc").IsChecked == true, aud = Rb("mAud").IsChecked == true; var a0 = all[Segs[0].Src].Audio.FirstOrDefault(); bool snd = Segs.Select(s => all[s.Src].Audio.FirstOrDefault()).All(a => a == null ? a0 == null : a0 != null && a.Codec == a0.Codec && a.Rate == a0.Rate && a.Channels == a0.Channels); var tail2 = snd ? "" : " 소리는 형식이 서로 달라 하나로 맞춥니다.";
      t = aud ? "소리만 뽑아 하나로 잇습니다." : enc ? "‘저장’에서 고른 설정으로 모두 새로 만들어 합칩니다." : !Renderer.Copies(main) ? "원본 그대로 이을 수 없는 형식이라 고화질 H.264로 다시 만들어 합칩니다." : odd == 0 ? "규격이 같아 영상을 원본 화질 그대로 합칩니다." + tail2 : "규격이 다른 " + odd + "개만 " + Spec(main) + "에 맞춰 다시 만들고, 나머지는 원본 화질 그대로 둡니다." + tail2; } } Tb("joinInfo").Text = t;
  }
  void SplitText() { var k = TagOf(Cb("splitBy")); var u = k == "n" ? "개" : k == "min" ? "분" : k == "sec" ? "초" : k == "mb" ? "MB" : k == "scene" ? "초 이상" : ""; Tb("splitU").Text = u; Tx("splitN").Visibility = Tb("splitU").Visibility = u == "" ? Visibility.Collapsed : Visibility.Visible; if (sceneCancel == null) Tb("splitInfo").Text = k == "n" ? "남긴 구간마다 같은 길이로 나눕니다." : k == "mb" ? "원본 화질 그대로 저장할 때 한 파일이 이 용량을 넘지 않게 끊습니다." : k == "chap" ? "영상에 든 챕터마다 한 파일로 나눕니다." : k == "scene" ? "화면이 크게 바뀌는 자리에서 나누되, 이보다 짧은 조각은 만들지 않습니다." : "처음부터 이 길이로 끊고, 남은 끝부분은 따로 둡니다."; }
  // 맞닿은 구간은 한 덩어리로 보고 나눈다. 그래서 숫자를 바꿔 다시 눌러도 처음부터 새로 나뉜다.
  List<Seg> Whole() { var r = new List<Seg>(); foreach (var s in Segs) { var l = r.LastOrDefault(); if (l != null && l.Src == s.Src && l.Speed == s.Speed && Math.Abs(l.B - s.A) < 0.0005) { l.B = s.B; if (l.Name != s.Name) l.Name = ""; } else r.Add(s.Part(s.A, s.B)); } return r; }
  static IEnumerable<Seg> Cut(Seg s, IEnumerable<double> at) { double a = s.A; foreach (var t in at.Where(x => x > s.A + 0.05 && x < s.B - 0.05).OrderBy(x => x)) { yield return new Seg { Src = s.Src, A = a, B = t, Speed = s.Speed }; a = t; } yield return new Seg { Src = s.Src, A = a, B = s.B, Speed = s.Speed }; }
  void SplitDone(List<Seg> whole, List<Seg> r, double limit) { if (r.Count <= whole.Count) throw new CutError("나눌 자리가 없습니다. 숫자나 방법을 바꿔 보세요."); if (r.Count > 500) throw new CutError("한 번에 500개까지 나눌 수 있습니다."); Snapshot(); splitLimit = limit; Segs = r; tl.Active = null; Rb("eachFile").IsChecked = true; Refresh(); Say(r.Count + "개로 나눴습니다. 시간 막대에서 경계를 끌어 옮길 수 있습니다."); }
  void SplitEven() {
    if (sceneCancel != null) { sceneCancel.Fire(); return; } if (Segs.Count == 0) return; var by = TagOf(Cb("splitBy")); double n = U.D(Tx("splitN").Text); if (by != "chap" && n <= 0) throw new CutError("나눌 숫자를 적어 주세요."); var w = Whole(); var r = new List<Seg>();
    if (by == "chap") { foreach (var s in w) { var c = Src[s.Src].M.Chapters.Where(x => x.End > s.A + 0.05 && x.Start < s.B - 0.05).ToList(); if (c.Count == 0) r.Add(s); else { var at = c.Select(x => x.Start).ToList(); at.AddRange(c.Select(x => x.End).Where(e => !c.Any(y => Math.Abs(y.Start - e) < 0.5) && s.B - e > 0.5)); foreach (var q in Cut(s, at)) { var x = c.FirstOrDefault(y => y.Start < (q.A + q.B) / 2 && y.End > (q.A + q.B) / 2); q.Name = x == null ? "" : x.Title; r.Add(q); } } } if (r.Count == w.Count) throw new CutError("이 영상에는 나눌 챕터가 없습니다."); SplitDone(w, r, 0); return; }
    if (by == "n" || by == "min" || by == "sec") { foreach (var s in w) { double step = by == "n" ? s.Len / Math.Max(1, Math.Round(n)) : by == "min" ? n * 60 : n; if (s.Len / step > 500.5) throw new CutError("한 번에 500개까지 나눌 수 있습니다."); r.AddRange(Cut(s, Enumerable.Range(1, 501).Select(i => s.A + step * i))); } SplitDone(w, r, 0); return; }
    if (by == "scene" && w.Any(s => Src[s.Src].M.Video == null)) throw new CutError("소리 파일은 장면으로 나눌 수 없습니다."); if (by == "mb" && n < 1) throw new CutError("용량은 1 MB부터 적어 주세요.");
    var c2 = sceneCancel = new Cancel(); Bt("segSplit").Content = "멈추기"; var src = Src.ToList(); var was = State(); double limit = by == "mb" ? n * 1e6 : 0; int done = 0; var rate = src.Select(x => SoundRate(x.M)).ToArray();
    ThreadPool.QueueUserWorkItem(_ => { string bad = null; try { var seen = new Dictionary<Source, List<Mark>>(); foreach (var s in w) { var q = src[s.Src]; int k = done++; Action<double> tick = p => Ui(() => { if (sceneCancel == c2) Tb("splitInfo").Text = (by == "mb" ? "용량을 재는 중  " : "화면을 살펴보는 중  ") + (int)((k + Math.Max(0, Math.Min(1, p))) * 100 / w.Count) + "%"; });
          if (by == "mb") { double bps = rate[s.Src]; r.AddRange(Cut(s, bps > 0 ? Enumerable.Range(1, 501).Select(i => s.A + limit * 0.96 / bps * i) : Analyze.BySize(q.M, s.A, s.B, limit, c2, tick))); } else { List<Mark> m; if (!seen.TryGetValue(q, out m)) { int z = 0; m = q.Marks.Count > 0 ? q.Marks : Analyze.Scenes(q.M, c2, p => { if (++z % 60 == 0) tick(p); }); seen[q] = m; } var at = new List<double>(); double last = s.A; foreach (var x in m.Where(x => !x.Black).Select(x => x.T).OrderBy(x => x)) if (x - last >= n && s.B - x >= n) { at.Add(x); last = x; } r.AddRange(Cut(s, at)); } }
          Ui(() => { foreach (var x in seen) if (x.Key.Marks.Count == 0) x.Key.Marks = x.Value; if (S != null) tl.Marks = S.Marks; }); } catch (OperationCanceledException) { bad = "멈췄습니다."; } catch (Exception e) { bad = e.Message; }
      Ui(() => { sceneCancel = null; Bt("segSplit").Content = "나누기"; SplitText(); SceneText(); if (bad != null) { Say(bad); return; } if (State() != was) { Say("구간이 바뀌어 나누지 않았습니다. 다시 눌러 주세요."); return; } Try(() => SplitDone(w, r, limit)); }); });
  }
  // ‘소리만’으로 저장할 때 1초가 차지할 바이트. 0이면 원본 크기로 잰다
  double SoundRate(Media m) { if (Rb("mAud").IsChecked != true || m.Audio.Count == 0) return 0; var a = m.Audio[0]; var x = TagOf(Cb("ext")); double raw = Math.Max(8000, a.Rate) * (double)Math.Max(1, a.Channels); if (x == "wav") return raw * 2; bool dense = a.Codec == "flac" || a.Codec == "alac" || a.Codec == "truehd" || a.Codec.StartsWith("pcm_"); if (x == "flac" || x == "m4a" && dense) return a.Codec == "flac" && m.Video == null ? 0 : raw * 3; return Math.Max(a.Channels > 2 ? 48000 : 32000, m.Video == null ? m.Size / m.Duration : 0); }
  public void WriteTimes(string f) { File.WriteAllLines(f, Segs.Select((s, i) => (i + 1) + "\t" + U.Clock(s.A, true) + "\t" + U.Clock(s.B, true) + "\t" + U.Clock(s.Len, true) + "\t" + (s.Name.Length > 0 ? s.Name : Path.GetFileName(Src[s.Src].M.Path))).ToArray(), new UTF8Encoding(true)); }
  void Times() { if (Segs.Count == 0) return; var d = new Microsoft.Win32.SaveFileDialog { Filter = "글|*.txt", FileName = Path.GetFileNameWithoutExtension(Src[0].M.Path) + "_시간표.txt", InitialDirectory = Path.GetDirectoryName(Src[0].M.Path) }; if (d.ShowDialog(this) == true) { WriteTimes(d.FileName); Say("시간표를 저장했습니다."); } }
  void Snap() { if (S == null || S.M.Video == null || mp == null) return; var dir = Tx("folder").Text.Trim(); if (!Directory.Exists(dir)) throw new CutError("저장할 폴더를 고르세요."); var f = U.Free(Path.Combine(dir, Path.GetFileNameWithoutExtension(S.M.Path) + "_" + U.Clock(pos, true).Replace(':', '-') + ".png")); mp.Ask(_ => Ui(() => Say(File.Exists(f) ? Path.GetFileName(f) + " 저장했습니다." : "사진을 저장하지 못했습니다. 영상이 나온 뒤 다시 눌러 주세요.")), "screenshot-to-file", f, "video"); }
  void Go() { Save(); Rb("tab3").IsChecked = true; }
  bool big; WindowState wasState; WindowStyle wasStyle;
  public void Full() {
    if (!big && S == null) return; big = !big; var g = (Grid)root; double[] h = { 46, 0, 50, 172, 30 }; for (int i = 0; i < 5; i++) if (i != 1) g.RowDefinitions[i].Height = new GridLength(big && i != 2 ? 0 : h[i]); g.ColumnDefinitions[1].Width = new GridLength(big ? 0 : 392);
    if (big) { wasState = WindowState; wasStyle = WindowStyle; WindowState = WindowState.Normal; WindowStyle = WindowStyle.None; WindowState = WindowState.Maximized; } else { WindowStyle = wasStyle; WindowState = wasState; } Bt("full").Content = big ? "\uE73F" : "\uE740";
  }
  // 목록의 줄을 끌어 순서 바꾸기
  Point grab; Seg grabbed;
  public void Drop_(Seg s, int to) { int i = Segs.IndexOf(s); if (i < 0) return; if (to > i) to--; if (to == i) return; Snapshot(); Segs.RemoveAt(i); Segs.Insert(Math.Max(0, Math.Min(Segs.Count, to)), s); tl.Active = s; Refresh(); }
  static T Up<T>(object o) where T : DependencyObject { var d = o as DependencyObject; while (d != null && !(d is T)) d = d is Visual ? VisualTreeHelper.GetParent(d) : null; return d as T; }
  Seg moving;   // 끄는 구간은 창 안에만 둔다. 다른 프로그램이 준 자료는 객체로 되살리지 않는다
  void Drags(ListBox l) {
    l.PreviewMouseLeftButtonDown += (s, e) => { var i = Up<ListBoxItem>(e.OriginalSource); grabbed = i == null ? null : i.Tag as Seg; grab = e.GetPosition(l); };
    l.PreviewMouseMove += (s, e) => { if (grabbed == null || e.LeftButton != MouseButtonState.Pressed) return; var p = e.GetPosition(l); if (Math.Abs(p.Y - grab.Y) < 6) return; var g = grabbed; grabbed = null; moving = g; try { DragDrop.DoDragDrop(l, new DataObject("teureum-seg", "1"), DragDropEffects.Move); } finally { moving = null; } };
    l.DragOver += (s, e) => { if (moving != null) { e.Effects = DragDropEffects.Move; e.Handled = true; } };
    l.Drop += (s, e) => { if (moving == null) return; e.Handled = true; var i = Up<ListBoxItem>(e.OriginalSource); int to = Segs.Count; if (i != null) { to = l.Items.IndexOf(i); if (e.GetPosition(i).Y > i.ActualHeight / 2) to++; } Drop_(moving, to); };
  }

  // ------------------------------------------------------------ 대사
  void SubMenu() { filling = true; var c = Cb("subPick"); c.Items.Clear(); if (S != null) { foreach (var f in S.SubChoices) c.Items.Add(new ComboBoxItem { Content = Path.GetFileName(f), Tag = f }); foreach (var t in S.M.Subs.Where(x => SubFile.TextCodec(x.Codec))) c.Items.Add(new ComboBoxItem { Content = "내장 자막 " + (t.Title.Length > 0 ? t.Title : t.Lang), Tag = "#" + t.Index }); foreach (var k in S.Made.Keys) c.Items.Add(new ComboBoxItem { Content = k == "*" ? "받아쓴 대사" : k.Substring(1), Tag = k }); foreach (ComboBoxItem i in c.Items) if ((string)i.Tag == S.SubName) c.SelectedItem = i; }
    if (c.Items.Count == 0) { c.Items.Add(new ComboBoxItem { Content = "자막 없음" }); c.SelectedIndex = 0; } filling = false; }
  void PickSub() { var t = TagOf(Cb("subPick")); var s = S; if (s == null || t == "" || t == s.SubName) return; if (t[0] == '*') { s.Cues = s.Made[t]; s.SubName = t; } else if (t[0] == '#') { s.SubName = t; ThreadPool.QueueUserWorkItem(_ => { try { var c = SubFile.Embedded(s.M, s.M.Subs.First(x => "#" + x.Index == t), Path.GetTempPath(), bg); Ui(() => { if (s.SubName != t) return; s.Cues = c; CueRows(); }); } catch { } }); return; } else { s.Cues = SubFile.Read(t); s.SubName = t; } CueRows(); }
  public void UseSub(string f) { if (S == null) return; if (!S.SubChoices.Contains(f)) S.SubChoices.Add(f); S.Cues = SubFile.Read(f); S.SubName = f; SubMenu(); CueRows(); }
  void CueRows() {
    var l = G<ListBox>("cueList"); var q = Tx("cueFind").Text.Trim(); l.Items.Clear(); if (S != null && S.Cues != null) foreach (var c in S.Cues) if (q.Length == 0 || c.Text.IndexOf(q, StringComparison.CurrentCultureIgnoreCase) >= 0) l.Items.Add(CueRow(c)); CueMarks(); CueText();
    int f = S == null || S.Cues == null ? 0 : Analyze.Fillers(S.Cues).Count; Bt("filDo").IsEnabled = f > 0; if (S != null && S.Cues != null && S.Cues.Any(c => c.Words != null)) Tb("filInfo").Text = f > 0 ? "군말 " + f + "곳을 찾았습니다." : "받아쓴 대사에 군말이 없습니다.";
  }
  ListBoxItem CueRow(Cue c) { var g = new Grid { Margin = new Thickness(10, 7, 10, 7), Background = Brushes.Transparent }; g.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(58) }); g.ColumnDefinitions.Add(new ColumnDefinition()); var t = new TextBlock { Text = c.Text.Replace("\n", " "), TextWrapping = TextWrapping.Wrap, LineHeight = 20 }; Grid.SetColumn(t, 1); if (c.Who >= 0) { t.Margin = new Thickness(0, 19, 0, 0); var n = new TextBlock { Text = "화자 " + (c.Who + 1), Foreground = Voices[c.Who % Voices.Length], FontSize = 12, FontWeight = FontWeights.Bold, VerticalAlignment = VerticalAlignment.Top, HorizontalAlignment = HorizontalAlignment.Left, Cursor = Cursors.Hand, ToolTip = "이 사람의 대사 모두 고르기", Background = Brushes.Transparent }; int who = c.Who; n.PreviewMouseLeftButtonDown += (s, e) => { PickVoice(who); e.Handled = true; }; Grid.SetColumn(n, 1); g.Children.Insert(0, n); } g.Children.Add(new TextBlock { Text = U.Clock(c.A, false), Foreground = (Brush)root.FindResource("Dim"), FontSize = 12, VerticalAlignment = VerticalAlignment.Top, Margin = new Thickness(0, 2, 0, 0) }); g.Children.Add(t); return new ListBoxItem { Content = g, Tag = c }; }
  List<Cue> CueSel() { return G<ListBox>("cueList").SelectedItems.Cast<ListBoxItem>().Select(i => (Cue)i.Tag).OrderBy(c => c.A).ToList(); }
  void CueMarks() { foreach (ListBoxItem i in G<ListBox>("cueList").Items) { var c = (Cue)i.Tag; double m = (c.A + c.B) / 2; bool on = Segs.Any(s => s.Src == cur && m >= s.A && m < s.B); i.Opacity = on ? 1 : 0.38; ((TextBlock)((Grid)i.Content).Children.Cast<UIElement>().Last()).TextDecorations = on ? null : TextDecorations.Strikethrough; } }
  void CueText() { var s = CueSel(); Bt("cueCut").IsEnabled = Bt("cueKeep").IsEnabled = s.Count > 0; Bt("cueFix").IsEnabled = s.Count == 1; Tb("cueInfo").Text = s.Count > 0 ? s.Count + "개 대사, " + U.Clock(s.Sum(c => c.B - c.A), true) : S != null && S.Cues != null ? "대사를 골라 지우면 영상도 같이 잘립니다. 두 번 누르면 그 장면으로 갑니다." : "자막 파일을 끌어 놓거나, 말소리를 받아쓰면 글을 지우듯 영상을 자를 수 있습니다."; Bt("cueOut").IsEnabled = S != null && S.Cues != null && S.Cues.Count > 0; }
  void CueEdit(bool cut) {
    var sel = CueSel(); if (sel.Count == 0) return; var all = S.Cues; var r = new List<double[]>();
    foreach (var c in sel) { int i = all.IndexOf(c); double a = c.A, b = c.B; if (cut) { bool nx = i + 1 < all.Count && sel.Contains(all[i + 1]); if (nx) b = Math.Max(b, all[i + 1].A); } else { a = Math.Max(i > 0 ? Math.Min(all[i - 1].B, a) : 0, a - 0.12); b = Math.Min(i + 1 < all.Count ? Math.Max(all[i + 1].A, b) : S.M.Duration, b + 0.18); if (i + 1 < all.Count && sel.Contains(all[i + 1]) && all[i + 1].A - b < 1) b = all[i + 1].A; }
      if (r.Count > 0 && a <= r[r.Count - 1][1] + 0.01) r[r.Count - 1][1] = Math.Max(r[r.Count - 1][1], b); else r.Add(new[] { a, Math.Min(S.M.Duration, b) }); }
    if (cut) Remove(r, "잘라 낸 대사"); else { Snapshot(); KeepRanges(cur, r, true); Refresh(); Say("고른 대사 " + r.Count + "곳만 남겼습니다. 되돌리기는 Ctrl+Z"); }
  }
  void Listen() {
    if (listenCancel != null) { listenCancel.Fire(); return; } var s = S; if (s == null) return; if (s.M.Audio.Count == 0) throw new CutError("소리가 없는 파일입니다."); string py, md; if (!Analyze.AsrReady(out py, out md)) { AskAi(0); return; }
    var c = listenCancel = new Cancel(); Bt("listen").Content = "멈추기"; Say("말소리를 듣는 중입니다. 이 PC 안에서만 처리합니다."); var got = new List<Cue>(); s.Made["*"] = got; s.Cues = got; s.SubName = "*"; SubMenu(); CueRows();
    ThreadPool.QueueUserWorkItem(_ => { string msg = "받아쓰기를 마쳤습니다."; try { Analyze.Listen(s.M, "auto", 0, s.M.Duration, c, (p, q) => Ui(() => { if (q != null) { dirty = true; got.Add(q); if (S == s && s.Cues == got && Tx("cueFind").Text.Length == 0) G<ListBox>("cueList").Items.Add(CueRow(q)); } else Say("말소리를 듣는 중  " + (int)(p * 100) + "%"); })); } catch (OperationCanceledException) { msg = "받아쓰기를 멈췄습니다. 여기까지 받아쓴 대사는 쓸 수 있습니다."; } catch (Exception e) { msg = e.Message; }
      Ui(() => { listenCancel = null; Bt("listen").Content = "말소리 받아쓰기"; Say(msg); if (S == s) CueRows(); }); });
  }

  // ------------------------------------------------------------ AI: 번역, 화자, 정리
  static readonly Brush[] Voices = new[] { "#FFAA77", "#7CC4FF", "#9BE08A", "#E7A6FF", "#FFD766", "#FF8FA3", "#6FE3D2", "#C9CFDB" }.Select(x => { var b = new SolidColorBrush((Color)ColorConverter.ConvertFromString(x)); b.Freeze(); return (Brush)b; }).ToArray();
  Cancel aiCancel; Button aiBtn; object aiText; Share share; string aiWhat = "";
  // 한 번에 하나씩. 같은 단추를 다시 누르면 멈춘다.
  void AiRun(string btn, string what, Action<Cancel, Action<double>> work, Action<string> end) {
    var b = Bt(btn); if (aiCancel != null) { if (aiBtn == b) { aiCancel.Fire(); return; } throw new CutError(aiWhat + " 중입니다. 끝난 뒤에 눌러 주세요."); } var c = aiCancel = new Cancel(); aiBtn = b; aiText = b.Content; aiWhat = what; b.Content = "멈추기"; Say(what + " 중입니다. 이 PC 안에서만 처리합니다."); int last = -1;
    ThreadPool.QueueUserWorkItem(_ => { string bad = null; try { work(c, p => { int n = (int)(p * 100); if (n == last) return; last = n; Ui(() => { if (aiCancel == c) Say(what + " 중  " + n + "%"); }); }); } catch (OperationCanceledException) { bad = "멈췄습니다."; } catch (Exception e) { bad = e.Message; } Ui(() => { aiCancel = null; b.Content = aiText; Say(bad ?? what + "을 마쳤습니다."); end(bad); }); });
  }
  List<Cue> NeedCues() { if (S == null) throw new CutError("먼저 영상을 여세요."); if (S.Cues == null || S.Cues.Count == 0) throw new CutError("먼저 대사 칸에서 말소리를 받아쓰거나 자막 파일을 끌어 놓으세요."); if (listenCancel != null) throw new CutError("받아쓰기가 끝난 뒤에 눌러 주세요."); return S.SubName.Length > 1 && S.SubName[0] == '*' && S.Orig != null ? S.Orig : S.Cues; }
  void Translate() {
    if (aiCancel != null) { AiRun("translate", "", null, null); return; } var s = S; var from = NeedCues().ToList(); if (!Ai.HasMt) { AskAi(1); return; } var to = TagOf(Cb("lang")); var ko = (string)((ComboBoxItem)Cb("lang").SelectedItem).Content; string k1 = "*" + ko + " 번역", k2 = "*" + ko + " + 원문";
    var one = from.Select(c => new Cue { A = c.A, B = c.B, Text = c.Text, Who = c.Who }).ToList(); var two = from.Select(c => new Cue { A = c.A, B = c.B, Text = c.Text, Who = c.Who }).ToList(); s.Orig = from; s.Made[k1] = one; s.Made[k2] = two; s.Cues = one; s.SubName = k1; SubMenu(); CueRows();
    AiRun("translate", "번역", (c, p) => Ai.Translate(from, to, c, (i, t) => Ui(() => { dirty = true; one[i].Text = t; two[i].Text = t + "\n" + from[i].Text; if (S == s && (s.Cues == one || s.Cues == two)) { var cue = s.Cues[i]; foreach (ListBoxItem x in G<ListBox>("cueList").Items) if (x.Tag == cue) { x.Content = ((ListBoxItem)CueRow(cue)).Content; break; } } }), p), bad => { if (S == s) CueRows(); });
  }
  void Speakers() {
    if (aiCancel != null) { AiRun("who", "", null, null); return; } var s = S; var cues = NeedCues().ToList(); if (s.M.Audio.Count == 0) throw new CutError("소리가 없는 파일입니다."); if (!Ai.HasVoice) { AskAi(0); return; } int n = (int)U.D(TagOf(Cb("people"))); var got = new int[cues.Count]; for (int i = 0; i < got.Length; i++) got[i] = -1;
    AiRun("who", "화자 구분", (c, p) => Ai.Speakers(s.M, cues, n, c, (i, w) => got[i] = w, p), bad => { if (bad != null) return; dirty = true; foreach (var l in s.Made.Values.Concat(new[] { cues, s.Cues })) if (l.Count == got.Length) for (int i = 0; i < got.Length; i++) l[i].Who = got[i]; if (S == s) CueRows(); int k = got.Where(x => x >= 0).Distinct().Count(); Say(k == 0 ? "말소리를 찾지 못했습니다." : k + "명의 목소리를 나눴습니다. 이름을 누르면 그 사람의 대사가 모두 골라집니다."); });
  }
  public void PickVoice(int who) { var l = G<ListBox>("cueList"); l.UnselectAll(); foreach (ListBoxItem i in l.Items) if (((Cue)i.Tag).Who == who) l.SelectedItems.Add(i); }
  void CueFix() {
    var c = CueSel().FirstOrDefault(); if (c == null) return; var p = Sheet("대사 고치기"); p.Children.Add(Para(U.Clock(c.A, true) + " – " + U.Clock(c.B, true), true)); var t = new TextBox { Text = c.Text, AcceptsReturn = true, TextWrapping = TextWrapping.Wrap, Height = 130, Padding = new Thickness(8), VerticalContentAlignment = VerticalAlignment.Top, VerticalScrollBarVisibility = ScrollBarVisibility.Auto }; if (root.FindName("fixText") != null) root.UnregisterName("fixText"); root.RegisterName("fixText", t); p.Children.Add(t);
    p.Children.Add(Wide("고쳐 쓰기", "fixDo", () => { var s = t.Text.Replace("\r", "").Trim(); if (s.Length == 0) throw new CutError("대사를 적어 주세요."); c.Text = s; dirty = true; CloseSheet(); var l = G<ListBox>("cueList"); foreach (ListBoxItem i in l.Items) if (i.Tag == c) { i.Content = ((ListBoxItem)CueRow(c)).Content; break; } CueMarks(); Say("대사를 고쳤습니다. 저장하는 영상의 자막에도 들어갑니다."); })); t.Focus(); t.CaretIndex = t.Text.Length;
  }
  void CueSave() { if (S == null || S.Cues == null) return; var d = new Microsoft.Win32.SaveFileDialog { Filter = "자막|*.srt|글|*.txt", FileName = Path.GetFileNameWithoutExtension(S.M.Path) + (S.SubName.Length > 1 && S.SubName[0] == '*' ? "." + S.SubName.Substring(1).Replace(" ", "") : ""), InitialDirectory = Path.GetDirectoryName(S.M.Path) }; if (d.ShowDialog(this) == true) { WriteCues(d.FileName); Say(Path.GetFileName(d.FileName) + " 저장을 마쳤습니다."); } }
  public void WriteCues(string f) { if (f.EndsWith(".txt", StringComparison.OrdinalIgnoreCase)) File.WriteAllText(f, string.Join("\r\n", S.Cues.Select(c => U.Clock(c.A, false) + "  " + (c.Who >= 0 ? "화자 " + (c.Who + 1) + ": " : "") + c.Text.Replace("\n", " / ")).ToArray()) + "\r\n", new UTF8Encoding(true)); else SubFile.Write(f, S.Cues); }
  void ReadAll() {
    if (aiCancel != null) { AiRun("digest", "", null, null); return; } var s = S; var cues = NeedCues().ToList(); if (!Ai.HasLm) { AskAi(2); return; } s.Dig = new Digest(); DigestRows(); var to = TagOf(Cb("lang2")); AiRun("digest", "정리 작업", (c, p) => Ai.Read(cues, s.M.Duration, to, c, d => Ui(() => { s.Dig = d; if (S == s) DigestRows(); }), p), bad => { if (S == s) DigestRows(); });
  }
  void DigestSave() { if (S == null || S.Dig == null) return; var d = new Microsoft.Win32.SaveFileDialog { Filter = "글|*.txt", FileName = Path.GetFileNameWithoutExtension(S.M.Path) + "_정리.txt", InitialDirectory = Path.GetDirectoryName(S.M.Path) }; if (d.ShowDialog(this) == true) { File.WriteAllText(d.FileName, Ai.Text(S.Dig), new UTF8Encoding(true)); Say(Path.GetFileName(d.FileName) + " 저장을 마쳤습니다."); } }
  TextBlock Para(string s, bool dim) { return new TextBlock { Text = s, TextWrapping = TextWrapping.Wrap, LineHeight = 21, Foreground = (Brush)root.FindResource(dim ? "Dim" : "Fg"), Margin = new Thickness(0, 0, 0, 6) }; }
  FrameworkElement TimeRow(double t, string s) { var g = new Grid { Background = Brushes.Transparent, Cursor = Cursors.Hand, Margin = new Thickness(0, 4, 0, 4), ToolTip = "이 장면으로 가기" }; g.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(62) }); g.ColumnDefinitions.Add(new ColumnDefinition()); g.Children.Add(new TextBlock { Text = U.Clock(t, false), Foreground = (Brush)root.FindResource("Hot"), FontSize = 12, VerticalAlignment = VerticalAlignment.Top, Margin = new Thickness(0, 2, 0, 0) }); var x = new TextBlock { Text = s, TextWrapping = TextWrapping.Wrap, LineHeight = 20 }; Grid.SetColumn(x, 1); g.Children.Add(x); g.MouseLeftButtonUp += (o, e) => Goto(t); return g; }
  Button Wide(string s, string name, Action a) { var b = new Button { Content = s, Margin = new Thickness(0, 6, 0, 0) }; if (root.FindName(name) != null) root.UnregisterName(name); root.RegisterName(name, b); b.Click += (o, e) => Try(a); return b; }
  void DigestRows() {
    var p = G<StackPanel>("digBox"); p.Children.Clear(); var d = S == null ? null : S.Dig; Bt("digOut").IsEnabled = d != null && d.Chapters.Count > 0; if (d == null) return; Action<string> head = s => p.Children.Add(new TextBlock { Text = s, Style = (Style)root.FindResource("H") });
    if (d.Title.Length > 0) p.Children.Add(new TextBlock { Text = d.Title, FontSize = 16, FontWeight = FontWeights.Bold, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 4, 0, 8) }); if (d.Summary.Length > 0) p.Children.Add(Para(d.Summary, false)); foreach (var s in d.Points) p.Children.Add(Para("·  " + s, true));
    if (d.Chapters.Count > 0) { head("챕터"); foreach (var c in d.Chapters) p.Children.Add(TimeRow(c.Start, c.Title)); p.Children.Add(Wide("이 챕터로 나누기", "digSplit", DigestSplit)); }
    if (d.High.Count > 0) { head("명장면"); foreach (var c in d.High) p.Children.Add(TimeRow(c.Start, c.Title)); p.Children.Add(Wide("명장면만 남기기  (" + U.Clock(d.High.Sum(h => h.End - h.Start), false) + ")", "digKeep", DigestKeep)); }
    if (d.Quizzes.Count > 0) { head("퀴즈"); int i = 1; foreach (var z in d.Quizzes) { var q = z; p.Children.Add(Para(i++ + ". " + q.Q, false)); var u = new StackPanel { Margin = new Thickness(14, 0, 0, 10) }; for (int k = 0; k < 4; k++) { int n = k; var t = new TextBlock { Text = "①②③④"[k] + "  " + q.Choice[k], TextWrapping = TextWrapping.Wrap, Cursor = Cursors.Hand, Padding = new Thickness(0, 3, 0, 3), Background = Brushes.Transparent }; t.MouseLeftButtonUp += (o, e) => { for (int v = 0; v < 4; v++) ((TextBlock)u.Children[v]).Foreground = v == q.Answer ? Voices[2] : v == n ? Voices[5] : (Brush)root.FindResource("Dim"); if (!q.Open) { q.Open = true; u.Children.Add(TimeRow(q.T, "답이 나오는 장면")); } }; u.Children.Add(t); } if (q.Open) { ((TextBlock)u.Children[q.Answer]).Foreground = Voices[2]; u.Children.Add(TimeRow(q.T, "답이 나오는 장면")); } p.Children.Add(u); } }
  }
  void DigestSplit() {
    var r = new List<Seg>(); double least = S.M.Frame * 2; foreach (var s in Segs) { if (s.Src != cur) { r.Add(s); continue; } foreach (var c in S.Dig.Chapters) { double a = Math.Max(s.A, c.Start), b = Math.Min(s.B, c.End); if (b - a >= least) { var g = s.Part(a, b); g.Name = c.Title; r.Add(g); } } }
    Snapshot(); Segs = r; tl.Active = null; Ck("chap").IsChecked = true; Refresh(); Say("챕터 " + S.Dig.Chapters.Count + "개로 나눴습니다. 하나로 이으면 챕터가 들어가고, 따로 저장하면 챕터마다 파일이 됩니다.");
  }
  void DigestKeep() { Snapshot(); KeepRanges(cur, S.Dig.High.Select(h => new[] { h.Start, h.End }).ToList(), true); foreach (var h in S.Dig.High) { var g = Segs.FirstOrDefault(s => s.Src == cur && Math.Abs(s.A - h.Start) < 0.01); if (g != null) g.Name = h.Title.Length > 40 ? h.Title.Substring(0, 40) : h.Title; } Refresh(); Say("명장면 " + S.Dig.High.Count + "곳만 남겼습니다. ‘결과 보기’로 확인하세요."); }
  void Remember(Dictionary<string, object> j) {   // 작업 파일에 든 받아쓴 대사와 번역
    int i = 0; foreach (var o in U.Arr(U.Get(j, "made"))) { if (i >= Src.Count) break; var s = Src[i++]; foreach (var k in U.Obj(o)) s.Made[k.Key] = U.Arr(k.Value).Select(x => U.Arr(x).ToArray()).Where(x => x.Length > 3).Select(x => { var w = x.Length > 4 ? U.Arr(x[4]).Select(y => U.Arr(y).ToArray()).ToList() : new List<object[]>(); return new Cue { A = U.D(x[0]), B = U.D(x[1]), Who = (int)U.L(x[2]), Text = U.S(x[3]), Words = w.Count == 0 ? null : w.Select(y => new[] { U.D(y[0]), U.D(y[1]) }).ToList(), WordText = w.Count == 0 ? null : w.Select(y => U.S(y[2])).ToList() }; }).ToList(); }
    i = 0; foreach (var o in U.Arr(U.Get(j, "use"))) { if (i >= Src.Count) break; var s = Src[i++]; var n = U.S(o); if (n.Length > 0 && s.Made.ContainsKey(n)) { s.Cues = s.Made[n]; s.SubName = n; if (n != "*" && s.Made.ContainsKey("*")) s.Orig = s.Made["*"]; } }
  }

  // ------------------------------------------------------------ 덮는 판: AI 준비, 휴대폰으로 보내기
  StackPanel Sheet(string title) { CloseSheet(); Tb("sheetTitle").Text = title; var p = G<StackPanel>("sheetBox"); p.Children.Clear(); G<FrameworkElement>("sheet").Visibility = Visibility.Visible; return p; }
  Cancel prep; void CloseSheet() { if (share != null) { share.Dispose(); share = null; } if (prep != null) prep.Fire(); G<FrameworkElement>("sheet").Visibility = Visibility.Collapsed; }
  void AskAi(int want) {
    var p = Sheet("AI 준비"); p.Children.Add(Para("쓸 기능을 한 번만 받아 두면 됩니다. 그다음부터는 인터넷 없이 이 PC 안에서만 돌고, 영상과 대사는 밖으로 나가지 않습니다.", true));
    bool h = Ai.HasAsr && Ai.HasVoice, tr = Ai.HasMt, t = Ai.HasLm; var a = new CheckBox { Content = "말소리 받아쓰기, 화자 구분", IsChecked = want == 0 && !h, IsEnabled = !h }; var v2 = new CheckBox { Content = "자막 번역", IsChecked = want == 1 && !tr, IsEnabled = !tr }; var b = new CheckBox { Content = "요약, 챕터, 명장면, 퀴즈", IsChecked = want == 2 && !t, IsEnabled = !t }; p.Children.Add(a); p.Children.Add(v2); p.Children.Add(b); var size = Para("", true); size.Margin = new Thickness(0, 10, 0, 10); p.Children.Add(size); var bar = new ProgressBar { Maximum = 1, Margin = new Thickness(0, 0, 0, 12), Visibility = Visibility.Collapsed }; p.Children.Add(bar); Button go = null;
    Action count = () => { bool x = a.IsChecked == true, z = v2.IsChecked == true, y = b.IsChecked == true; size.Text = x || y || z ? "내려받을 크기  " + U.Size(Ai.Need(x, z, y)) : ""; if (go != null) go.IsEnabled = x || y || z; }; v2.Click += (s, e) => count(); a.Click += (s, e) => count(); b.Click += (s, e) => count();
    go = Wide("내려받기", "aiGo", () => { if (prep != null) { prep.Fire(); return; } bool x = a.IsChecked == true, z = v2.IsChecked == true, y = b.IsChecked == true; var c = prep = new Cancel(); a.IsEnabled = v2.IsEnabled = b.IsEnabled = false; go.Content = "멈추기"; bar.Visibility = Visibility.Visible; int last = -1; ThreadPool.QueueUserWorkItem(_ => { string bad = null; try { Ai.Prepare(x, z, y, c, (v, m) => { int n = (int)(v * 1000); if (n == last) return; last = n; Ui(() => { bar.Value = v; size.Text = m + "  " + (int)(v * 100) + "%"; }); }); } catch (OperationCanceledException) { bad = "멈췄습니다. 다시 누르면 이어서 받습니다."; } catch (Exception e) { bad = e.Message; } Ui(() => { prep = null; go.Content = "내려받기"; if (bad == null) { CloseSheet(); Say("AI 준비를 마쳤습니다. 이제 단추를 다시 누르세요."); } else { size.Text = bad; a.IsEnabled = !(Ai.HasAsr && Ai.HasVoice); v2.IsEnabled = !Ai.HasMt; b.IsEnabled = !Ai.HasLm; Say(bad); } }); }); }); p.Children.Add(go); count();
  }
  public string Phone(string file, System.Net.IPAddress ip) {
    ip = ip ?? Share.Lan(); if (ip == null) throw new CutError("이 PC가 공유기에 연결되어 있을 때 보낼 수 있습니다."); if (!File.Exists(file)) throw new CutError("저장한 파일이 그 자리에 없습니다."); var p = Sheet("휴대폰으로 보내기"); share = new Share(file, ip); var q = Qr.Make(share.Url); int n = q.GetLength(0); var d = new StreamGeometry { FillRule = FillRule.Nonzero }; using (var g = d.Open()) for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) if (q[y, x]) { g.BeginFigure(new Point(x + 4, y + 4), true, true); g.PolyLineTo(new[] { new Point(x + 5, y + 4), new Point(x + 5, y + 5), new Point(x + 4, y + 5) }, false, false); } d.Freeze();
    var c = new Canvas { Width = n + 8, Height = n + 8, Background = Brushes.White }; c.Children.Add(new System.Windows.Shapes.Path { Data = d, Fill = Brushes.Black, SnapsToDevicePixels = false }); RenderOptions.SetEdgeMode(c, EdgeMode.Aliased); double z = Math.Floor(280.0 / (n + 8)) * (n + 8); p.Children.Add(new Viewbox { Child = c, Width = z, Height = z, Margin = new Thickness(0, 4, 0, 16) });
    p.Children.Add(new TextBlock { Text = Path.GetFileName(file), FontWeight = FontWeights.Bold, TextWrapping = TextWrapping.Wrap, TextAlignment = TextAlignment.Center, Margin = new Thickness(0, 0, 0, 8) }); var note = Para("같은 와이파이에 있는 휴대폰 카메라로 찍으세요. 윈도우가 연결을 물으면 ‘허용’을 누르세요. 이 판을 닫으면 연결도 닫힙니다.", true); note.TextAlignment = TextAlignment.Center; p.Children.Add(note); share.Note = s => Ui(() => note.Text = s); return share.Url;
  }

  // ------------------------------------------------------------ 자동 찾기
  void SilText() { Tb("silDbT").Text = (int)G<Slider>("silDb").Value + " dB"; Tb("silMinT").Text = G<Slider>("silMin").Value.ToString("0.0") + "초"; Tb("silPadT").Text = G<Slider>("silPad").Value.ToString("0.00") + "초"; }
  List<double[]> Sil() { if (S == null || S.W == null) return new List<double[]>(); lock (S.W) return Analyze.Silence(S.W, G<Slider>("silDb").Value, G<Slider>("silMin").Value, G<Slider>("silPad").Value, S.M.Duration).Where(x => Segs.Any(s => s.Src == cur && s.A < x[1] && s.B > x[0])).ToList(); }
  void Quiet() { if (!IsLoaded) return; SilText(); if (Rb("tab2").IsChecked != true) return; var r = Sil(); tl.Ghost = r; Tb("silInfo").Text = S == null ? "" : S.M.Audio.Count == 0 ? "소리가 없는 파일입니다." : r.Count == 0 ? "이 기준으로는 찾은 곳이 없습니다." : r.Count + "곳, 모두 " + U.Clock(r.Sum(x => x[1] - x[0]), true) + ". 시간 막대에 붉게 보입니다."; Bt("silDo").IsEnabled = Bt("fastDo").IsEnabled = r.Count > 0; tl.InvalidateVisual(); }
  void SilenceCut() { Remove(Sil(), "말 없는 곳"); Quiet(); }
  void FillerCut() { Remove(Analyze.Fillers(S.Cues), "군말"); }
  void Highlights() { if (S == null) return; int n = (int)U.D(Tx("hiN").Text); double len = U.D(Tx("hiLen").Text); if (n < 1 || n > 100 || len < 1) throw new CutError("개수는 1~100, 길이는 1초부터 적어 주세요."); List<double[]> r; lock (S.W) r = Analyze.Loud(S.W, n, len, S.M.Duration); if (r.Count == 0) throw new CutError("소리를 다 읽은 뒤 다시 눌러 주세요."); Snapshot(); KeepRanges(cur, r, true); Refresh(); Say("소리가 커지는 " + r.Count + "곳만 남겼습니다. ‘결과 보기’로 확인하세요."); }
  void SceneText() { var m = S == null ? new List<Mark>() : S.Marks; int b = m.Count(x => x.Black); Bt("scPrev").IsEnabled = Bt("scNext").IsEnabled = m.Count > 0; Bt("scCut").IsEnabled = b > 0; if (sceneCancel == null) Tb("scInfo").Text = m.Count == 0 ? "" : "장면 전환 " + (m.Count - b) + "곳, 검은 화면 " + b + "곳. 구간 끝을 끌면 이 자리에 붙습니다."; }
  void FindScenes() {
    if (sceneCancel != null) { sceneCancel.Fire(); return; } var s = S; if (s == null || s.M.Video == null) return; var c = sceneCancel = new Cancel(); Bt("scDo").Content = "멈추기"; int n = 0;
    ThreadPool.QueueUserWorkItem(_ => { List<Mark> r = null; string bad = ""; try { r = Analyze.Scenes(s.M, c, p => { if (++n % 60 == 0) Ui(() => Tb("scInfo").Text = "화면을 살펴보는 중  " + (int)(Math.Min(1, p) * 100) + "%"); }); } catch (OperationCanceledException) { } catch (Exception e) { bad = e.Message; } Ui(() => { sceneCancel = null; Bt("scDo").Content = "찾기"; if (r != null) { s.Marks = r; if (S == s) tl.Marks = r; } SceneText(); if (r != null && r.Count == 0) Tb("scInfo").Text = "장면 전환이나 검은 화면이 없습니다."; if (bad != "") Say(bad); tl.InvalidateVisual(); }); });
  }
  void Jump(int d) { if (S == null) return; var m = d > 0 ? S.Marks.FirstOrDefault(x => x.T > pos + 0.03) : S.Marks.LastOrDefault(x => x.T < pos - 0.03); if (m != null) Goto(m.T); }
  void BlackCut() { Remove(S.Marks.Where(x => x.Black).Select(x => new[] { x.T, x.End }).ToList(), "검은 화면"); }

  // ------------------------------------------------------------ 저장
  bool autoAud;   // 소리 파일뿐이라 저절로 ‘소리만’이 된 상태. 영상이 들어오면 되돌린다
  void Modes() {
    if (!IsLoaded || filling) return; bool enc = Rb("mEnc").IsChecked == true, aud = Rb("mAud").IsChecked == true, vid = Segs.Count == 0 ? S == null || S.M.Video != null : Segs.Any(s => Src[s.Src].M.Video != null); if (!vid && !aud) { autoAud = true; Rb("mAud").IsChecked = true; return; } if (vid && aud && autoAud) { autoAud = false; Rb("mSmart").IsChecked = true; return; } if (!aud) autoAud = false;
    var need = Needs(); if ((TagOf(Cb("subs")) == "burn" || need != "") && !enc && !aud) { enc = true; filling = true; Rb("mEnc").IsChecked = true; filling = false; }
    G<FrameworkElement>("encBox").Visibility = enc ? Visibility.Visible : Visibility.Collapsed; var mb = TagOf(Cb("quality")) == "0"; Tx("mb").IsEnabled = mb; Tb("mbL").Opacity = Tx("mb").Opacity = mb ? 1 : 0.4; Ck("chap").Visibility = Rb("oneFile").IsChecked == true && Segs.Count > 1 ? Visibility.Visible : Visibility.Collapsed; G<FrameworkElement>("subBox").Visibility = aud ? Visibility.Collapsed : Visibility.Visible;
    Tb("modeInfo").Text = aud ? "영상 없이 소리만 저장합니다." : TagOf(Cb("ext")) == "gif" || TagOf(Cb("ext")) == "webp" ? "소리 없이 되풀이되는 그림으로 저장합니다. 1분까지 만들 수 있습니다." : enc && need != "" ? "꾸미기의 ‘" + need + "’ 때문에 화면을 모두 새로 만듭니다." : enc ? (TagOf(Cb("height")).Length == 5 ? "AI가 한 장씩 다시 그립니다. 그래픽카드를 오래 씁니다." : "코덱, 크기, 배속, 방향을 바꿔 새로 만듭니다.") : "원본 화질 그대로 고른 프레임에서 정확히 자릅니다. 자른 자리의 몇 프레임과 규격이 다른 파일만 다시 만듭니다.";
    filling = true; Fill(Cb("ext"), aud ? new[] { "mp3|MP3", "m4a|M4A", "flac|FLAC", "wav|WAV" } : new[] { "mp4|MP4", "mkv|MKV", "mov|MOV", "gif|GIF", "webp|WebP" }, S != null && !aud && (S.M.Path.EndsWith(".mkv", StringComparison.OrdinalIgnoreCase) || S.M.Path.EndsWith(".webm", StringComparison.OrdinalIgnoreCase)) ? "mkv" : aud && S != null && S.M.Audio.Count > 0 ? (S.M.Audio[0].Codec == "mp3" ? "mp3" : S.M.Audio[0].Codec == "flac" ? "flac" : S.M.Audio[0].Codec.StartsWith("pcm_") ? "wav" : S.M.Video == null ? "m4a" : null) : null);
    Fill(Cb("audio"), aud ? new[] { "auto|첫 번째 소리" } : new[] { "all|모든 소리 유지", "one|첫 번째 소리만", "aac|AAC로 바꾸기", "none|소리 빼기" }, null); G<FrameworkElement>("audioFx").IsEnabled = TagOf(Cb("audio")) != "none"; filling = false;
    Vis("subLook", TagOf(Cb("subs")) == "burn"); int n = Rb("eachFile").IsChecked == true ? Segs.Count : 1; Bt("save").Content = Bt("go").Content = Segs.Count == 0 ? "저장하기" : mode == 1 && n == 1 ? (Segs.Count < 2 ? "영상을 더 넣으세요" : Segs.Count + "개 합쳐서 저장하기") : mode == 2 ? (n > 1 ? n + "개로 나눠서 저장하기" : "먼저 ‘나누기’를 누르세요") : n > 1 ? n + "개로 저장하기" : "잘라서 저장하기"; Bt("go").IsEnabled = Segs.Count > (mode == 0 ? 0 : 1); if (mode > 0 && Segs.Count == 1) Bt("save").Content = "저장하기"; if (aud && vid && Bt("go").IsEnabled) Bt("go").Content = Bt("save").Content = Bt("save").Content + " (소리만)"; JoinText();
  }
  void Fill(ComboBox c, string[] v, string def) { var key = string.Join(",", v); if ((string)c.Tag == key) return; c.Tag = key; c.Items.Clear(); int k = 0, i = 0; foreach (var s in v) { var p = s.Split('|'); c.Items.Add(new ComboBoxItem { Tag = p[0], Content = p[1] }); if (p[0] == def) k = i; i++; } c.SelectedIndex = k; }
  void PickFolder() { using (var d = new System.Windows.Forms.FolderBrowserDialog { SelectedPath = Tx("folder").Text, Description = "저장할 폴더" }) if (d.ShowDialog() == System.Windows.Forms.DialogResult.OK) Tx("folder").Text = d.SelectedPath; }
  public Options Read() {
    var o = new Options(); bool enc = Rb("mEnc").IsChecked == true, aud = Rb("mAud").IsChecked == true; o.Mode = aud ? "audio" : enc ? "encode" : "smart"; var a = TagOf(Cb("audio")); o.AllAudio = a != "one"; o.Loudness = Ck("loud").IsChecked == true; o.Denoise = Ck("noise").IsChecked == true; o.Fade = Ck("fade").IsChecked == true;
    if (aud) { var x = TagOf(Cb("ext")); o.AudioFormat = x == "m4a" ? "auto" : x; o.AudioKbps = 256; } else { o.AudioFormat = a == "aac" || a == "none" ? a : "auto"; o.AudioKbps = 224; } var sb = TagOf(Cb("subs")); o.KeepSubs = sb == "keep"; o.BurnSubs = sb == "burn"; o.SegChapters = Ck("chap").IsChecked == true;
    if (enc) { o.Codec = TagOf(Cb("codec")); o.Engine = TagOf(Cb("engine")); int q = (int)U.D(TagOf(Cb("quality"))); if (q == 0) { o.TargetMB = U.D(Tx("mb").Text); if (o.TargetMB <= 0) throw new CutError("목표 용량을 적어 주세요."); } else o.Quality = q; var h = TagOf(Cb("height")); if (h.StartsWith("fast") || h.StartsWith("real")) { o.Upscale = h.Substring(0, 4); o.UpscaleX = h[4] - '0'; } else o.Height = (int)U.D(h);
      o.Fps = U.D(TagOf(Cb("fps"))); o.Speed = U.D(Tx("speed").Text); if (o.Speed < 0.1 || o.Speed > 100) throw new CutError("배속은 0.1에서 100 사이로 적어 주세요."); o.Rotate = (int)U.D(TagOf(Cb("rotate"))); o.Flip = Ck("flip").IsChecked == true; } ReadLook(o); return o;
  }
  void Save() {
    if (Segs.Count == 0) return; var o = Read(); var dir = Tx("folder").Text.Trim(); if (!Path.IsPathRooted(dir)) throw new CutError("저장할 폴더를 고르세요."); var name = string.Join("_", Tx("fname").Text.Trim().Split(Path.GetInvalidFileNameChars())); if (name.Length == 0) throw new CutError("파일 이름을 적어 주세요."); var ext = "." + TagOf(Cb("ext"));
    SavePref(); var copy = Segs.Select(s => s.Part(s.A, s.B)).ToList(); bool each = Rb("eachFile").IsChecked == true && copy.Count > 1; int i = 1, w = Math.Max(2, copy.Count.ToString().Length); bool many = each && copy.Select(s => s.Src).Distinct().Count() > 1; var own = name.EndsWith(tail[mode]) ? tail[mode] : "_" + name; int was = -1;
    if (each) foreach (var s in copy) { if (many && s.Src != was) { was = s.Src; i = 1; } Enqueue(new List<Seg> { s }, o, Path.Combine(dir, (many ? Path.GetFileNameWithoutExtension(Src[s.Src].M.Path) + own : name) + "_" + (i++).ToString().PadLeft(w, '0') + (s.Name.Length > 0 ? "_" + string.Join("_", s.Name.Split(Path.GetInvalidFileNameChars())) : "") + ext)); } else Enqueue(copy, o, Path.Combine(dir, name + ext)); dirty = false; JobRows();
    if (worker == null || !worker.IsAlive) { worker = new Thread(Work) { IsBackground = true }; worker.Start(); }
  }
  void Enqueue(List<Seg> s, Options o, string path) { var c = new Options(); foreach (var f in typeof(Options).GetFields()) f.SetValue(c, f.GetValue(o)); lock (queue) queue.Add(new Job { Name = Path.GetFileName(path), Out = path, Segs = s, Fx = Fxs.Select(x => x.Copy()).ToList(), O = c, Src = Src.ToList(), Limit = mode == 2 ? splitLimit : 0, Date = Ck("keepDate").IsChecked == true }); }
  void Work() {
    while (true) { Job j; lock (queue) j = queue.FirstOrDefault(x => x.Res == null && x.Error == null); if (j == null) { Ui(() => { if (worker != null && !queue.Any(x => x.Res == null && x.Error == null)) worker = null; }); return; }
      try { j.R = new Renderer { Sources = j.Src.Select(x => x.M).ToList(), Cues = j.Src.Select(x => x.Cues == null ? null : x.Cues.ToList()).ToList(), O = j.O, Fx = j.Fx, Progress = (p, s) => { j.P = p; j.State = s; Ui(() => JobText(j)); } }; j.Res = j.R.Run(j.Segs, U.Free(j.Out)); if (j.Limit > 0 && new FileInfo(j.Res.Path).Length > j.Limit) j.Res.Note = (j.Res.Note.Length > 0 ? j.Res.Note + " · " : "") + "정한 용량을 넘었습니다. 숫자를 줄여 다시 나누세요"; if (j.Date) try { var from = j.Src[j.Segs[0].Src].M.Path; File.SetCreationTimeUtc(j.Res.Path, File.GetCreationTimeUtc(from)); File.SetLastWriteTimeUtc(j.Res.Path, File.GetLastWriteTimeUtc(from)); } catch (IOException) { } j.Name = Path.GetFileName(j.Res.Path); } catch (OperationCanceledException) { j.Error = "취소했습니다"; } catch (Exception e) { j.Error = e is CutError ? e.Message : "저장하지 못했습니다: " + e.Message; } var d = j; Ui(() => { JobText(d); Say(d.Error ?? d.Name + " 저장을 마쳤습니다."); }); }
  }
  void JobRows() {
    var l = G<ListBox>("jobs"); while (l.Items.Count < queue.Count) { var j = queue[l.Items.Count]; var g = new Grid { Margin = new Thickness(10, 7, 6, 8), Background = Brushes.Transparent }; g.ColumnDefinitions.Add(new ColumnDefinition()); g.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto }); g.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
      var p = new StackPanel(); p.Children.Add(new TextBlock { Text = j.Name, TextTrimming = TextTrimming.CharacterEllipsis }); p.Children.Add(j.Text = new TextBlock { Foreground = (Brush)root.FindResource("Dim"), FontSize = 12, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 3, 6, 0) }); p.Children.Add(j.Bar = new ProgressBar { Maximum = 1, Margin = new Thickness(0, 6, 8, 0) }); j.Send = new Button { Content = "\uE8EA", Style = (Style)root.FindResource("Icon"), ToolTip = "휴대폰으로 보내기", Visibility = Visibility.Collapsed }; j.Send.Click += (s, e) => Try(() => Phone(j.Res.Path, null)); j.Open = new Button { Content = "\uE838", Style = (Style)root.FindResource("Icon"), ToolTip = "폴더에서 보기", Visibility = Visibility.Collapsed }; j.Act = new Button { Content = "\uE711", Style = (Style)root.FindResource("Icon"), ToolTip = "취소" };
      j.Open.Click += (s, e) => Process.Start("explorer.exe", "/select,\"" + j.Res.Path + "\""); j.Act.Click += (s, e) => { if (j.Res != null) { var exe = Path.Combine(Tool.Root, "HongrangiPlayer.exe"); if (File.Exists(exe)) Process.Start(exe, "\"" + j.Res.Path + "\""); } else if (j.R != null) j.R.Cancel.Fire(); else { j.Error = "취소했습니다"; JobText(j); } }; g.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto }); Grid.SetColumn(j.Send, 1); Grid.SetColumn(j.Open, 2); Grid.SetColumn(j.Act, 3); g.Children.Add(j.Send); g.Children.Add(p); g.Children.Add(j.Open); g.Children.Add(j.Act); var it = new ListBoxItem { Content = g, Focusable = false }; l.Items.Add(it); JobText(j); l.ScrollIntoView(it); }
  }
  void JobText(Job j) {
    if (j.Text == null) return; bool end = j.Res != null || j.Error != null; j.Bar.Value = j.P; j.Bar.Visibility = end ? Visibility.Collapsed : Visibility.Visible; if (j.Error != null) { j.Text.Text = j.Error; j.Text.Foreground = new SolidColorBrush(Color.FromRgb(255, 137, 117)); j.Act.Visibility = Visibility.Collapsed; return; } if (j.Res == null) { j.Text.Text = j.State + (j.P > 0 ? "  " + (int)(j.P * 100) + "%" : ""); return; }
    var r = j.Res; var t = U.Clock(r.Duration, false) + "  ·  " + U.Size(new FileInfo(r.Path).Length) + "  ·  " + r.Seconds.ToString("0.0") + "초 걸림"; if (j.O.Mode == "smart" && r.Frames > 0 && r.Copied > 0) t += "\n원본 그대로 " + (r.Copied * 100.0 / r.Frames).ToString("0.#") + "%, 다시 만든 프레임 " + (r.Frames - r.Copied) + "장"; if (r.Note.Length > 0) t += "\n" + r.Note; j.Text.Text = t; j.Open.Visibility = j.Send.Visibility = Visibility.Visible; j.Act.Content = "\uE768"; j.Act.ToolTip = "틀음으로 재생";
  }

  // ------------------------------------------------------------ 작업 파일, 키, 닫기
  void Store() { if (Src.Count == 0) return; var d = new Microsoft.Win32.SaveFileDialog { Filter = "틀음 자르기 작업|*.teureumcut", FileName = Path.GetFileNameWithoutExtension(Src[0].M.Path) + ".teureumcut", InitialDirectory = Path.GetDirectoryName(Src[0].M.Path) }; if (d.ShowDialog(this) == true) { WriteWork(d.FileName); Say("작업을 저장했습니다."); } }
  bool dirty;
  public void WriteWork(string f) { dirty = false; File.WriteAllText(f, U.ToJson(new Dictionary<string, object> { { "version", 1 }, { "mode", mode }, { "files", Src.Select(s => s.M.Path).ToArray() }, { "subs", Src.Select(s => s.SubName.Length > 0 && s.SubName[0] != '#' && s.SubName[0] != '*' ? s.SubName : "").ToArray() }, { "made", Src.Select(s => s.Made.ToDictionary(k => k.Key, k => (object)k.Value.Select(c => new object[] { c.A, c.B, c.Who, c.Text, c.Words == null ? new object[0] : c.Words.Select((w, i) => (object)new object[] { w[0], w[1], c.WordText[i] }).ToArray() }).ToArray())).ToArray() }, { "use", Src.Select(s => s.SubName).ToArray() }, { "segs", SegJson() }, { "fx", FxJson() }, { "look", Take(keep) }, { "music", music } }), new UTF8Encoding(false)); }
  void OpenWork() { var d = new Microsoft.Win32.OpenFileDialog { Filter = "틀음 자르기 작업|*.teureumcut" }; if (d.ShowDialog(this) == true) ReadWork(d.FileName); }
  // 작업 파일은 남에게 받은 것일 수 있다. 적힌 자리가 이 PC의 드라이브이거나 작업 파일과 같은 공유 폴더일 때만 만진다.
  static string ShareOf(string p) { var x = p.Replace('/', '\\'); if (!x.StartsWith(@"\\")) return ""; var q = x.Substring(2).Split('\\'); return q.Length < 3 || q[0].Length == 0 || q[0] == "?" || q[0] == "." ? "" : q[0] + "\\" + q[1]; }
  public static bool Safe(string p, string work) { if (p.Length > 2 && char.IsLetter(p[0]) && p[0] < 128 && p[1] == ':' && (p[2] == '\\' || p[2] == '/')) return true; var s = ShareOf(p); return s.Length > 0 && s.Equals(ShareOf(work), StringComparison.OrdinalIgnoreCase); }
  public void ReadWork(string f) { Dictionary<string, object> j; try { j = U.Obj(U.Json(File.ReadAllText(f, Encoding.UTF8))); if (U.Get(j, "files") == null || U.Get(j, "segs") == null) throw new CutError(""); } catch (Exception) { Say("작업 파일을 읽지 못했습니다."); return; } var files = U.Arr(U.Get(j, "files")).Select(x => U.S(x)).ToArray(); var subs = U.Arr(U.Get(j, "subs")).Select(x => U.S(x)).ToArray(); if (files.Length == 0) throw new CutError("작업 파일을 읽지 못했습니다."); if (files.Concat(subs.Where(x => x.Length > 0)).Any(x => !Safe(x, f))) { Say("다른 컴퓨터를 가리키는 작업 파일이라 열지 않았습니다."); return; } var miss = files.FirstOrDefault(x => !File.Exists(x)); if (miss != null) { Say("원본 파일을 찾을 수 없습니다: " + miss); return; }
    Src.Clear(); Segs.Clear(); undo.Clear(); redo.Clear(); cur = -1; LookClear(); tl.M = null; tl.Forget(); AddFiles(files, () => { if (Src.Count != files.Length) { Say("읽지 못한 원본이 있어 구간을 되살리지 않았습니다. 작업 파일은 그대로 있습니다."); return; } for (int i = 0; i < subs.Length && i < Src.Count; i++) if (subs[i].Length > 0 && File.Exists(subs[i])) { Src[i].Cues = SubFile.Read(subs[i]); Src[i].SubName = subs[i]; if (!Src[i].SubChoices.Contains(subs[i])) Src[i].SubChoices.Add(subs[i]); } Remember(j); undo.Clear(); Mode(Math.Max(0, Math.Min(2, (int)U.L(U.Get(j, "mode"))))); SegRead(U.Arr(U.Get(j, "segs"))); Put(U.Obj(U.Get(j, "look")), keep); shapeWas = 0; Reshape(); FxRead(U.Arr(U.Get(j, "fx")), f); var mu = U.S(U.Get(j, "music")); music = mu.Length > 0 && Safe(mu, f) && File.Exists(mu) ? mu : ""; LookText(); Refresh(); FxShown(); dirty = false; ShowSource(false); }); }
  void Keys_(object s, KeyEventArgs e) {
    bool ctrl = (Keyboard.Modifiers & ModifierKeys.Control) != 0, alt = (Keyboard.Modifiers & ModifierKeys.Alt) != 0; if (e.OriginalSource is TextBox && !(ctrl && (e.Key == Key.O || e.Key == Key.S))) { if (e.Key == Key.Escape) Focus_(); return; } var k = e.Key == Key.System ? e.SystemKey : e.Key == Key.ImeProcessed ? e.ImeProcessedKey : e.Key; Action a = null; bool list = e.OriginalSource is ListBoxItem, cues = Rb("tab1").IsChecked == true;
    if (ctrl) { if (k == Key.Z) a = Undo; else if (k == Key.Y) a = Redo; else if (k == Key.O) a = Browse; else if (k == Key.S) a = Store; }
    else if (alt) { if (k == Key.Up) a = () => Move(-1); else if (k == Key.Down) a = () => Move(1); }
    else switch (k) { case Key.Space: a = Toggle; break; case Key.I: a = () => Mark_(true); break; case Key.O: a = () => Mark_(false); break; case Key.X: a = CutSel; break; case Key.S: a = SplitHere; break; case Key.R: a = Preview; break; case Key.C: a = Snap; break; case Key.F11: a = Full; break; case Key.OemOpenBrackets: a = () => RateBy(-1); break; case Key.OemCloseBrackets: a = () => RateBy(1); break; case Key.OemComma: a = () => Step(-1); break; case Key.OemPeriod: a = () => Step(1); break; case Key.Escape: if (stageOn) a = () => Place(false); else if (big) a = Full; else if (G<FrameworkElement>("sheet").Visibility == Visibility.Visible) a = CloseSheet; else a = Clear; break; case Key.Enter: if (!(e.OriginalSource is ButtonBase)) a = Keep; break; case Key.F2: if (cues) a = CueFix; break; case Key.Delete: if (Rb("tab5").IsChecked == true) a = DelFx; else if (cues) a = () => CueEdit(true); else a = DeleteSeg; break;
        case Key.Left: a = () => Goto(pos - ((Keyboard.Modifiers & ModifierKeys.Shift) != 0 ? 60 : 5)); break; case Key.Right: a = () => Goto(pos + ((Keyboard.Modifiers & ModifierKeys.Shift) != 0 ? 60 : 5)); break; case Key.Home: if (!list) a = () => Goto(0); break; case Key.End: if (!list && S != null) a = () => Goto(S.M.Duration); break; case Key.OemPlus: case Key.Add: if (S != null) a = () => tl.Zoom(0.6, pos, 0.5); break; case Key.OemMinus: case Key.Subtract: if (S != null) a = () => tl.Zoom(1 / 0.6, pos, 0.5); break; }
    if (a != null && !(e.OriginalSource is ComboBox || e.OriginalSource is Slider && (k == Key.Left || k == Key.Right))) { Try(a); e.Handled = true; }
  }
  void OnClose(object s, System.ComponentModel.CancelEventArgs e) {
    if (queue.Any(j => j.Res == null && j.Error == null) && !Mute && MessageBox.Show(this, "저장하는 중입니다. 멈추고 닫을까요?", "틀음 자르기", MessageBoxButton.YesNo, MessageBoxImage.None) != MessageBoxResult.Yes) { e.Cancel = true; return; }
    if (dirty && !Mute && !queue.Any(j => j.Res == null && j.Error == null) && MessageBox.Show(this, "고른 구간과 대사를 아직 저장하지 않았습니다. 닫을까요?", "틀음 자르기", MessageBoxButton.YesNo, MessageBoxImage.None) != MessageBoxResult.Yes) { e.Cancel = true; return; }
    foreach (var j in queue) if (j.Res == null && j.Error == null) { j.Error = "취소했습니다"; if (j.R != null) j.R.Cancel.Fire(); } if (worker != null) worker.Join(4000); bg.Fire(); tl.Close(); if (listenCancel != null) listenCancel.Fire(); if (sceneCancel != null) sceneCancel.Fire(); if (aiCancel != null) aiCancel.Fire(); CloseSheet(); if (followCancel != null) followCancel.Fire(); if (mp != null) mp.Dispose(); try { Directory.Delete(liveDir, true); } catch { }
  }
  public void StartAt(double at, double a, double b) { if (at > 0) { pendingSeek = at; Pos(at); if (mpReady && pending == null) mp.Seek(at); } if (b > a && a >= 0) { tl.SelA = a; tl.SelB = b; SelText(); tl.InvalidateVisual(); } }
  public void Click(string name) { var e = root.FindName(name); if (e is Button) ((Button)e).RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent)); else if (e is ToggleButton) ((ToggleButton)e).IsChecked = true; }
}

static class Program {
  [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr v);
  [STAThread] static int Main(string[] a) {
    if (a.Length >= 4 && a[0] == "--quick") return Cli.Quick(a);
    if (a.Length >= 3 && a[0] == "--job") return Cli.Run(a[1], a[2]);
#if UITEST
    if (a.Length > 1 && a[0] == "--prepare") { try { int n = -1; Ai.Prepare(true, true, true, new Cancel(), (v, m) => { if ((int)(v * 20) != n) { n = (int)(v * 20); File.AppendAllText(a[1], m + " " + (int)(v * 100) + "%\r\n"); } }); File.AppendAllText(a[1], "ok " + Ai.HasAsr + Ai.HasVoice + Ai.HasMt + Ai.HasLm + " " + Ai.Python + "\r\n"); return 0; } catch (Exception e) { File.AppendAllText(a[1], e + "\r\n"); return 1; } }
#endif
    try { SetProcessDpiAwarenessContext(new IntPtr(-4)); } catch { }
    var files = new List<string>(); double at = 0, x = -1, y = -1; int md = 0; string test = null, sub = null;
    for (int i = 0; i < a.Length; i++) { if (a[i] == "--at" && i + 1 < a.Length) at = U.D(a[++i]); else if (a[i] == "--a" && i + 1 < a.Length) x = U.D(a[++i]); else if (a[i] == "--b" && i + 1 < a.Length) y = U.D(a[++i]); else if (a[i] == "--mode" && i + 1 < a.Length) md = (int)U.D(a[++i]); else if (a[i] == "--sub" && i + 1 < a.Length) sub = a[++i]; else if (a[i] == "--uitest" && i + 1 < a.Length) test = a[++i]; else if (File.Exists(a[i])) files.Add(Path.GetFullPath(a[i])); }
    var app = new Application(); app.DispatcherUnhandledException += (s, e) => { try { File.AppendAllText(Path.Combine(Path.GetTempPath(), "teureum-cut-error.log"), DateTime.Now + "\r\n" + e.Exception + "\r\n"); } catch { } if (test != null) { File.WriteAllText(test + ".crash", e.Exception.ToString()); Environment.Exit(9); } e.Handled = true; };
    var w = new CutWindow { Mute = test != null }; if (md > 0 && md < 3) w.Loaded += (s, e) => w.Mode(md); if (files.Count > 0) w.Loaded += (s, e) => w.AddFiles(files.ToArray(), () => { if (sub != null && File.Exists(sub)) w.UseSub(sub); w.StartAt(at, x, y); });
#if UITEST
    if (test != null) UiTest.Attach(w, test);
#endif
    return app.Run(w);
  }
}
