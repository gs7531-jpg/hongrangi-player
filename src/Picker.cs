// 틀음 열기 창 (Windows 표준 대화상자). 고른 경로를 한 줄에 하나씩 UTF-8 로 표준 출력에 쓴다.
//   HongrangiPicker.exe media  [시작 폴더]   동영상·음악 (여러 개 선택 가능)
//   HongrangiPicker.exe folder [시작 폴더]   폴더
//   HongrangiPicker.exe sub    [시작 폴더]   자막
//   HongrangiPicker.exe text   제목 안내 처음값  글자 입력 (한글 입력기 지원)
using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows.Forms;

[assembly: AssemblyTitle("틀음 열기")]
[assembly: AssemblyProduct("틀음")]
[assembly: AssemblyCompany("홍랑")]
[assembly: AssemblyVersion("1.6.1.0")]
[assembly: AssemblyFileVersion("1.6.1.0")]

static class Picker {
  const string VIDEO = "*.mp4;*.mkv;*.avi;*.mov;*.wmv;*.flv;*.webm;*.m4v;*.mpg;*.mpeg;*.ts;*.m2ts;*.mts;*.3gp;*.3g2;*.ogv;*.vob;*.rm;*.rmvb;*.asf;*.divx;*.f4v;*.mxf;*.dav;*.tp";
  const string AUDIO = "*.mp3;*.flac;*.m4a;*.wav;*.aac;*.ogg;*.opus;*.wma;*.ape;*.alac;*.mka";
  const string LISTS = "*.m3u;*.m3u8;*.pls";
  const string SUBS = "*.smi;*.sami;*.srt;*.ass;*.ssa;*.vtt;*.sub;*.idx;*.sup";

  // ---- IFileOpenDialog (modern folder picker) ----
  [ComImport, Guid("DC1C5A9C-E88A-4dde-A5A1-60F82A20AEF7")] class FileOpenDialogCo { }
  [ComImport, Guid("42f85136-db7e-439c-85f1-e4075d135fc8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IFileOpenDialog {
    [PreserveSig] int Show(IntPtr owner);
    void SetFileTypes(); void SetFileTypeIndex(); void GetFileTypeIndex(); void Advise(); void Unadvise();
    void SetOptions(uint fos); void GetOptions(out uint fos);
    void SetDefaultFolder(IShellItem si); void SetFolder(IShellItem si);
    void GetFolder(); void GetCurrentSelection();
    void SetFileName([MarshalAs(UnmanagedType.LPWStr)] string n); void GetFileName();
    void SetTitle([MarshalAs(UnmanagedType.LPWStr)] string t);
    void SetOkButtonLabel([MarshalAs(UnmanagedType.LPWStr)] string t); void SetFileNameLabel([MarshalAs(UnmanagedType.LPWStr)] string t);
    void GetResult(out IShellItem si);
  }
  [ComImport, Guid("43826D1E-E718-42EE-BC55-A1E261C37BFE"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IShellItem { void BindToHandler(); void GetParent(); void GetDisplayName(uint sigdn, [MarshalAs(UnmanagedType.LPWStr)] out string name); }
  [DllImport("shell32.dll", CharSet = CharSet.Unicode, PreserveSig = false)]
  static extern void SHCreateItemFromParsingName(string path, IntPtr bc, [MarshalAs(UnmanagedType.LPStruct)] Guid iid, out IShellItem item);
  // Take keyboard focus for sure: even when another program (the player) is in front, briefly attach input threads and raise the window
  [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] static extern bool AttachThreadInput(uint a, uint b, bool attach);
  [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] static extern IntPtr SetFocus(IntPtr h);
  [DllImport("user32.dll")] static extern bool AllowSetForegroundWindow(int pid);
  [DllImport("user32.dll")] static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
  [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
  static void ForceFront(Form f, Control focus) {
    try {
      AllowSetForegroundWindow(-1);
      IntPtr fg = GetForegroundWindow(); uint pid; uint fgT = fg == IntPtr.Zero ? 0 : GetWindowThreadProcessId(fg, out pid); uint me = GetCurrentThreadId();
      bool att = fgT != 0 && fgT != me && AttachThreadInput(me, fgT, true);
      keybd_event(0x12, 0, 0, UIntPtr.Zero); keybd_event(0x12, 0, 2, UIntPtr.Zero);   // Alt down/up: lifts the foreground lock
      BringWindowToTop(f.Handle); SetForegroundWindow(f.Handle); SetFocus(focus.Handle);
      if (att) AttachThreadInput(me, fgT, false);
    } catch { }
    f.Activate(); focus.Focus();
  }
  static void Write(string s) { var o = Console.OpenStandardOutput(); var b = Encoding.UTF8.GetBytes(s); o.Write(b, 0, b.Length); o.Flush(); }

  static int ShowTextBox(Form owner, string title, string label, string initial) {
    using (var f = new Form()) {
      f.Text = title; f.FormBorderStyle = FormBorderStyle.FixedDialog; f.MaximizeBox = false; f.MinimizeBox = false;
      f.StartPosition = FormStartPosition.CenterScreen; f.TopMost = true; f.ShowInTaskbar = true;
      f.ClientSize = new System.Drawing.Size(460, 176);
      try { Han.AddDir(Path.Combine(Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location), @"portable_config\fonts")); } catch { }
      f.Font = Han.Body(9.5f, false);
      f.BackColor = Han.Ivory; f.ForeColor = Han.Ink;
      var lb = new Label { Text = label, AutoSize = false, Left = 14, Top = 58, Width = 432, Height = 22, ForeColor = Han.Ink };
      var tb = new System.Windows.Forms.TextBox { Left = 14, Top = 84, Width = 432, Text = (initial ?? "").Replace("\r", " ").Replace("\n", " ").Replace("\t", " "), BackColor = System.Drawing.Color.FromArgb(0xFB, 0xF6, 0xEC), ForeColor = Han.Ink, BorderStyle = BorderStyle.FixedSingle, Font = new System.Drawing.Font("Malgun Gothic", 9.5f) };   // IME 는 표준 TextBox 가 처리
      var ok = new Button { Text = "확인", Left = 262, Top = 128, Width = 88, Height = 30, DialogResult = DialogResult.OK };
      var cancel = new Button { Text = "취소", Left = 358, Top = 128, Width = 88, Height = 30, DialogResult = DialogResult.Cancel };
      Han.StyleButton(ok, true); Han.StyleButton(cancel, false);
      f.Controls.AddRange(new Control[] { lb, tb, ok, cancel });
      var band = new Panel { Dock = DockStyle.Top, Height = 46 }; band.Paint += (s, e) => Han.PaintBand(e.Graphics, band.ClientRectangle, f.DeviceDpi / 96f, "틀음", null, null); f.Controls.Add(band);
      Han.Compat(f);
      f.FormClosed += (s, e) => Han.DisposeFonts(f);
      f.AcceptButton = ok; f.CancelButton = cancel;
      tb.ImeMode = ImeMode.Hangul;   // start in Hangul input mode (when a Korean IME is present)
      f.Shown += (s, e) => { ForceFront(f, tb); tb.SelectAll(); };
      f.Deactivate += (s, e) => { f.TopMost = false; };   // 처음에만 맨 위로 띄우고, 다른 창을 누르면 내려간다
      if (f.ShowDialog() != DialogResult.OK) return 1;   // no owner window, so the taskbar shows a button
      Write(tb.Text);
      return 0;
    }
  }

  [STAThread]
  static int Main(string[] args) {
    string mode = args.Length > 0 ? args[0].ToLowerInvariant() : "sub";
    // This mode returns before Forms initialization. Accept a literal absolute
    // directory argument, including a redirected Documents share.
    if (mode == "playlist-dir") {
      if (args.Length != 2) return 2;
      try {
        string path = args[1].Replace('/', '\\');
        if (!(path.StartsWith(@"\\") || (path.Length >= 3 && char.IsLetter(path[0]) &&
               path[1]==':' && path[2]=='\\')) || path.StartsWith(@"\\.\") || path.StartsWith(@"\\?\")) return 2;
        Directory.CreateDirectory(Path.GetFullPath(path));
        return 0;
      } catch { return 3; }
    }
    Application.EnableVisualStyles();
    string start = args.Length > 1 && Directory.Exists(args[1]) ? args[1] : null;
    // 글자 입력 창 (1.3.0): 한글 입력기(IME)를 쓰는 Windows 표준 텍스트 상자
    //   HongrangiPicker.exe text "<제목>" "<안내 문구>" "<처음 값>"   확인 = 값을 UTF-8 로 표준 출력(끝 줄바꿈 없음), 종료 코드 0 / 취소 = 1
    //   (시험용, 창 없음) text-echo: 처음 값 뒤에 ! 를 붙여 돌려줌 / text-empty: 빈 글자 / text-cancel: 취소처럼 종료
    if (mode == "text-echo") { Write((args.Length > 3 ? args[3] : "") + "!"); return 0; }
    if (mode == "text-empty") { Write(""); return 0; }
    if (mode == "text-cancel") return 1;
    if (mode == "text-fail") return 3;   // test only: exit code other than 0/1
    // the player starts helpers hidden and Windows applies that to the first window shown:
    // an invisible owner window takes it, so the dialog itself appears on top of the player
    var owner = new Form { ShowInTaskbar = false, FormBorderStyle = FormBorderStyle.None, Opacity = 0,
                           StartPosition = FormStartPosition.Manual, Location = new System.Drawing.Point(-32000, -32000),
                           Size = new System.Drawing.Size(1, 1), TopMost = true };
    owner.Show(); owner.Hide(); owner.Show();
    if (mode == "text") return ShowTextBox(owner, args.Length > 1 ? args[1] : "틀음", args.Length > 2 ? args[2] : "", args.Length > 3 ? args[3] : "");

    if (mode == "folder") {
      var d = (IFileOpenDialog)new FileOpenDialogCo();
      d.SetOptions(0x20 | 0x40 | 0x800);   // FOS_PICKFOLDERS | FOS_FORCEFILESYSTEM | FOS_PATHMUSTEXIST
      d.SetTitle("폴더 열기 - 틀음");
      d.SetOkButtonLabel("이 폴더 재생");
      if (start != null) { IShellItem si; SHCreateItemFromParsingName(start, IntPtr.Zero, typeof(IShellItem).GUID, out si); d.SetFolder(si); }
      if (d.Show(owner.Handle) != 0) return 1;
      IShellItem res; d.GetResult(out res); string path; res.GetDisplayName(0x80058000, out path);   // SIGDN_FILESYSPATH
      Write(path); return 0;
    }

    using (var d = new OpenFileDialog()) {
      if (mode == "media") {
        d.Title = "파일 열기 - 틀음";
        d.Filter = "동영상·음악·재생목록|" + VIDEO + ";" + AUDIO + ";" + LISTS + "|동영상|" + VIDEO + "|음악|" + AUDIO + "|재생목록|" + LISTS + "|모든 파일|*.*";
        d.Multiselect = true;
      } else {
        d.Title = "자막 파일 불러오기 - 틀음";
        d.Filter = "자막 파일|" + SUBS + "|모든 파일|*.*";
      }
      if (start != null) d.InitialDirectory = start;
      if (d.ShowDialog(owner) != DialogResult.OK) return 1;
      var names = (string[])d.FileNames.Clone();
      Array.Sort(names, StringComparer.CurrentCultureIgnoreCase);
      Write(string.Join("\n", names));
      return 0;
    }
  }
}
