// 설치·제거 공용: 제품 정보, Windows 등록(컴퓨터 전체), 바로가기, 실행 중인 플레이어 닫기, 안전한 파일 정리
// 안전 원칙
//  · 설치 폴더나 그 안에 연결 폴더(junction·심볼릭 링크 등 재분석 지점)가 있으면 그 경로로는 쓰지도 지우지도 않는다
//  · 이미 있는 파일에는 절대 덧쓰지 않는다: 그 이름(링크)만 끊고 새 파일을 만든다 (하드링크로 이어진 바깥 파일의 내용·속성 보호)
//  · 지우는 것은 홍랑이가 만든 것으로 정확히 확인된 것뿐 (파일은 설치 목록, 등록은 정확한 키·경로, 바로가기는 대상·인수)
//  · 남겨 둔 다른 프로그램의 바로가기는 덮어쓰지 않는다
//  · 지우지 못한 것은 숨기지 않고 돌려준다
//  · 사용자가 고른 기본 앱 기록(UserChoice)은 읽기만 하고 쓰지 않는다
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Security.Cryptography;
using System.Text;
using Microsoft.Win32;
using Microsoft.Win32.SafeHandles;

static class Product {
  public const string Name = "홍랑이 플레이어";           // 옛 이름: 1.1 이하·1.5.0 이하 설치(키·실행 파일·바로가기)를 찾아 정리하는 데만 쓴다 — 바꾸지 않는다
  public const string Display = "틀음";                // 화면에 보이는 이름
  public const string ListName = "틀음";               // Windows 등록 이름(앱 및 기능·연결 프로그램·기본 앱·바로가기 파일 이름)
  public const string Key = "HongrangiPlayer";            // RegisteredApplications 값 이름 · 제거 항목 · AppUserModelID
  public const string Version = "1.8.1";
  public const string Publisher = "홍랑";
  public const string Description = "광고 없는 고화질 동영상 플레이어";
  public const string Launcher = "HongrangiPlayer.exe";
  public const string Uninstaller = "HongrangiUninstall.exe";
  public const string VideoProgId = "HongrangiPlayer.Video";
  public const string AudioProgId = "HongrangiPlayer.Audio";
  public const string Capabilities = @"SOFTWARE\Clients\Media\HongrangiPlayer\Capabilities";
  // 홍랑이가 RegisteredApplications 에 썼던 Capabilities 경로 (정확히 같을 때만 정리)
  public static readonly string[] CapabilityPaths = { @"SOFTWARE\Clients\Media\HongrangiPlayer\Capabilities", @"SOFTWARE\HongrangiPlayer\Capabilities" };
  // 1.1 의 '기본앱 설정' 바로가기가 explorer.exe 로 열던 주소
  public static readonly string[] LegacySettingsArgs = {
    "ms-settings:defaultapps?registeredAppMachine=홍랑이 플레이어", "ms-settings:defaultapps?registeredAppMachine=HongrangiPlayer",
    "ms-settings:defaultapps?registeredAppUser=HongrangiPlayer", "ms-settings:defaultapps?registeredAppUser=홍랑이 플레이어" };
  public static readonly string[] Video = { "mp4", "mkv", "avi", "mov", "wmv", "flv", "webm", "m4v", "mpg", "mpeg", "ts", "m2ts", "mts", "3gp", "3g2", "ogv", "vob", "rm", "rmvb", "asf", "divx", "f4v", "mxf", "dav", "tp" };
  public static readonly string[] Audio = { "mp3", "flac", "m4a", "wav", "aac", "ogg", "opus", "wma", "ape", "alac", "mka" };
  public static string ShortcutName { get { return ListName + ".lnk"; } }
  // 같은 이름의 다른 프로그램 바로가기가 있을 때 쓰는 이름
  public static string AltShortcutName { get { return ListName + " (HongrangiPlayer).lnk"; } }
  // 1.5.0 이하가 만든 바로가기 이름 (올릴 때·제거할 때 정리만)
  public static string[] OldShortcutNames { get { return new[] { Name + ".lnk", Name + " (HongrangiPlayer).lnk" }; } }
  public static string LegacySettingsShortcutName { get { return Name + " 기본앱 설정.lnk"; } }
  public static string DefaultDir { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), Key); } }
  // 시험 모드(/NOREG + 환경 변수)에서만 바뀌는 경로
  public static string TestOldUserDir = null, TestUserDataDir = null;
  // 1.1 이하: 현재 사용자 설치 위치
  public static string OldUserDir { get { return TestOldUserDir ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Programs\" + Key); } }
  public static string UserDataDir { get { return TestUserDataDir ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), Key); } }
}

class UnsafePathException : Exception {
  public UnsafePathException(string path) : base("연결된 폴더(junction·심볼릭 링크)가 있어 안전을 위해 멈췄어요: " + path) { }
}

[ComImport, Guid("00021401-0000-0000-C000-000000000046")] class CShellLink { }

[ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("000214F9-0000-0000-C000-000000000046")]
interface IShellLinkW {
  void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder file, int cch, IntPtr fd, uint flags);
  void GetIDList(out IntPtr pidl);
  void SetIDList(IntPtr pidl);
  void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder name, int cch);
  void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string name);
  void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder dir, int cch);
  void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string dir);
  void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder args, int cch);
  void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string args);
  void GetHotkey(out short key);
  void SetHotkey(short key);
  void GetShowCmd(out int cmd);
  void SetShowCmd(int cmd);
  void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder path, int cch, out int index);
  void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string path, int index);
  void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string rel, uint reserved);
  void Resolve(IntPtr hwnd, uint flags);
  void SetPath([MarshalAs(UnmanagedType.LPWStr)] string file);
}

// 관리자 권한 설치 프로그램에서 플레이어를 '일반 권한'으로 띄우기: 바탕화면 셸(탐색기)에게 실행을 맡긴다
// (Microsoft 권장 방식: ShellWindows → 바탕화면 → IShellBrowser → IShellView → IShellDispatch2.ShellExecute)
[ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("6D5140C1-7436-11CE-8034-00AA006009FA")]
interface IComServiceProvider { [PreserveSig] int QueryService(ref Guid sid, ref Guid iid, [MarshalAs(UnmanagedType.IUnknown)] out object obj); }

[ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("000214E2-0000-0000-C000-000000000046")]
interface IShellBrowser {
  void GetWindow(out IntPtr hwnd);
  void ContextSensitiveHelp(int enter);
  void InsertMenusSB(IntPtr menu, IntPtr widths);
  void SetMenuSB(IntPtr menu, IntPtr res, IntPtr active);
  void RemoveMenusSB(IntPtr menu);
  void SetStatusTextSB(IntPtr text);
  void EnableModelessSB(int enable);
  void TranslateAcceleratorSB(IntPtr msg, ushort id);
  void BrowseObject(IntPtr pidl, uint flags);
  void GetViewStateStream(uint mode, out IntPtr stream);
  void GetControlWindow(uint id, out IntPtr hwnd);
  void SendControlMsg(uint id, uint msg, IntPtr w, IntPtr l, out IntPtr ret);
  void QueryActiveShellView(out IShellView view);
  void OnViewWindowActive(IShellView view);
  void SetToolbarItems(IntPtr buttons, uint count, uint flags);
}

[ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("000214E3-0000-0000-C000-000000000046")]
interface IShellView {
  void GetWindow(out IntPtr hwnd);
  void ContextSensitiveHelp(int enter);
  void TranslateAccelerator(IntPtr msg);
  void EnableModeless(int enable);
  void UIActivate(uint state);
  void Refresh();
  void CreateViewWindow(IntPtr prev, IntPtr settings, IntPtr browser, IntPtr rect, out IntPtr hwnd);
  void DestroyViewWindow();
  void GetCurrentInfo(IntPtr settings);
  void AddPropertySheetPages(uint reserved, IntPtr fn, IntPtr l);
  void SaveViewState();
  void SelectItem(IntPtr pidl, uint flags);
  void GetItemObject(uint item, ref Guid iid, [MarshalAs(UnmanagedType.IUnknown)] out object obj);
}

[ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99")]
interface ILinkPropertyStore {
  void GetCount(out uint c); void GetAt(uint i, out LinkPropKey k);
  void GetValue(ref LinkPropKey k, out LinkPropVariant v); void SetValue(ref LinkPropKey k, ref LinkPropVariant v); void Commit();
}
[StructLayout(LayoutKind.Sequential, Pack = 4)] struct LinkPropKey { public Guid Fmt; public uint Pid; }
[StructLayout(LayoutKind.Explicit)] struct LinkPropVariant { [FieldOffset(0)] public ushort Vt; [FieldOffset(8)] public IntPtr P; [FieldOffset(16)] public IntPtr Pad; }

static class Common {
  // Install and removal must never interleave file moves or registration.
  public static T WithUpdateLock<T>(Func<T> operation) {
    using (var mutex=new System.Threading.Mutex(false,@"Global\HongrangiPlayer.Update")) {
      bool taken=false;
      try {
        try { taken=mutex.WaitOne(0); } catch (System.Threading.AbandonedMutexException) { taken=true; }
        if (!taken) throw new IOException("틀음 설치 또는 제거가 진행 중입니다. 완료된 뒤 다시 시도해 주세요.");
        return operation();
      } finally { if (taken) mutex.ReleaseMutex(); }
    }
  }

  [DllImport("shell32.dll")] static extern void SHChangeNotify(int e, uint f, IntPtr a, IntPtr b);
  [DllImport("shlwapi.dll", CharSet = CharSet.Unicode)] static extern int AssocQueryString(int flags, int str, string assoc, string extra, StringBuilder outStr, ref uint outLen);

  public static RegistryKey Machine() { return RegistryKey.OpenBaseKey(RegistryHive.LocalMachine, RegistryView.Registry64); }
  public static RegistryKey User() { return RegistryKey.OpenBaseKey(RegistryHive.CurrentUser, RegistryView.Registry64); }

  public static void NotifyAssociations() { SHChangeNotify(0x08000000, 0, IntPtr.Zero, IntPtr.Zero); }   // SHCNE_ASSOCCHANGED

  public static bool PathEq(string a, string b) {
    if (string.IsNullOrEmpty(a) || string.IsNullOrEmpty(b)) return false;
    try { return string.Equals(Path.GetFullPath(a).TrimEnd('\\'), Path.GetFullPath(b).TrimEnd('\\'), StringComparison.OrdinalIgnoreCase); }
    catch { return false; }
  }

  public static bool Under(string path, string dir) {
    return path != null && path.StartsWith(dir.TrimEnd('\\') + "\\", StringComparison.OrdinalIgnoreCase);
  }

  // ── 연결 폴더(재분석 지점) 검사 ──────────────────────────────────────────
  // GetFileAttributes 는 경로의 마지막 요소가 링크면 링크 자신의 속성을 돌려준다 (대상이 없어도 검출됨)
  public static bool IsReparsePoint(string path) {
    try { return (File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0; }
    catch (FileNotFoundException) { return false; }
    catch (DirectoryNotFoundException) { return false; }
  }

  // root(포함)부터 target(포함)까지 이미 있는 경로 요소 중 연결이 하나라도 있으면 예외
  public static void EnsureNoReparse(string root, string target) {
    root = root.TrimEnd('\\');
    string full = Path.GetFullPath(target);
    if (!PathEq(full, root) && !Under(full, root)) throw new UnsafePathException(full);
    if (IsReparsePoint(root)) throw new UnsafePathException(root);
    string cur = root;
    foreach (var part in full.Substring(root.Length).Split(new[] { '\\' }, StringSplitOptions.RemoveEmptyEntries)) {
      cur = cur + "\\" + part;
      FileAttributes a;
      try { a = File.GetAttributes(cur); }
      catch (FileNotFoundException) { return; }
      catch (DirectoryNotFoundException) { return; }
      if ((a & FileAttributes.ReparsePoint) != 0) throw new UnsafePathException(cur);
    }
  }

  // ── 파일 이름(링크) 하나만 지우기 · 새 파일로 쓰기 ─────────────────────
  [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
  static extern SafeFileHandle CreateFileW(string name, uint access, uint share, IntPtr sa, uint disposition, uint flags, IntPtr template);
  [DllImport("kernel32.dll", SetLastError = true)]
  static extern bool SetFileInformationByHandle(SafeFileHandle h, int cls, ref uint info, uint size);
  [StructLayout(LayoutKind.Sequential, Pack = 4)]   // FILETIME 은 4바이트 정렬
  struct ByHandleInfo { public uint Attr; public long Created, Accessed, Written; public uint Volume, SizeHigh, SizeLow, Links, IndexHigh, IndexLow; }
  [DllImport("kernel32.dll", SetLastError = true)]
  static extern bool GetFileInformationByHandle(SafeFileHandle h, out ByHandleInfo info);

  // 파일 이름(하드링크) 하나만 지운다. 같은 내용을 공유하는 다른 이름의 내용·속성은 그대로 둔다.
  // 읽기 전용이어도 속성을 바꾸지 않고 지우며(Windows 10 1809+), 그게 안 되는 환경에서 하드링크가 여럿이면 지우지 않고 예외.
  public static void UnlinkFile(string path) {
    const uint DELETE = 0x00010000, FILE_READ_ATTRIBUTES = 0x80, SHARE_ALL = 7, OPEN_EXISTING = 3, OPEN_REPARSE_POINT = 0x00200000;
    bool done = false; bool readOnly = false; uint links = 1;
    using (var h = CreateFileW(path, DELETE | FILE_READ_ATTRIBUTES, SHARE_ALL, IntPtr.Zero, OPEN_EXISTING, OPEN_REPARSE_POINT, IntPtr.Zero)) {
      if (h.IsInvalid) { int err = Marshal.GetLastWin32Error(); if (err == 2 || err == 3) return; throw new Win32Exception(err, "파일을 열 수 없음: " + path); }
      uint flags = 0x1 | 0x2 | 0x10;   // DELETE | POSIX_SEMANTICS | IGNORE_READONLY_ATTRIBUTE
      done = SetFileInformationByHandle(h, 21 /* FileDispositionInfoEx */, ref flags, 4);
      if (!done) {
        ByHandleInfo info;
        if (GetFileInformationByHandle(h, out info)) { readOnly = (info.Attr & 1) != 0; links = info.Links; }
      }
    }
    if (done) return;
    if (!readOnly) { File.Delete(path); return; }
    if (links > 1) throw new IOException("다른 경로와 내용을 공유하는 읽기 전용 파일이라 지우지 않음: " + path);
    File.SetAttributes(path, FileAttributes.Normal); File.Delete(path);   // 이 이름뿐인 파일: 속성을 바꿔도 다른 곳에 영향 없음
  }

  // 기존 파일에 덧쓰지 않고 새 파일로 쓴다 (root 를 주면 연결 폴더 검사도)
  public static void WriteFileFresh(string root, string path, byte[] data) {
    if (root != null) EnsureNoReparse(root, path);
    if (File.Exists(path) || IsReparsePoint(path)) UnlinkFile(path);
    using (var fs = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None)) fs.Write(data, 0, data.Length);
  }
  public static void WriteTextFresh(string root, string path, string text) {
    var enc = new UTF8Encoding(true); var pre = enc.GetPreamble(); var body = enc.GetBytes(text);
    var all = new byte[pre.Length + body.Length]; Buffer.BlockCopy(pre, 0, all, 0, pre.Length); Buffer.BlockCopy(body, 0, all, pre.Length, body.Length);
    WriteFileFresh(root, path, all);
  }
  public static void WriteLinesFresh(string root, string path, IEnumerable<string> lines) {
    var sb = new StringBuilder(); foreach (var l in lines) sb.Append(l).Append("\r\n");
    WriteTextFresh(root, path, sb.ToString());
  }

  // 연결은 따라가지 않고 링크 자신만 지우는 재귀 삭제 (사용자 데이터 폴더 삭제용)
  public static void SafeDeleteTree(string path, List<string> fail) {
    if (IsReparsePoint(path)) { try { Directory.Delete(path, false); } catch (Exception e) { fail.Add(path + ": " + e.Message); } return; }
    if (!Directory.Exists(path)) return;
    foreach (var f in Directory.GetFiles(path)) {
      try { UnlinkFile(f); } catch (Exception e) { fail.Add(f + ": " + e.Message); }
    }
    foreach (var d in Directory.GetDirectories(path)) SafeDeleteTree(d, fail);
    try { Directory.Delete(path, false); } catch (Exception e) { fail.Add(path + ": " + e.Message); }
  }

  // 연결 폴더 안으로는 들어가지 않는 파일 목록 (연결 자체는 links 에 담는다)
  public static List<string> FilesNoReparse(string dir, List<string> links) {
    var list = new List<string>();
    foreach (var f in Directory.GetFiles(dir)) { if (IsReparsePoint(f)) links.Add(f); else list.Add(f); }
    foreach (var d in Directory.GetDirectories(dir)) { if (IsReparsePoint(d)) links.Add(d); else list.AddRange(FilesNoReparse(d, links)); }
    return list;
  }

  public static void RemoveEmptyDirs(string dir) {
    foreach (var d in Directory.GetDirectories(dir)) if (!IsReparsePoint(d)) RemoveEmptyDirs(d);
    try { if (!IsReparsePoint(dir) && Directory.GetFileSystemEntries(dir).Length == 0) Directory.Delete(dir, false); } catch { }
  }

  public static string Sha256(string file) {
    using (var s = File.OpenRead(file)) using (var h = SHA256.Create()) return BitConverter.ToString(h.ComputeHash(s)).Replace("-", "").ToLowerInvariant();
  }

  public static bool SameContent(string a, string b) {
    try { var fa = new FileInfo(a); var fb = new FileInfo(b); return fa.Exists && fb.Exists && fa.Length == fb.Length && Sha256(a) == Sha256(b); }
    catch { return false; }
  }

  // ── 레지스트리 ──────────────────────────────────────────────────────────
  static void DeleteTree(RegistryKey root, string path, List<string> fail) {
    try { root.DeleteSubKeyTree(path, false); } catch (Exception e) { fail.Add(path + ": " + e.Message); return; }
    try { using (var k = root.OpenSubKey(path)) if (k != null) fail.Add(path + ": 지운 뒤에도 남아 있음"); } catch { }
  }
  static void DeleteValue(RegistryKey root, string path, string name, List<string> fail) {
    try {
      using (var k = root.OpenSubKey(path, true)) {
        if (k == null) return;
        k.DeleteValue(name, false);
        if (k.GetValue(name) != null) fail.Add(path + " [" + name + "]: 지운 뒤에도 남아 있음");
      }
    } catch (Exception e) { fail.Add(path + " [" + name + "]: " + e.Message); }
  }

  // 레지스트리 경로 비교용 정규화: 앞뒤 공백·따옴표·역슬래시, 하이브 접두사, 대소문자
  public static string NormKeyPath(string v) {
    if (v == null) return "";
    v = v.Trim().Trim('"').Replace('/', '\\').Trim('\\');
    foreach (var pre in new[] { "HKEY_LOCAL_MACHINE\\", "HKLM\\", "HKEY_CURRENT_USER\\", "HKCU\\" })
      if (v.StartsWith(pre, StringComparison.OrdinalIgnoreCase)) { v = v.Substring(pre.Length); break; }
    while (v.Contains("\\\\")) v = v.Replace("\\\\", "\\");
    return v.ToLowerInvariant();
  }
  public static bool IsOurCapabilityPath(string v) {
    string n = NormKeyPath(v);
    foreach (var p in Product.CapabilityPaths) if (n == NormKeyPath(p)) return true;
    return false;
  }

  // 홍랑이 플레이어가 만든 등록만 지우고, 지우지 못한 항목을 돌려준다
  public static List<string> RemoveRegistration(RegistryKey root) {
    var fail = new List<string>();
    DeleteTree(root, @"SOFTWARE\Classes\" + Product.VideoProgId, fail);
    DeleteTree(root, @"SOFTWARE\Classes\" + Product.AudioProgId, fail);
    DeleteTree(root, @"SOFTWARE\Classes\Applications\" + Product.Launcher, fail);
    DeleteTree(root, @"SOFTWARE\Classes\Applications\" + Product.Name + ".exe", fail);   // 1.1 이하
    foreach (var e in Product.Video) DeleteValue(root, @"SOFTWARE\Classes\." + e + @"\OpenWithProgids", Product.VideoProgId, fail);
    foreach (var e in Product.Audio) DeleteValue(root, @"SOFTWARE\Classes\." + e + @"\OpenWithProgids", Product.AudioProgId, fail);
    DeleteTree(root, @"SOFTWARE\Clients\Media\" + Product.Key, fail);
    // 이름이 달라도(예: 예전의 '홍랑이 플레이어') 값이 홍랑이 Capabilities 경로와 정확히 같을 때만 지운다
    try {
      using (var k = root.OpenSubKey(@"SOFTWARE\RegisteredApplications", false)) {
        if (k != null) foreach (var n in k.GetValueNames())
          if (IsOurCapabilityPath(k.GetValue(n) as string)) DeleteValue(root, @"SOFTWARE\RegisteredApplications", n, fail);
      }
    } catch (Exception e) { fail.Add(@"SOFTWARE\RegisteredApplications: " + e.Message); }
    DeleteTree(root, @"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\" + Product.Launcher, fail);
    DeleteTree(root, @"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\" + Product.Name + ".exe", fail);
    DeleteTree(root, @"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\" + Product.Key, fail);
    return fail;
  }

  // 이전 컴퓨터 전체 설치 위치 (제거 항목에 적힌 것)
  public static string PreviousMachineInstall() {
    try {
      using (var m = Machine()) using (var k = m.OpenSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\" + Product.Key))
        return k == null ? null : k.GetValue("InstallLocation") as string;
    } catch { return null; }
  }

  static void Set(RegistryKey root, string path, string name, object value) {
    using (var k = root.CreateSubKey(path)) {
      if (value is int) k.SetValue(name ?? "", value, RegistryValueKind.DWord);
      else if (value == null) { try { k.SetValue(name, new byte[0], RegistryValueKind.None); } catch { k.SetValue(name, "", RegistryValueKind.String); } }
      else k.SetValue(name ?? "", value, RegistryValueKind.String);
    }
  }

  // 데스크톱 동영상 플레이어에서 흔한 방식: 컴퓨터 전체(HKLM) 등록 → 설정 > 기본 앱 목록과 '연결 프로그램'에 표시
  public static void Register(string dir, long sizeKb) {
    string exe = Path.Combine(dir, Product.Launcher);
    string cmd = "\"" + exe + "\" \"%1\"";
    string icon = "\"" + exe + "\",0";
    using (var m = Machine()) {
      foreach (var p in new[] { new[] { Product.VideoProgId, Product.ListName + " 동영상" }, new[] { Product.AudioProgId, Product.ListName + " 오디오" } }) {
        string c = @"SOFTWARE\Classes\" + p[0];
        Set(m, c, "", p[1]);
        Set(m, c, "FriendlyTypeName", p[1]);
        Set(m, c + @"\DefaultIcon", "", icon);
        Set(m, c + @"\shell", "", "open");
        Set(m, c + @"\shell\open", "FriendlyAppName", Product.ListName);
        Set(m, c + @"\shell\open", "MultiSelectModel", "Player");   // 여러 파일을 골라 열어도 메뉴가 사라지지 않게
        Set(m, c + @"\shell\open\command", "", cmd);
        Set(m, c + @"\Application", "AppUserModelID", Product.Key);
        Set(m, c + @"\Application", "ApplicationName", Product.ListName);
        Set(m, c + @"\Application", "ApplicationIcon", icon);
        Set(m, c + @"\Application", "ApplicationCompany", Product.Publisher);
        Set(m, c + @"\Application", "ApplicationDescription", Product.Description);
      }
      string app = @"SOFTWARE\Classes\Applications\" + Product.Launcher;
      Set(m, app, "FriendlyAppName", Product.ListName);
      Set(m, app + @"\DefaultIcon", "", icon);
      Set(m, app + @"\shell\open", "MultiSelectModel", "Player");
      Set(m, app + @"\shell\open\command", "", cmd);
      foreach (var e in Product.Video) Set(m, app + @"\SupportedTypes", "." + e, "");
      foreach (var e in Product.Audio) Set(m, app + @"\SupportedTypes", "." + e, "");

      string client = @"SOFTWARE\Clients\Media\" + Product.Key;
      Set(m, client, "", Product.ListName);
      Set(m, client + @"\DefaultIcon", "", icon);
      Set(m, client + @"\shell\open\command", "", "\"" + exe + "\"");
      Set(m, Product.Capabilities, "ApplicationName", Product.ListName);
      Set(m, Product.Capabilities, "ApplicationDescription", Product.Description);
      Set(m, Product.Capabilities, "ApplicationIcon", icon);
      foreach (var e in Product.Video) {
        Set(m, Product.Capabilities + @"\FileAssociations", "." + e, Product.VideoProgId);
        Set(m, @"SOFTWARE\Classes\." + e + @"\OpenWithProgids", Product.VideoProgId, null);
      }
      foreach (var e in Product.Audio) {
        Set(m, Product.Capabilities + @"\FileAssociations", "." + e, Product.AudioProgId);
        Set(m, @"SOFTWARE\Classes\." + e + @"\OpenWithProgids", Product.AudioProgId, null);
      }
      Set(m, @"SOFTWARE\RegisteredApplications", Product.Key, Product.Capabilities);

      string ap = @"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\" + Product.Launcher;
      Set(m, ap, "", exe);
      Set(m, ap, "Path", dir);

      string un = @"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\" + Product.Key;
      string uninst = "\"" + Path.Combine(dir, Product.Uninstaller) + "\"";
      Set(m, un, "DisplayName", Product.ListName);
      Set(m, un, "DisplayVersion", Product.Version);
      Set(m, un, "Publisher", Product.Publisher);
      Set(m, un, "DisplayIcon", exe + ",0");
      Set(m, un, "InstallLocation", dir);
      Set(m, un, "InstallDate", DateTime.Now.ToString("yyyyMMdd"));
      Set(m, un, "UninstallString", uninst);
      Set(m, un, "QuietUninstallString", uninst + " /S");
      Set(m, un, "Comments", Product.Description);
      Set(m, un, "NoModify", 1);
      Set(m, un, "NoRepair", 1);
      Set(m, un, "EstimatedSize", (int)Math.Min(int.MaxValue, sizeKb));
    }
    NotifyAssociations();
  }

  // 이 계정에서 Windows 가 실제로 고르는 실행 파일 (HKCU 가 HKLM 보다 앞섬)
  public static string EffectiveExecutable(string progId) {
    var sb = new StringBuilder(1024); uint n = 1024;
    int hr = AssocQueryString(0, 2 /* ASSOCSTR_EXECUTABLE */, progId, "open", sb, ref n);
    return hr == 0 ? sb.ToString() : string.Format("오류 0x{0:X8}", hr);
  }

  // ── 바로가기 ───────────────────────────────────────────────────────────
  public static void CreateShortcut(string lnk, string target, string workDir, string description, string aumid) {
    var link = (IShellLinkW)new CShellLink();
    try {
      link.SetPath(target);
      link.SetWorkingDirectory(workDir);
      link.SetDescription(description);
      link.SetIconLocation(target, 0);
      if (aumid != null) {
        var store = (ILinkPropertyStore)link;
        var key = new LinkPropKey { Fmt = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"), Pid = 5 };
        var v = new LinkPropVariant { Vt = 31, P = Marshal.StringToCoTaskMemUni(aumid) };
        try { store.SetValue(ref key, ref v); store.Commit(); } finally { Marshal.FreeCoTaskMem(v.P); }
      }
      Directory.CreateDirectory(Path.GetDirectoryName(lnk));
      ((IPersistFile)link).Save(lnk, true);
    } finally { Marshal.ReleaseComObject(link); }
  }

  // 바로가기의 대상과 인수 읽기. 읽지 못하면 false
  public static bool ReadShortcut(string lnk, out string target, out string args) {
    target = null; args = null;
    try {
      var link = (IShellLinkW)new CShellLink();
      try {
        ((IPersistFile)link).Load(lnk, 0);
        var t = new StringBuilder(1024); link.GetPath(t, t.Capacity, IntPtr.Zero, 0x4 /* SLGP_RAWPATH */);
        var a = new StringBuilder(2048); link.GetArguments(a, a.Capacity);
        target = Environment.ExpandEnvironmentVariables(t.ToString()); args = a.ToString();
        return target.Length > 0;
      } finally { Marshal.ReleaseComObject(link); }
    } catch { return false; }
  }

  // 홍랑이 제품 실행 파일(정확한 경로)을 가리키거나, 1.1 '기본앱 설정' 바로가기와 대상·인수가 정확히 같을 때만 지운다.
  // 다른 프로그램을 가리키거나 읽을 수 없는 바로가기는 이름이 같아도 남기고 notes 에 적는다.
  public static void RemoveOurShortcut(string lnk, IEnumerable<string> productExes, List<string> notes) {
    if (!File.Exists(lnk)) return;
    string target, args;
    if (!ReadShortcut(lnk, out target, out args)) { notes.Add("읽을 수 없어 남긴 바로가기: " + lnk); return; }
    bool ours = false;
    foreach (var exe in productExes) if (PathEq(target, exe)) { ours = true; break; }
    if (!ours && string.Equals(Path.GetFileName(lnk), Product.LegacySettingsShortcutName, StringComparison.OrdinalIgnoreCase)
        && string.Equals(Path.GetFileName(target), "explorer.exe", StringComparison.OrdinalIgnoreCase)
        && PathEq(Path.GetDirectoryName(target), Environment.GetFolderPath(Environment.SpecialFolder.Windows))) {
      string a = (args ?? "").Trim().Trim('"');
      try { a = Uri.UnescapeDataString(a); } catch { }
      foreach (var known in Product.LegacySettingsArgs) if (string.Equals(a, known, StringComparison.OrdinalIgnoreCase)) { ours = true; break; }
    }
    if (!ours) { notes.Add("다른 대상이라 남긴 바로가기: " + lnk + " → " + target + (string.IsNullOrEmpty(args) ? "" : " " + args)); return; }
    try { UnlinkFile(lnk); } catch (Exception e) { notes.Add("지우지 못한 바로가기: " + lnk + " (" + e.Message + ")"); }
  }

  // 홍랑이 바로가기 만들기: 그 자리에 무엇이든 이미 있으면(남겨 둔 다른 프로그램 바로가기, 읽을 수 없는 파일 등) 덮어쓰지 않고
  // 다른 이름(AltShortcutName)으로 만든다. 둘 다 차 있으면 만들지 않고 null.
  public static string PlaceShortcut(string dir, string target, string workDir, string description, string aumid, List<string> notes) {
    foreach (var name in new[] { Product.ShortcutName, Product.AltShortcutName }) {
      string lnk = Path.Combine(dir, name);
      if (File.Exists(lnk) || Directory.Exists(lnk) || IsReparsePoint(lnk)) { notes.Add("이미 있는 바로가기를 보존하고 다른 이름을 씀: " + lnk); continue; }
      CreateShortcut(lnk, target, workDir, description, aumid);
      return lnk;
    }
    notes.Add("같은 이름의 바로가기가 모두 있어 만들지 않음: " + dir);
    return null;
  }

  // 정리할 자리: 지금 이름 두 개 + 1.5.0 이하 이름 두 개, 공용·사용자별 시작 메뉴와 바탕화면
  public static IEnumerable<string> ShortcutLocations() {
    var names = new List<string> { Product.ShortcutName, Product.AltShortcutName };
    names.AddRange(Product.OldShortcutNames);
    foreach (var name in names) {
      yield return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.CommonPrograms), name);
      yield return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.CommonDesktopDirectory), name);
      yield return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), name);
      yield return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), name);
    }
    yield return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), Product.LegacySettingsShortcutName);
  }

  // 홍랑이 실행 파일로 인정하는 정확한 경로들 (바로가기 판별용)
  public static List<string> ProductExes(params string[] installDirs) {
    var list = new List<string>();
    string old = Product.OldUserDir;
    list.Add(Path.Combine(old, Product.Name + ".exe"));       // 1.1 실행기
    list.Add(Path.Combine(old, "HongrangiPlayer.exe"));       // 1.1 엔진 이름
    list.Add(Path.Combine(old, "HongrangiDefault.exe"));      // 1.1 기본앱 도우미
    foreach (var d in installDirs) if (!string.IsNullOrEmpty(d)) list.Add(Path.Combine(d, Product.Launcher));
    return list;
  }

  // ── 일반 권한으로 실행 ──────────────────────────────────────────────────
  // 바탕화면 셸의 IShellDispatch2.ShellExecute 로 실행하면 탐색기(로그인한 사용자, 일반 권한)가 띄운다. 실패 이유를 돌려준다(성공 시 null)
  public static string ShellExecuteAsDesktopUser(string file, string args, string dir) {
    try {
      Type shellType = Type.GetTypeFromProgID("Shell.Application");
      object shell = Activator.CreateInstance(shellType);
      object windows = shellType.InvokeMember("Windows", System.Reflection.BindingFlags.InvokeMethod, null, shell, null);
      var mods = new System.Reflection.ParameterModifier(5); mods[0] = true; mods[1] = true; mods[3] = true;
      var fwArgs = new object[] { 0 /* CSIDL_DESKTOP */, null, 8 /* SWC_DESKTOP */, 0, 1 /* SWFO_NEEDDISPATCH */ };
      object desktop = windows.GetType().InvokeMember("FindWindowSW", System.Reflection.BindingFlags.InvokeMethod, null, windows, fwArgs, new[] { mods }, null, null);
      if (desktop == null) return "바탕화면 셸을 찾지 못함";
      Guid sidTopLevel = new Guid("4C96BE40-915C-11CF-99D3-00AA004AE837"), iidBrowser = typeof(IShellBrowser).GUID;
      object o;
      int hr = ((IComServiceProvider)desktop).QueryService(ref sidTopLevel, ref iidBrowser, out o);
      if (hr != 0 || o == null) return string.Format("셸 브라우저 없음 0x{0:X8}", hr);
      IShellView view; ((IShellBrowser)o).QueryActiveShellView(out view);
      Guid iidDispatch = new Guid("00020400-0000-0000-C000-000000000046");
      object background; view.GetItemObject(0 /* SVGIO_BACKGROUND */, ref iidDispatch, out background);
      object app = background.GetType().InvokeMember("Application", System.Reflection.BindingFlags.GetProperty, null, background, null);
      app.GetType().InvokeMember("ShellExecute", System.Reflection.BindingFlags.InvokeMethod, null, app, new object[] { file, args ?? "", dir ?? "", "open", 1 });
      return null;
    } catch (Exception e) {
      while (e is System.Reflection.TargetInvocationException && e.InnerException != null) e = e.InnerException;   // 실제 원인(COM 오류 등)을 보여 준다
      return e.GetType().Name + ": " + e.Message + (e is COMException ? string.Format(" (0x{0:X8})", ((COMException)e).ErrorCode) : "");
    }
  }

  // ── 실행 중인 플레이어 ──────────────────────────────────────────────────
  // 이 폴더에서 실행 중인 홍랑이 플레이어만 닫는다. 정상 종료를 먼저 시도해 재생 위치가 저장되게
  public static List<Process> RunningIn(params string[] dirs) {
    var list = new List<Process>();
    int self = Process.GetCurrentProcess().Id;
    var products = new HashSet<string>(StringComparer.OrdinalIgnoreCase) {
      Product.Launcher, "HongrangiEngine.exe", "HongrangiPicker.exe", "HongrangiCut.exe", Product.Name + ".exe"
    };
    foreach (var p in Process.GetProcesses()) {
      bool keep = false;
      try {
        if (p.Id == self) continue;
        string path = p.MainModule.FileName;
        if (!products.Contains(Path.GetFileName(path))) continue;
        foreach (var d in dirs) {
          if (d != null && PathEq(Path.GetDirectoryName(path), d)) {
            list.Add(p); keep = true; break;
          }
        }
      } catch { }
      finally { if (!keep) p.Dispose(); }
    }
    return list;
  }

  // Give the engine time to save its position. Abort the update on a busy file.
  public static void CloseAll(List<Process> procs) {
    try {
      foreach (var p in procs) try { p.CloseMainWindow(); } catch { }
      foreach (var p in procs) {
        try {
          if (!p.WaitForExit(8000)) throw new IOException("틀음이 아직 열려 있습니다. 플레이어와 파일 선택 창을 닫은 뒤 다시 시도하세요.");
        } catch (InvalidOperationException) { }
      }
    } finally { foreach (var p in procs) p.Dispose(); }
  }

  // ── 설치 목록(install.lst)에 적힌 파일만 지우기 ─────────────────────────
  // 목록 밖의 파일은 남기고, 연결 폴더를 거치는 경로는 지우지 않고 skipped 에 적는다
  // Refuse a partial or unrelated installation. Only a validated manifest can
  // authorize replacement. Never infer ownership from the file name alone.
  public static HashSet<string> InstallationFiles(string dir) {
    var files = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    string ini = Path.Combine(dir, "installed.ini"), list = Path.Combine(dir, "install.lst");
    string warning = "기존 설치 정보를 확인할 수 없습니다. 원래 파일을 보존했습니다. 다른 폴더에 설치하거나 설치 정보를 복구해 주세요.";
    foreach (string name in new[] { "installed.ini", "install.lst", "setup.log" }) {
      string target = Path.Combine(dir, name);
      EnsureNoReparse(dir, target);
      if (Directory.Exists(target)) throw new IOException(warning);
    }
    if (!File.Exists(ini) && !File.Exists(list) && !File.Exists(Path.Combine(dir, "setup.log"))) return files;
    if (!File.Exists(ini) || !File.Exists(list) || new FileInfo(ini).Length > 65536 || new FileInfo(list).Length > 524288)
      throw new InvalidDataException(warning);
    var header = File.ReadAllLines(ini, Encoding.UTF8);
    Version version;
    if (header.Length < 2 ||
        (header[0] != "[" + Product.ListName + "]" && header[0] != "[" + Product.Name + "]" && header[0] != "[" + Product.Key + "]") ||
        !header[1].StartsWith("version=", StringComparison.OrdinalIgnoreCase) ||
        !Version.TryParse(header[1].Substring(8), out version))
      throw new InvalidDataException(warning);
    foreach (string raw in File.ReadAllLines(list, Encoding.UTF8)) {
      if (string.IsNullOrWhiteSpace(raw)) continue;
      string name = raw.Replace('/', '\\');
      string full = Path.GetFullPath(Path.Combine(dir, name));
      if (Path.IsPathRooted(name) || name.Contains(":") || !Under(full, dir) ||
          !string.Equals(full, Path.Combine(dir, name), StringComparison.OrdinalIgnoreCase) || !files.Add(name))
        throw new InvalidDataException(warning);
    }
    foreach (string item in new[] { Product.Launcher, Product.Uninstaller, "HongrangiEngine.exe", "installed.ini", "install.lst", "setup.log" })
      if (!files.Contains(item)) throw new InvalidDataException(warning);
    return files;
  }

  public static void RemoveListedFiles(string dir, string except, IEnumerable<string> files, List<string> skipped) {
    if (IsReparsePoint(dir)) { skipped.Add(dir + " 연결 폴더는 지우지 않습니다"); return; }
    var dirs = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    foreach (var rel in files) {
      if (rel.Trim().Length == 0) continue;
      string full;
      try { full = Path.GetFullPath(Path.Combine(dir, rel)); } catch { continue; }
      if (!Under(full, dir)) { skipped.Add(rel + ": 설치 폴더 밖"); continue; }
      if (except != null && string.Equals(full, except, StringComparison.OrdinalIgnoreCase)) continue;
      try { EnsureNoReparse(dir, full); }
      catch (UnsafePathException e) { skipped.Add(rel + ": " + e.Message); continue; }
      try { if (File.Exists(full)) UnlinkFile(full); }   // 이 이름만 지움: 하드링크로 이어진 바깥 파일은 그대로
      catch (Exception e) { skipped.Add(rel + ": " + e.Message); }
      for (string d = Path.GetDirectoryName(full); d != null && Under(d, dir); d = Path.GetDirectoryName(d)) dirs.Add(d);
    }
    var sorted = new List<string>(dirs); sorted.Sort((a, b) => b.Length.CompareTo(a.Length));
    foreach (var d in sorted) try { if (Directory.Exists(d) && !IsReparsePoint(d) && Directory.GetFileSystemEntries(d).Length == 0) Directory.Delete(d, false); } catch { }
  }
}
