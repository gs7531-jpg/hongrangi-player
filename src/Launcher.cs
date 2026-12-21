// 홍랑이 플레이어 실행기 (HongrangiPlayer.exe) — 파일 연결·시작 메뉴·바탕화면 바로가기가 모두 이 파일을 실행한다.
// · 설치판(같은 폴더에 installed.ini): 프로그램 폴더는 읽기 전용으로 두고, 내 설정·이어보기·최근 목록은 %APPDATA%\HongrangiPlayer
// · 휴대용(압축만 풀어서 실행): 엔진 옆 portable_config 폴더를 그대로 사용
// · 창 하나: 이미 열린 홍랑이 플레이어가 있으면 그 창에서 재생. 탐색기에서 여러 개를 한꺼번에 열면 한 재생목록
// · 엔진 창의 아이콘과 작업 표시줄 묶음(AppUserModelID)을 홍랑이 플레이어로 맞춤
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Pipes;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Principal;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using Microsoft.Win32;

[assembly: AssemblyTitle("틀음")]
[assembly: AssemblyProduct("틀음")]
[assembly: AssemblyDescription("틀음 동영상 플레이어")]
[assembly: AssemblyCompany("홍랑")]
[assembly: AssemblyCopyright("틀음 · mpv 엔진 기반 (GPLv2+)")]
[assembly: AssemblyVersion("1.6.1.0")]
[assembly: AssemblyFileVersion("1.6.1.0")]

[ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99")]
interface IPropertyStore {
  void GetCount(out uint c); void GetAt(uint i, out PropKey k);
  void GetValue(ref PropKey k, out PropVariant v); void SetValue(ref PropKey k, ref PropVariant v); void Commit();
}
[StructLayout(LayoutKind.Sequential, Pack = 4)] struct PropKey { public Guid Fmt; public uint Pid; }
[StructLayout(LayoutKind.Explicit)] struct PropVariant { [FieldOffset(0)] public ushort Vt; [FieldOffset(8)] public IntPtr P; [FieldOffset(16)] public IntPtr Pad; }

static class Launcher {
  const string Name = "홍랑이 플레이어", AppId = "HongrangiPlayer";   // Name: 1.1 이하 등록 정리용 옛 이름 — 바꾸지 않는다
  const string ListName = "틀음";     // Windows 에 보이는 이름 (작업 표시줄 고정 이름)
  const int BatchMs = 400;            // 탐색기가 여러 파일을 파일마다 따로 실행할 때 한 묶음으로 모으는 시간

  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr LoadImage(IntPtr h, string name, uint type, int cx, int cy, uint flags);
  [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] static extern int GetSystemMetrics(int i);
  delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int cmd);
  [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] static extern bool AllowSetForegroundWindow(int pid);
  [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool WaitNamedPipe(string name, int timeout);
  [DllImport("shlwapi.dll", CharSet = CharSet.Unicode)] static extern int StrCmpLogicalW(string a, string b);
  [DllImport("shell32.dll")] static extern int SHGetPropertyStoreForWindow(IntPtr h, ref Guid iid, [MarshalAs(UnmanagedType.Interface)] out IPropertyStore ps);
  const uint WM_SETICON = 0x80, IMAGE_ICON = 1, LR_LOADFROMFILE = 0x10;

  static string AppDir, Engine, Defaults, UserDir, PipeName, PipePath;
  static bool Installed, MultiWindow;

  static string Quote(string a) {
    if (a.Length > 0 && a.IndexOfAny(new[] { ' ', '\t', '"' }) < 0) return a;
    var sb = new StringBuilder("\"");
    int bs = 0;
    foreach (char c in a) {
      if (c == '\\') { bs++; continue; }
      if (c == '"') { sb.Append('\\', bs * 2 + 1); sb.Append('"'); bs = 0; continue; }
      sb.Append('\\', bs); bs = 0; sb.Append(c);
    }
    sb.Append('\\', bs * 2); sb.Append('"');
    return sb.ToString();
  }

  static string Json(string s) {
    var sb = new StringBuilder("\"");
    foreach (char c in s) {
      if (c == '"' || c == '\\') sb.Append('\\').Append(c);
      else if (c < 0x20) sb.AppendFormat("\\u{0:x4}", (int)c);
      else sb.Append(c);
    }
    return sb.Append('"').ToString();
  }

  static bool IsUrl(string s) { return Regex.IsMatch(s, @"^[a-zA-Z][a-zA-Z0-9+.\-]*://"); }

  // ── 설치판: %APPDATA%\HongrangiPlayer 준비 ─────────────────────────────
  static void CopyIfMissing(string src, string dst) { if (File.Exists(src) && !File.Exists(dst)) { Directory.CreateDirectory(Path.GetDirectoryName(dst)); File.Copy(src, dst); } }
  // 기존 파일에 덧쓰지 않는다: 이름을 지운 뒤 새로 만든다 (하드링크로 이어진 다른 파일의 내용 보호)
  static void ReplaceCopy(string src, string dst) { if (File.Exists(dst)) File.Delete(dst); File.Copy(src, dst); }
  static void ReplaceText(string path, string text) {
    if (File.Exists(path)) File.Delete(path);
    using (var fs = new FileStream(path, FileMode.CreateNew, FileAccess.Write)) { var b = Encoding.UTF8.GetBytes(text); fs.Write(b, 0, b.Length); }
  }

  static void PrepareUserDir() {
    Directory.CreateDirectory(UserDir);
    // 1.1 이하(현재 사용자 설치, %LOCALAPPDATA%\Programs\HongrangiPlayer)의 이어보기·최근 목록·내 설정을 한 번 옮겨 온다
    string old = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Programs\HongrangiPlayer\portable_config");
    string mark = Path.Combine(UserDir, "migrated-1.1.txt");
    if (string.IsNullOrEmpty(Environment.GetEnvironmentVariable("HONGRANGI_USERDIR")) && Directory.Exists(old) && !File.Exists(mark) && !string.Equals(Path.GetFullPath(old), Path.GetFullPath(Defaults), StringComparison.OrdinalIgnoreCase)) {
      try {
        string wl = Path.Combine(old, "watch_later");
        if (Directory.Exists(wl)) foreach (var f in Directory.GetFiles(wl)) CopyIfMissing(f, Path.Combine(UserDir, "watch_later", Path.GetFileName(f)));
        CopyIfMissing(Path.Combine(old, "recent.json"), Path.Combine(UserDir, "recent.json"));
        CopyIfMissing(Path.Combine(old, "user.conf"), Path.Combine(UserDir, "user.conf"));
        File.WriteAllText(mark, "1.1 설치본에서 옮겨 온 날짜: " + DateTime.Now.ToString("s") + "\r\n", Encoding.UTF8);
      } catch { }
    }
    CopyIfMissing(Path.Combine(Defaults, "user.conf"), Path.Combine(UserDir, "user.conf"));
    string ini = Path.Combine(UserDir, "launcher.ini");
    if (!File.Exists(ini))
      File.WriteAllText(ini, "; 틀음 실행 설정\r\n; 0 = 새 파일을 이미 열린 창에서 재생 (기본) / 1 = 파일마다 새 창\r\nmulti_window=0\r\n", Encoding.UTF8);
    // 스크립트 설정(script-opts)은 기본값을 따른다: 설치(업데이트)가 바뀔 때마다 다시 복사
    string stampFile = Path.Combine(UserDir, "defaults.stamp");
    string stamp = File.GetLastWriteTimeUtc(Path.Combine(AppDir, "installed.ini")).Ticks.ToString();
    string have = File.Exists(stampFile) ? File.ReadAllText(stampFile).Trim() : "";
    if (have != stamp) {
      string so = Path.Combine(Defaults, "script-opts");
      if (Directory.Exists(so)) {
        Directory.CreateDirectory(Path.Combine(UserDir, "script-opts"));
        foreach (var f in Directory.GetFiles(so, "*.conf")) ReplaceCopy(f, Path.Combine(UserDir, "script-opts", Path.GetFileName(f)));
      }
      ReplaceText(stampFile, stamp);
    }
  }

  // ── 이 계정에 남은 예전 등록 정리 (설치판) ──────────────────────────────
  // HKCU 등록은 HKLM 보다 앞서므로, 실행 파일이 없어진 예전(1.1 이하) 등록이 이 계정에 남아 있으면 파일 연결이 깨진다.
  // 다른 관리자 계정으로 승인해 설치하면 설치 프로그램은 이 계정의 HKCU 를 정리할 수 없으므로, 실행기가 여기서 고친다.
  // 지우는 것은 홍랑이 키 중 '가리키는 실행 파일이 실제로 없는' 것뿐이다.
  [DllImport("shell32.dll")] static extern void SHChangeNotify(int e, uint f, IntPtr a, IntPtr b);

  // 값의 형식마다 판단 방법이 다르다. '확실히 없다'고 판단될 때만 true.
  // 비어 있거나, 드라이브 글자로 시작하지 않는 경로(검색 경로에 의존하는 명령, 접속이 끊길 수 있는 네트워크 경로)처럼 확실하지 않으면 false → 지우지 않는다.
  static bool FileExistsOrExe(string p) {
    try { return File.Exists(p) || (Path.GetExtension(p).Length == 0 && File.Exists(p + ".exe")); } catch { return false; }
  }
  static bool Rooted(string p) {
    try { return p.Length >= 3 && Path.IsPathRooted(p) && p[1] == ':'; } catch { return false; }
  }
  // · 명령줄 (shell\open\command): Windows(CreateProcess, 응용 프로그램 이름 없이)와 같은 규칙으로 실행 모듈을 찾는다.
  //   "경로" 인수…  → 따옴표 안의 경로
  //   따옴표 없음 → 공백 문자(스페이스·탭 등) 위치마다, 경로 내용은 그대로 둔 채 그 앞까지를 후보로 앞에서부터 확인
  //                 (파일 이름에는 탭 같은 제어 문자가 들어갈 수 없으므로 탭 앞까지가 마지막 후보가 된다)
  static bool CommandMissing(string cmd) {
    if (string.IsNullOrWhiteSpace(cmd)) return false;
    string s = Environment.ExpandEnvironmentVariables(cmd).Trim();
    if (s.StartsWith("\"")) {
      int q = s.IndexOf('"', 1); if (q <= 1) return false;
      string p = s.Substring(1, q - 1);
      return Rooted(p) && !FileExistsOrExe(p);
    }
    int firstWs = -1;
    for (int i = 0; i < s.Length; i++) if (char.IsWhiteSpace(s[i])) { firstWs = i; break; }
    string first = firstWs < 0 ? s : s.Substring(0, firstWs);
    if (!Rooted(first)) return false;                       // 검색 경로에 맡기는 명령: 확실하지 않으므로 지우지 않음
    for (int i = 0; i < s.Length; i++)
      if (char.IsWhiteSpace(s[i]) && FileExistsOrExe(s.Substring(0, i))) return false;
    return !FileExistsOrExe(s);
  }
  // · App Paths 기본값: 명령줄이 아니라 실행 파일의 전체 경로 (따옴표가 있을 수도 없을 수도)
  static bool PathMissing(string value) {
    if (string.IsNullOrWhiteSpace(value)) return false;
    string p = Environment.ExpandEnvironmentVariables(value).Trim().Trim('"');
    return Rooted(p) && !File.Exists(p);
  }
  // · 아이콘 (ApplicationIcon): "경로",번호  또는  경로,번호
  static bool IconMissing(string icon) {
    if (string.IsNullOrWhiteSpace(icon)) return false;
    string s = Environment.ExpandEnvironmentVariables(icon).Trim();
    string p;
    if (s.StartsWith("\"")) { int q = s.IndexOf('"', 1); if (q <= 1) return false; p = s.Substring(1, q - 1); }
    else { var m = Regex.Match(s, @"^(.*?),\s*-?\d+$"); p = (m.Success ? m.Groups[1].Value : s).Trim(); }
    return Rooted(p) && !File.Exists(p);
  }

  static string ReadValue(RegistryKey root, string path, string name) {
    try { using (var k = root.OpenSubKey(path)) return k == null ? null : k.GetValue(name) as string; } catch { return null; }
  }

  static void HealUserRegistration() {
    var done = new List<string>();
    try {
      using (var cu = RegistryKey.OpenBaseKey(RegistryHive.CurrentUser, RegistryView.Registry64)) {
        foreach (var pid in new[] { "HongrangiPlayer.Video", "HongrangiPlayer.Audio" }) {
          string key = @"Software\Classes\" + pid;
          if (CommandMissing(ReadValue(cu, key + @"\shell\open\command", ""))) { cu.DeleteSubKeyTree(key, false); done.Add(key); }
        }
        string oldApp = @"Software\Classes\Applications\" + Name + ".exe";
        if (CommandMissing(ReadValue(cu, oldApp + @"\shell\open\command", ""))) { cu.DeleteSubKeyTree(oldApp, false); done.Add(oldApp); }
        string client = @"Software\Clients\Media\" + AppId;
        if (IconMissing(ReadValue(cu, client + @"\Capabilities", "ApplicationIcon"))) {
          cu.DeleteSubKeyTree(client, false); done.Add(client);
          using (var ra = cu.OpenSubKey(@"Software\RegisteredApplications", true)) {
            if (ra != null) foreach (var n in ra.GetValueNames()) {
              string v = (ra.GetValue(n) as string ?? "").Trim().Trim('\\');
              if (string.Equals(v, client + @"\Capabilities", StringComparison.OrdinalIgnoreCase)) { ra.DeleteValue(n, false); done.Add(@"RegisteredApplications\" + n); }
            }
          }
        }
        string appPath = @"Software\Microsoft\Windows\CurrentVersion\App Paths\" + Name + ".exe";
        if (PathMissing(ReadValue(cu, appPath, ""))) { cu.DeleteSubKeyTree(appPath, false); done.Add(appPath); }
        string un = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\" + AppId;
        string loc = ReadValue(cu, un, "InstallLocation");
        if (ReadValue(cu, un, "DisplayName") == Name && !string.IsNullOrEmpty(loc) && !Directory.Exists(loc)) { cu.DeleteSubKeyTree(un, false); done.Add(un); }
      }
    } catch (Exception e) { done.Add("오류: " + e.Message); }
    if (done.Count == 0) return;
    SHChangeNotify(0x08000000, 0, IntPtr.Zero, IntPtr.Zero);   // SHCNE_ASSOCCHANGED
    try {
      File.AppendAllText(Path.Combine(UserDir, "launcher.log"),
        DateTime.Now.ToString("s") + "  예전 등록 정리 (가리키는 실행 파일 없음): " + string.Join(", ", done) + "\r\n", Encoding.UTF8);
    } catch { }
  }

  // 실패는 숨기지 않고 내 설정 폴더의 launcher.log 에 남긴다 (그 폴더도 못 쓰면 %TEMP%)
  static void LogError(string what, Exception e) {
    string line = DateTime.Now.ToString("s") + "  " + what + ": " + e.GetType().Name + ": " + e.Message + "\r\n";
    try { Directory.CreateDirectory(UserDir); File.AppendAllText(Path.Combine(UserDir, "launcher.log"), line, Encoding.UTF8); }
    catch { try { File.AppendAllText(Path.Combine(Path.GetTempPath(), "hongrangi-launcher.log"), line, Encoding.UTF8); } catch { } }
  }

  static bool ReadMultiWindow() {
    try {
      string ini = Path.Combine(UserDir, "launcher.ini");
      if (!File.Exists(ini)) return false;
      foreach (var line in File.ReadAllLines(ini)) {
        var m = Regex.Match(line, @"^\s*multi_window\s*=\s*(\S+)");
        if (m.Success) return m.Groups[1].Value == "1" || m.Groups[1].Value.Equals("yes", StringComparison.OrdinalIgnoreCase);
      }
    } catch { }
    return false;
  }

  // ── 실행 중인 창 찾기 · IPC ────────────────────────────────────────────
  static bool EngineRunning() {
    if (WaitNamedPipe(PipePath, 1)) return true;
    return Marshal.GetLastWin32Error() == 121;   // ERROR_SEM_TIMEOUT: 있지만 바쁨
  }

  static NamedPipeClientStream Connect(int timeoutMs) {
    var c = new NamedPipeClientStream(".", PipeName, PipeDirection.InOut);
    try { c.Connect(timeoutMs); return c; } catch { c.Dispose(); return null; }
  }

  // 명령을 보내고 같은 request_id 의 응답을 돌려준다 (없으면 null)
  static string Ipc(StreamWriter w, StreamReader r, string cmdJsonArray, int id) {
    w.Write("{\"command\":" + cmdJsonArray + ",\"request_id\":" + id + "}\n");
    var end = DateTime.UtcNow.AddSeconds(3);
    while (DateTime.UtcNow < end) {
      var t = r.ReadLineAsync();
      if (!t.Wait(end - DateTime.UtcNow) || t.Result == null) break;
      if ((t.Result.Contains("\"request_id\":" + id + "}") || t.Result.Contains("\"request_id\":" + id + ","))) return t.Result;
    }
    return null;
  }

  static IntPtr FindEngineWindow(int pid) {
    IntPtr found = IntPtr.Zero;
    EnumWindows((h, l) => {
      uint p; GetWindowThreadProcessId(h, out p);
      if (p != pid || !IsWindowVisible(h)) return true;
      var cls = new StringBuilder(64); GetClassName(h, cls, 64);
      if (cls.ToString() != "mpv") return true;
      found = h; return false;
    }, IntPtr.Zero);
    return found;
  }

  static void Focus(int pid) {
    IntPtr h = FindEngineWindow(pid);
    if (h == IntPtr.Zero) return;
    AllowSetForegroundWindow(pid);
    if (IsIconic(h)) ShowWindow(h, 9);   // SW_RESTORE
    SetForegroundWindow(h);
  }

  // 마지막으로 파일을 연 시각: 탐색기의 여러 파일 실행 중 늦게 뜬 실행기는 바꾸지 않고 뒤에 붙인다
  static string LastOpenPath() { return Path.Combine(Path.GetTempPath(), PipeName + ".last"); }
  static void MarkOpened() { try { File.WriteAllText(LastOpenPath(), DateTime.UtcNow.Ticks.ToString()); } catch { } }
  static bool OpenedJustNow() {
    try { long t; return long.TryParse(File.ReadAllText(LastOpenPath()), out t) && DateTime.UtcNow.Ticks - t < TimeSpan.FromSeconds(2).Ticks; }
    catch { return false; }
  }

  // 이미 열린 창에 보내기. 성공하면 true
  static bool SendToRunning(string target) {
    if (!EngineRunning()) return false;
    using (var c = Connect(2000)) {
      if (c == null) return false;
      var w = new StreamWriter(c, new UTF8Encoding(false)) { AutoFlush = true };
      var r = new StreamReader(c, new UTF8Encoding(false));
      var pidReply = Ipc(w, r, "[\"get_property\",\"pid\"]", 1);
      if (pidReply == null) return false;
      if (target != null) {
        string mode = OpenedJustNow() ? "append-play" : "replace";
        if (Ipc(w, r, "[\"loadfile\"," + Json(target) + ",\"" + mode + "\"]", 2) == null) return false;
        MarkOpened();
      }
      var m = Regex.Match(pidReply, "\"data\":(\\d+)");
      if (m.Success) Focus(int.Parse(m.Groups[1].Value));
      return true;
    }
  }

  // ── 탐색기의 여러 파일 실행을 한 묶음으로 ───────────────────────────────
  // 탐색기는 여러 파일을 고르고 Enter 를 누르면 파일마다 실행기를 따로 띄운다. 모두 큐 파일에 이름을 적고
  // BatchMs 동안 더 들어오는 것이 없을 때 마지막에 들어온 실행기가 전체를 한 재생목록으로 연다.
  static string QueuePath() { return Path.Combine(Path.GetTempPath(), PipeName + ".queue"); }

  static List<string[]> ReadQueue() {
    var list = new List<string[]>();
    string q = QueuePath();
    if (!File.Exists(q)) return list;
    long now = DateTime.UtcNow.Ticks;
    foreach (var line in File.ReadAllLines(q, Encoding.UTF8)) {
      var parts = line.Split(new[] { '\t' }, 3);
      long t;
      if (parts.Length == 3 && long.TryParse(parts[0], out t) && now - t < TimeSpan.FromSeconds(10).Ticks) list.Add(parts);
    }
    return list;
  }

  static void WriteQueue(List<string[]> q) {
    var lines = new List<string>(); foreach (var e in q) lines.Add(string.Join("\t", e));
    File.WriteAllLines(QueuePath(), lines, new UTF8Encoding(false));
  }

  static List<string> CollectBatch(Mutex mtx, List<string> mine) {
    string me = Process.GetCurrentProcess().Id + "." + DateTime.UtcNow.Ticks;
    if (!Lock(mtx, () => {
      var q = ReadQueue();
      foreach (var f in mine) q.Add(new[] { DateTime.UtcNow.Ticks.ToString(), me, f });
      WriteQueue(q);
    })) return mine;                                     // 잠금을 못 잡았다: 묶지 않고 내 파일만 연다
    Thread.Sleep(BatchMs);
    List<string> batch = null;
    if (!Lock(mtx, () => {
      var q = ReadQueue();
      if (q.Count == 0 || q[q.Count - 1][1] != me) return;   // 나보다 늦게 온 실행기가 있다 → 그쪽이 연다
      batch = new List<string>(); foreach (var e in q) batch.Add(e[2]);
      WriteQueue(new List<string[]>());
    })) return mine;
    return batch;
  }

  // 잠금을 못 잡으면(15초) 보호 없이 큐를 건드리지 않는다. runAnyway 는 창을 여는 마지막 단계용(잠금이 없어도 열어야 하므로)
  static bool Lock(Mutex m, Action a, bool runAnyway = false) {
    bool got = false;
    try { got = m.WaitOne(15000); } catch (AbandonedMutexException) { got = true; }
    if (!got && !runAnyway) return false;
    try { a(); } finally { if (got) m.ReleaseMutex(); }
    return got;
  }

  static string WriteM3u(List<string> files) {
    string tmp = Path.GetTempPath();
    try { foreach (var old in Directory.GetFiles(tmp, "hongrangi-batch-*.m3u8")) if (File.GetLastWriteTimeUtc(old) < DateTime.UtcNow.AddHours(-1)) File.Delete(old); } catch { }
    string m3u = Path.Combine(tmp, "hongrangi-batch-" + DateTime.UtcNow.Ticks + ".m3u8");
    var sb = new StringBuilder("#EXTM3U\n"); foreach (var f in files) sb.Append(f.StartsWith("#") ? "./" + f : f).Append('\n');   // # 로 시작하는 줄은 m3u 에서 주석이라 ./ 를 붙인다
    File.WriteAllText(m3u, sb.ToString(), new UTF8Encoding(false));
    return m3u;
  }

  // ── 엔진 시작 ────────────────────────────────────────────────────────────
  static Process StartEngine(string target, List<string> rawOptions) {
    var sb = new StringBuilder("--player-operation-mode=pseudo-gui");
    if (!MultiWindow) sb.Append(" --input-ipc-server=").Append(Quote(PipePath));
    if (Installed) {
      sb.Append(" --config-dir=").Append(Quote(UserDir));
      sb.Append(" --include=").Append(Quote(Path.Combine(Defaults, "mpv.conf")));
      string userInput = Path.Combine(UserDir, "input.conf");
      sb.Append(" --input-conf=").Append(Quote(File.Exists(userInput) ? userInput : Path.Combine(Defaults, "input.conf")));
      string fonts = Path.Combine(Defaults, "fonts");
      sb.Append(" --sub-fonts-dir=").Append(Quote(fonts)).Append(" --osd-fonts-dir=").Append(Quote(fonts));
      string scripts = Path.Combine(Defaults, "scripts");
      if (Directory.Exists(scripts)) {
        var entries = new List<string>(Directory.GetFileSystemEntries(scripts));
        entries.Sort(StringComparer.OrdinalIgnoreCase);
        foreach (var e in entries) {
          bool dir = Directory.Exists(e);
          if (dir ? (File.Exists(Path.Combine(e, "main.lua")) || File.Exists(Path.Combine(e, "main.js"))) : (e.EndsWith(".lua", StringComparison.OrdinalIgnoreCase) || e.EndsWith(".js", StringComparison.OrdinalIgnoreCase)))
            sb.Append(" --scripts-append=").Append(Quote(e));
        }
      }
      string cache = Path.Combine(UserDir, "cache");
      sb.Append(" --watch-later-dir=").Append(Quote(Path.Combine(UserDir, "watch_later")));
      sb.Append(" --gpu-shader-cache-dir=").Append(Quote(cache)).Append(" --icc-cache-dir=").Append(Quote(cache)).Append(" --demuxer-cache-dir=").Append(Quote(cache));
    }
    else {
      // 휴대용: 단축키 설정 화면(F4)이 만든 내 단축키 파일이 있으면 기본 input.conf 대신 쓴다 (기본 파일은 그대로 둠)
      string userKeys = Path.Combine(Defaults, "input.user.conf");
      if (File.Exists(userKeys)) sb.Append(" --input-conf=").Append(Quote(userKeys));
    }
    string extra = Environment.GetEnvironmentVariable("HONGRANGI_ENGINE_ARGS");   // 진단·시험용
    if (!string.IsNullOrEmpty(extra)) sb.Append(' ').Append(extra);
    if (rawOptions != null) foreach (var o in rawOptions) sb.Append(' ').Append(Quote(o));
    else if (target != null) sb.Append(" -- ").Append(Quote(target));
    var psi = new ProcessStartInfo(Engine, sb.ToString()) { UseShellExecute = false, CreateNoWindow = true, WorkingDirectory = AppDir };
    psi.EnvironmentVariables["HONGRANGI_APPDIR"] = AppDir;
    // Resolve redirected Documents once, without spawning a shell from the
    // playback UI. DoNotVerify avoids checking network availability here.
    psi.EnvironmentVariables.Remove("HONGRANGI_DOCUMENTS");
    try {
      string docs = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments,
                                              Environment.SpecialFolderOption.DoNotVerify);
      if (!string.IsNullOrEmpty(docs) && Path.IsPathRooted(docs))
        psi.EnvironmentVariables["HONGRANGI_DOCUMENTS"] = docs;
    } catch (System.Security.SecurityException) { }
    return Process.Start(psi);
  }

  static void WaitForPipe(Process p) {
    if (MultiWindow) return;
    for (int i = 0; i < 100 && !p.HasExited; i++) { if (EngineRunning()) return; Thread.Sleep(50); }
  }

  static void SetString(IPropertyStore ps, uint pid, string value) {
    var key = new PropKey { Fmt = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"), Pid = pid };
    var v = new PropVariant { Vt = 31, P = Marshal.StringToCoTaskMemUni(value) };   // VT_LPWSTR
    try { ps.SetValue(ref key, ref v); } finally { Marshal.FreeCoTaskMem(v.P); }
  }

  // 작업 표시줄: 엔진 창을 시작 메뉴 바로가기(AppUserModelID=HongrangiPlayer)와 같은 앱으로 묶고, 고정하면 실행기가 실행되게
  static void SetWindowIdentity(IntPtr h) {
    try {
      Guid iid = typeof(IPropertyStore).GUID;
      IPropertyStore ps;
      if (SHGetPropertyStoreForWindow(h, ref iid, out ps) != 0 || ps == null) return;
      try {
        string me = Path.Combine(AppDir, "HongrangiPlayer.exe");
        SetString(ps, 2, Quote(me));          // RelaunchCommand
        SetString(ps, 3, me + ",0");          // RelaunchIconResource
        SetString(ps, 4, ListName);           // RelaunchDisplayNameResource
        SetString(ps, 5, AppId);              // AppUserModel.ID
        ps.Commit();
      } finally { Marshal.ReleaseComObject(ps); }
    } catch { }
  }

  static void DressWindow(Process p) {
    string ico = Path.Combine(AppDir, "hongrangi.ico");
    IntPtr big = IntPtr.Zero, small = IntPtr.Zero;
    if (File.Exists(ico)) {
      big = LoadImage(IntPtr.Zero, ico, IMAGE_ICON, GetSystemMetrics(11), GetSystemMetrics(12), LR_LOADFROMFILE);
      small = LoadImage(IntPtr.Zero, ico, IMAGE_ICON, GetSystemMetrics(49), GetSystemMetrics(50), LR_LOADFROMFILE);
    }
    for (int i = 0; i < 400 && !p.HasExited; i++) {
      IntPtr h = FindEngineWindow(p.Id);
      if (h != IntPtr.Zero) {
        SetWindowIdentity(h);
        // 엔진이 시작하면서 아이콘을 다시 정할 수 있어 몇 번 더 적용
        for (int k = 0; k < 6 && big != IntPtr.Zero; k++) {
          SendMessage(h, WM_SETICON, (IntPtr)1, big); SendMessage(h, WM_SETICON, (IntPtr)0, small);
          Thread.Sleep(250);
        }
        return;
      }
      Thread.Sleep(25);
    }
  }

  static string FullPath(string a) {
    if (IsUrl(a)) return a;
    try { return Path.GetFullPath(a); } catch { return a; }
  }

  [STAThread]
  static int Main(string[] args) {
    AppDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
    Engine = Path.Combine(AppDir, "HongrangiEngine.exe");
    Defaults = Path.Combine(AppDir, "portable_config");
    Installed = File.Exists(Path.Combine(AppDir, "installed.ini"));
    string testUser = Environment.GetEnvironmentVariable("HONGRANGI_USERDIR");   // 시험용
    UserDir = !string.IsNullOrEmpty(testUser) ? testUser
            : Installed ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), AppId)
            : Defaults;
    if (Installed) {
      try { PrepareUserDir(); }
      catch (Exception e) { LogError("내 설정 폴더 준비 실패", e); }
      if (string.IsNullOrEmpty(testUser)) HealUserRegistration();
    }
    MultiWindow = ReadMultiWindow();
    string sid = WindowsIdentity.GetCurrent().User.Value;
    uint hash = 2166136261; foreach (char ch in sid + "|" + AppDir.ToLowerInvariant()) { hash ^= ch; hash *= 16777619; }
    PipeName = "hongrangi-player-" + Process.GetCurrentProcess().SessionId + "-" + hash.ToString("x8");
    PipePath = @"\\.\pipe\" + PipeName;

    var files = new List<string>();
    List<string> rawOptions = null;
    foreach (var a in args) {
      if (a.Length == 0) continue;
      if (a.StartsWith("--") && !File.Exists(a)) { rawOptions = new List<string>(args); break; }   // 고급: 엔진 옵션을 직접 넘긴 경우
      files.Add(FullPath(a));
    }

    Process started = null;
    try {
      using (var mtx = new Mutex(false, @"Local\" + PipeName)) {
        if (rawOptions != null) started = StartEngine(null, rawOptions);
        else if (files.Count == 0) {
          Lock(mtx, runAnyway: true, a: () => {
            if (!MultiWindow && SendToRunning(null)) return;
            started = StartEngine(null, null); WaitForPipe(started);
          });
        } else {
          var batch = CollectBatch(mtx, files);
          if (batch == null) return 0;   // 같은 묶음의 다른 실행기가 연다
          bool allLocal = true; foreach (var f in batch) if (IsUrl(f)) allLocal = false;
          if (batch.Count > 1 && allLocal) batch.Sort(StrCmpLogicalW);   // 탐색기와 같은 자연 정렬 (에피소드 2 < 에피소드 10)
          string target = batch.Count == 1 ? batch[0] : WriteM3u(batch);
          Lock(mtx, runAnyway: true, a: () => {
            if (!MultiWindow && SendToRunning(target)) return;
            started = StartEngine(target, null); MarkOpened(); WaitForPipe(started);
          });
        }
      }
    } catch (Exception e) {
      System.Windows.Forms.MessageBox.Show("틀음을 시작하지 못했어요.\n" + e.Message, "틀음");
      return 1;
    }
    if (started != null) DressWindow(started);
    return 0;
  }
}
