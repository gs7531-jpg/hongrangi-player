// 틀음 설치 프로그램 (틀음-<버전>-설치.exe)
// · C:\Program Files\HongrangiPlayer 에 모든 사용자용으로 설치 (관리자 승인 1번)
// · Windows 등록은 컴퓨터 전체(HKLM) 방식 → 설정 > 기본 앱 목록과 '연결 프로그램'에 표시
// · 1.1 이하(현재 사용자 설치)에서 올리면: 이어보기·최근 목록·내 설정을 복사해 내용까지 확인한 뒤,
//   배포 때와 내용이 같은 제품 파일과 확인된 원본만 지운다. 사용자가 바꾸거나 만든 파일은 남긴다.
// · 설치 폴더나 그 안에 연결 폴더(junction·심볼릭 링크)가 있으면 아무것도 쓰거나 지우지 않고 멈춘다
// · 설치 후 이 계정에서 Windows 가 실제로 고르는 실행 파일을 확인한다 (HKCU 의 예전 등록이 HKLM 보다 앞서므로)
// · 조용히 설치: /S [/D=폴더] [/NODESKTOP] [/LAUNCH]   종료 코드 0 성공 / 2 성공(확인 필요 항목 있음) / 1 실패
//   시험용: /NOREG = 등록·바로가기 생략 (+ 환경 변수 HONGRANGI_TEST_OLDDIR / HONGRANGI_TEST_USERDATA 로 이관 경로 대체)
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("틀음 설치")]
[assembly: AssemblyProduct("틀음")]
[assembly: AssemblyDescription("틀음 동영상 플레이어 설치 프로그램")]
[assembly: AssemblyCompany("홍랑")]
[assembly: AssemblyCopyright("틀음 · mpv 엔진 기반 (GPLv2+)")]
[assembly: AssemblyVersion("1.6.0.0")]
[assembly: AssemblyFileVersion("1.6.0.0")]

class SetupOptions {
  public string Dir = Product.DefaultDir;
  public bool Desktop = true, Launch = true, Silent, NoReg;
}

class SetupResult {
  public readonly List<string> Warnings = new List<string>();   // 사용자에게 보여 줄 확인 필요 항목
  public readonly List<string> Log = new List<string>();
  public readonly List<string> LegacyKept = new List<string>();
  public string LegacyDir;
  public void Add(string line) { Log.Add(DateTime.Now.ToString("HH:mm:ss") + "  " + line); }
  public void Warn(string line) { Warnings.Add(line); Add("확인 필요: " + line); }
}

// Stage the entire payload on the destination volume. A sharing violation
// during replacement must leave the old files usable. Do not remove files
// that are not part of this payload, even if a stale list mentions them.
sealed class FileUpdate : IDisposable {
  readonly string root, work;
  readonly SetupResult report;
  readonly HashSet<string> owned;
  readonly List<string> temporary = new List<string>();
  readonly List<string> placed = new List<string>();
  readonly List<string> saved = new List<string>();
  readonly List<string> created = new List<string>();
  bool preserve, complete;

  public FileUpdate(string dir, HashSet<string> old, SetupResult result) {
    root=dir; owned=old; report=result;
    CreateDirectory(dir);
    work=Path.Combine(root, ".teureum-" + Guid.NewGuid().ToString("N").Substring(0,16));
    if (Directory.Exists(work) || File.Exists(work)) throw new IOException("임시 설치 폴더를 만들지 못했습니다.");
    CreateDirectory(work);
  }

  void CreateDirectory(string folder) {
    Common.EnsureNoReparse(root,folder);
    if (!Directory.Exists(folder)) {
      if (!Common.PathEq(root,folder)) CreateDirectory(Path.GetDirectoryName(folder));
      Directory.CreateDirectory(folder);
      created.Add(folder);
    }
    Common.EnsureNoReparse(root,folder);
  }
  string Temp(string area, string rel) {
    string dest=Path.Combine(work,area,rel);
    Common.EnsureNoReparse(root,dest);
    CreateDirectory(Path.GetDirectoryName(dest));
    if (File.Exists(dest)) throw new IOException("설치 파일이 중복되었습니다.");
    temporary.Add(dest);
    return dest;
  }
  public string Stage(string rel) { return Temp("ready",rel); }
  public void Apply(List<string> names, Action<int,string> progress) {
    try {
      foreach (string rel in names) {
        string target=Path.Combine(root,rel), incoming=Path.Combine(work,"ready",rel);
        CreateDirectory(Path.GetDirectoryName(target));
        Common.EnsureNoReparse(root,incoming);
        Common.EnsureNoReparse(root,target);
        if (File.Exists(target)) {
          if (!owned.Contains(rel)) throw new IOException("이전에 설치한 파일과 이름이 겹칩니다. " + rel);
          string backup=Temp("previous",rel);
          File.Move(target,backup);
          saved.Add(rel);
        }
        Common.EnsureNoReparse(root,target);
        File.Move(incoming,target);
        placed.Add(rel);
        progress(58 + 17 * placed.Count / names.Count, "파일 적용 중  " + rel);
      }
      complete=true;
    } catch (Exception error) {
      for (int i=placed.Count-1;i>=0;i--) {
        string rel=placed[i];
        TryRestore(Path.Combine(root,rel),Path.Combine(work,"ready",rel));
      }
      for (int i=saved.Count-1;i>=0;i--) {
        string rel=saved[i];
        TryRestore(Path.Combine(work,"previous",rel),Path.Combine(root,rel));
      }
      if (preserve) throw new IOException("복구가 끝나지 않았습니다. 이전 파일을 확인하세요.\n" + work + "\n" + error.Message,error);
      throw new IOException("파일을 교체할 수 없어 설치 전 상태로 되돌렸습니다. 다른 프로그램에서 사용 중인 파일을 닫고 다시 시도하세요.\n" + error.Message,error);
    }
  }
  void TryRestore(string from, string to) {
    try {
      Common.EnsureNoReparse(root,from);
      Common.EnsureNoReparse(root,to);
      File.Move(from,to);
    } catch { preserve=true; }
  }
  public void Dispose() {
    if (preserve) return;
    // Only remove names created or moved by this transaction. Leave an
    // unexpected extra file in place, including inside the staging directory.
    foreach (string path in temporary) {
      try {
        Common.EnsureNoReparse(root,path);
        if (File.Exists(path)) Common.UnlinkFile(path);
      } catch (Exception ex) { report.Warn("임시 파일을 정리하지 못했습니다. " + path + " " + ex.Message); }
    }
    for (int i=created.Count-1;i>=0;i--) {
      string dir=created[i];
      if (complete && !Common.PathEq(dir,work) && !Common.Under(dir,work)) continue;
      try {
        Common.EnsureNoReparse(root,dir);
        if (Directory.Exists(dir) && Directory.GetFileSystemEntries(dir).Length==0) Directory.Delete(dir,false);
      } catch (Exception ex) { report.Warn("빈 폴더를 정리하지 못했습니다. " + dir + " " + ex.Message); }
    }
  }
}

static class Installer {
  // 설치 폴더는 항상 ...\HongrangiPlayer 로 끝나게 (드라이브 루트나 Program Files 자체를 고르면 그 아래에 만든다)
  public static string NormalizeDir(string d) {
    d = Path.GetFullPath(d.Trim().Trim('"')).TrimEnd('\\');
    if (!string.Equals(Path.GetFileName(d), Product.Key, StringComparison.OrdinalIgnoreCase)) d = Path.Combine(d, Product.Key);
    return d;
  }

  public static List<Process> Running(string dir) { return Common.RunningIn(dir, Product.OldUserDir); }

  // 사용자가 .mp4 기본 앱으로 홍랑이 플레이어를 이미 골랐는지 (Windows 의 사용자 선택 기록을 읽기만 함)
  public static bool Mp4IsOurs() {
    try {
      using (var k = Microsoft.Win32.Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.mp4\UserChoice"))
        return k != null && string.Equals(k.GetValue("ProgId") as string, Product.VideoProgId, StringComparison.OrdinalIgnoreCase);
    } catch { return false; }
  }

  // ── 1.1 이하 현재 사용자 설치 정리 ──────────────────────────────────────
  // 배포했던 파일 목록(상대 경로 + SHA-256): 빌드 때 1.0.0·1.1.0 배포본에서 만들어 넣는다
  static HashSet<string> LegacyManifest() {
    var set = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("legacy.lst"))
    using (var r = new StreamReader(s, Encoding.UTF8)) {
      string line; while ((line = r.ReadLine()) != null) if (line.Trim().Length > 0) set.Add(line.Trim());
    }
    return set;
  }

  // 엔진이 만든 캐시(셰이더) 파일은 다시 만들어지므로 지워도 된다
  static bool IsGeneratedCache(string rel) {
    rel = rel.ToLowerInvariant();
    return rel.StartsWith(@"portable_config\cache\") && (Path.GetFileName(rel).StartsWith("shader_") || Path.GetFileName(rel).StartsWith("icc_"));
  }

  // 이어보기·최근 목록·내 설정 복사 후 내용 확인. 복사가 하나라도 실패하면 false (그러면 원본은 하나도 지우지 않음)
  static bool MigrateOldUserData(string old, string dst, HashSet<string> verifiedSources, SetupResult r) {
    string pc = Path.Combine(old, "portable_config");
    var items = new List<string[]>();
    string wl = Path.Combine(pc, "watch_later");
    if (Directory.Exists(wl) && !Common.IsReparsePoint(wl)) foreach (var f in Directory.GetFiles(wl)) items.Add(new[] { f, Path.Combine(dst, "watch_later", Path.GetFileName(f)) });
    foreach (var n in new[] { "recent.json", "user.conf" }) if (File.Exists(Path.Combine(pc, n))) items.Add(new[] { Path.Combine(pc, n), Path.Combine(dst, n) });
    foreach (var it in items) {
      try {
        if (Common.IsReparsePoint(it[0])) { r.Add("이관 건너뜀(연결 파일): " + it[0]); continue; }
        if (!File.Exists(it[1])) { Directory.CreateDirectory(Path.GetDirectoryName(it[1])); File.Copy(it[0], it[1]); }
        if (Common.SameContent(it[0], it[1])) verifiedSources.Add(it[0]);
        else r.Add("이미 다른 내용이 있어 원본을 남김: " + it[0]);
      } catch (Exception e) {
        r.Warn("이전 버전 기록을 옮기지 못해 이전 폴더를 그대로 두었어요: " + it[0] + " (" + e.Message + ")");
        return false;
      }
    }
    r.Add("이관 확인: " + verifiedSources.Count + "개 (" + dst + ")");
    return true;
  }

  static void CleanupOldUserInstall(string newDir, SetupResult r) {
    string old = Product.OldUserDir;
    if (!Directory.Exists(old) && !Common.IsReparsePoint(old)) return;
    r.LegacyDir = old;
    if (Common.PathEq(old, newDir)) { r.Add("이전 폴더가 새 설치 위치와 같아 정리하지 않음"); return; }
    if (Common.IsReparsePoint(old)) { r.Warn("이전 설치 폴더가 연결 폴더라 그대로 두었어요: " + old); return; }
    bool ours = Directory.Exists(Path.Combine(old, "portable_config")) &&
                (File.Exists(Path.Combine(old, Product.Name + ".exe")) || File.Exists(Path.Combine(old, "HongrangiPlayer.exe")));
    if (!ours) { r.Add("이전 폴더가 틀음 설치로 확인되지 않아 정리하지 않음: " + old); return; }

    var verified = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    if (!MigrateOldUserData(old, Product.UserDataDir, verified, r)) return;

    var manifest = LegacyManifest();
    var links = new List<string>();
    int removed = 0;
    foreach (var f in Common.FilesNoReparse(old, links)) {
      string rel = f.Substring(old.Length + 1);
      bool del = verified.Contains(f) || IsGeneratedCache(rel);
      if (!del) { try { del = manifest.Contains(rel.ToLowerInvariant() + "\t" + Common.Sha256(f)); } catch { del = false; } }
      if (!del) { r.LegacyKept.Add(rel); continue; }
      try { Common.EnsureNoReparse(old, f); Common.UnlinkFile(f); removed++; }   // 이 이름만 지움 (하드링크로 이어진 다른 파일은 그대로)
      catch (Exception e) { r.LegacyKept.Add(rel); r.Add("지우지 못함: " + rel + " (" + e.Message + ")"); }
    }
    foreach (var l in links) r.LegacyKept.Add(l.Substring(old.Length + 1) + "  (연결 폴더·파일, 건드리지 않음)");
    Common.RemoveEmptyDirs(old);
    r.Add("이전 설치 정리: 제품 파일 " + removed + "개 삭제, 남김 " + r.LegacyKept.Count + "개");
    try {
      var sb = new StringBuilder();
      sb.AppendLine(Product.Display + " " + Product.Version + " 설치 때 이전 버전(1.1 이하)에서 옮긴 기록 · " + DateTime.Now.ToString("s"));
      sb.AppendLine("이전 설치 위치: " + old);
      sb.AppendLine("옮겨서 내용까지 확인한 파일 " + verified.Count + "개 → " + Product.UserDataDir);
      if (r.LegacyKept.Count > 0) {
        sb.AppendLine();
        sb.AppendLine("사용자가 바꾸었거나 직접 만든 것으로 보여 지우지 않고 남긴 파일 (이전 설치 위치 기준):");
        foreach (var k in r.LegacyKept) sb.AppendLine("  " + k);
        sb.AppendLine();
        sb.AppendLine("예전에 단축키 파일(portable_config\\input.conf)을 바꿔 썼다면, 그 파일을 " + Product.UserDataDir + "\\input.conf 로 복사하면 그대로 쓸 수 있어요.");
      }
      Directory.CreateDirectory(Product.UserDataDir);
      Common.WriteTextFresh(null, Path.Combine(Product.UserDataDir, "migrated-1.1.txt"), sb.ToString());
    } catch { }
  }

  public static SetupResult Run(SetupOptions o, Action<int, string> progress) {
    return Common.WithUpdateLock(() => Install(o,progress));
  }
  static SetupResult Install(SetupOptions o, Action<int, string> progress) {
    var r = new SetupResult();
    string dir = NormalizeDir(o.Dir);
    r.Add(Product.Display + " " + Product.Version + " 설치 시작: " + dir + (o.NoReg ? " (시험: 등록 생략)" : ""));

    // Verify the transport archive before closing a running player or touching an older installation.
    using (var h = System.Security.Cryptography.SHA256.Create())
    using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
    using (var manifest = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.sha256"))
    using (var reader = new StreamReader(manifest, Encoding.ASCII)) {
      var actual = BitConverter.ToString(h.ComputeHash(stream)).Replace("-", "");
      if (!string.Equals(actual, reader.ReadToEnd().Trim(), StringComparison.OrdinalIgnoreCase))
        throw new InvalidDataException("설치 파일이 손상되었습니다. 정식 설치 파일을 다시 받아 주세요.");
    }
    // 0) 연결 폴더 사전 검사: 설치 폴더 자체와, 압축을 풀 모든 경로
    progress(1, "설치 위치 확인");
    var owned=Common.InstallationFiles(dir);
    using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
    using (var zip = new ZipArchive(s, ZipArchiveMode.Read)) {
      Common.EnsureNoReparse(dir, dir);
      Common.EnsureNoReparse(dir, Path.Combine(dir, "install.lst"));
      Common.EnsureNoReparse(dir, Path.Combine(dir, "installed.ini"));
      Common.EnsureNoReparse(dir, Path.Combine(dir, "setup.log"));
      long required = 16777216;
      var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
      foreach (var e in zip.Entries) {
        string full = Path.GetFullPath(Path.Combine(dir, e.FullName.Replace('/', '\\')));
        if (!Common.Under(full,dir) || !seen.Add(full)) throw new InvalidDataException("설치할 파일 경로가 잘못되었습니다.");
        Common.EnsureNoReparse(dir, full);
        if (!owned.Contains(e.FullName.Replace('/', '\\')) && File.Exists(full)) throw new IOException("이 위치에 같은 이름의 파일이 있습니다. 새 설치 폴더를 선택하세요.\n" + full);
        if (!e.FullName.EndsWith("/") && Directory.Exists(full)) throw new IOException("파일과 같은 이름의 폴더가 있습니다.\n" + full);
        required = checked(required + e.Length);
      }
      string root = Path.GetPathRoot(dir);
      if (!root.StartsWith(@"\\") && new DriveInfo(root).AvailableFreeSpace < required)
        throw new IOException("설치할 디스크의 여유 공간이 부족합니다. 공간을 확보한 뒤 다시 시도하세요.");
    }

    string previous = o.NoReg ? null : Common.PreviousMachineInstall();
    long bytes=0;
    var written=new List<string>();
    using (var update=new FileUpdate(dir,owned,r)) {
      using (var s=Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
      using (var zip=new ZipArchive(s,ZipArchiveMode.Read)) {
        foreach (var e in zip.Entries) {
          if (e.FullName.EndsWith("/")) continue;
          string rel=e.FullName.Replace('/', '\\');
          string staged=update.Stage(rel);
          using (var src=e.Open())
          using (var dst=new FileStream(staged,FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
            src.CopyTo(dst);
            if (dst.Length!=e.Length) throw new InvalidDataException("설치 파일의 크기가 맞지 않습니다. " + rel);
          }
          File.SetLastWriteTime(staged,e.LastWriteTime.DateTime);
          written.Add(rel); bytes+=e.Length;
          progress(2 + 52 * written.Count / Math.Max(1,zip.Entries.Count), "파일 준비 중  " + rel);
        }
      }
      Common.WriteTextFresh(dir,update.Stage("installed.ini"),
        "[" + Product.ListName + "]\r\nversion=" + Product.Version + "\r\ninstalled=" + DateTime.Now.ToString("s") + "\r\n" +
        "; 이 파일이 있으면 설치판으로 동작합니다 (내 설정·이어보기 기록은 %APPDATA%\\" + Product.Key + ")\r\n");
      written.Add("installed.ini");written.Add("setup.log");written.Add("install.lst");
      Common.WriteLinesFresh(dir,update.Stage("setup.log"),r.Log);
      Common.WriteLinesFresh(dir,update.Stage("install.lst"),written);
      progress(56, "실행 중인 틀음을 닫는 중");
      Common.CloseAll(o.NoReg && Product.TestOldUserDir == null ? Common.RunningIn(dir) : Running(dir));
      update.Apply(written,progress);
    }
    r.Add("파일 " + (written.Count - 3) + "개 설치");
    if (!o.NoReg || Product.TestOldUserDir != null) {
      progress(77, "이전 버전 설정 확인");
      try { CleanupOldUserInstall(dir, r); }
      catch (Exception ex) { r.Warn("이전 버전 정리를 마치지 못했습니다. " + ex.Message); }
    }

    if (!o.NoReg) {
      progress(80, "Windows에 등록하는 중");
      List<string> failU, failM;
      using (var u = Common.User()) failU = Common.RemoveRegistration(u);      // 1.1 이하: 이 계정의 예전 등록
      using (var m = Common.Machine()) failM = Common.RemoveRegistration(m);   // 이전 컴퓨터 전체 등록과 남은 값
      foreach (var f in failU) r.Warn("이 계정의 예전 등록을 지우지 못했어요: " + f);
      foreach (var f in failM) r.Warn("예전 컴퓨터 등록을 지우지 못했어요: " + f);
      Common.Register(dir, bytes / 1024);

      // 이 계정에서 Windows 가 실제로 고르는 실행 파일 확인 (예전 HKCU 등록이 남아 있으면 그것이 앞선다)
      string exe = Path.Combine(dir, Product.Launcher);
      foreach (var pid in new[] { Product.VideoProgId, Product.AudioProgId }) {
        string eff = Common.EffectiveExecutable(pid);
        if (!Common.PathEq(eff, exe)) {
          r.Add(pid + " 실제 실행 파일이 다름: " + eff + " → 이 계정의 예전 등록 정리 재시도");
          using (var u = Common.User()) foreach (var f in Common.RemoveRegistration(u)) r.Add("재시도 실패: " + f);
          Common.NotifyAssociations();
          eff = Common.EffectiveExecutable(pid);
        }
        if (Common.PathEq(eff, exe)) r.Add(pid + " 실제 실행 파일 확인: " + eff);
        else r.Warn(pid + " 를 열면 다른 실행 파일이 실행돼요: " + eff);
      }

      progress(90, "바로가기 만드는 중");
      var notes = new List<string>();
      var exes = Common.ProductExes(dir, previous, Product.DefaultDir);
      foreach (var l in Common.ShortcutLocations()) Common.RemoveOurShortcut(l, exes, notes);
      foreach (var nt in notes) r.Add(nt);
      // 남겨 둔 다른 프로그램 바로가기는 덮어쓰지 않는다 (그 자리가 차 있으면 다른 이름으로)
      var placed = new List<string>();
      string sm = Common.PlaceShortcut(Environment.GetFolderPath(Environment.SpecialFolder.CommonPrograms), exe, dir, Product.Description, Product.Key, placed);
      if (sm == null) r.Warn("시작 메뉴에 같은 이름의 다른 바로가기가 있어 틀음 바로가기를 만들지 못했어요");
      if (o.Desktop && Common.PlaceShortcut(Environment.GetFolderPath(Environment.SpecialFolder.CommonDesktopDirectory), exe, dir, Product.Description, Product.Key, placed) == null)
        r.Warn("바탕화면에 같은 이름의 다른 바로가기가 있어 틀음 바로가기를 만들지 못했어요");
      foreach (var nt in placed) r.Add(nt);
      Common.NotifyAssociations();
    }
    r.Add("완료" + (r.Warnings.Count > 0 ? " (확인 필요 " + r.Warnings.Count + "건)" : ""));
    WriteLog(dir, r);
    progress(100, "완료");
    return r;
  }

  // setup.log 도 기존 파일에 덧쓰지 않고 새로 쓴다
  public static void WriteLog(string dir, SetupResult r) {
    try { Common.WriteLinesFresh(dir, Path.Combine(dir, "setup.log"), r.Log); } catch { }
  }

  // 관리자 권한으로 실행 중이므로, 플레이어는 바탕화면 셸(탐색기)을 통해 로그인한 사용자의 일반 권한으로 띄운다.
  // 관리자 권한으로 직접 띄우는 대체 방법은 쓰지 않는다 (실패하면 이유만 돌려줌)
  public static string LaunchAsUser(string dir) {
    string d = NormalizeDir(dir);
    return Common.ShellExecuteAsDesktopUser(Path.Combine(d, Product.Launcher), "", d);
  }

  public static void OpenDefaultAppsPage() {
    try { Process.Start("ms-settings:defaultapps?registeredAppMachine=" + Uri.EscapeDataString(Product.Key)); }
    catch { try { Process.Start("ms-settings:defaultapps"); } catch { } }
  }
}

// 진홍 진행 막대 (Windows 기본 초록 막대 대신)
class HanBar : Control {
  int val;
  public HanBar() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint, true); }
  public int Value { get { return val; } set { val = Math.Max(0, Math.Min(100, value)); Invalidate(); } }
  protected override void OnPaint(PaintEventArgs e) {
    var g = e.Graphics; var r = ClientRectangle;
    using (var tb = new SolidBrush(Color.FromArgb(0xE2, 0xD3, 0xBD))) g.FillRectangle(tb, r);
    using (var fb = new SolidBrush(Han.Crimson)) g.FillRectangle(fb, 0, 0, r.Width * val / 100, r.Height);
    using (var p = new Pen(Han.Gold)) g.DrawRectangle(p, 0, 0, r.Width - 1, r.Height - 1);
  }
}

class SetupForm : Form {
  static readonly Color Ink = Han.Ink, Muted = Han.Muted, Accent = Han.Crimson;
  readonly SetupOptions opt;
  readonly Panel header = new Panel(), pageOptions = new Panel(), pageProgress = new Panel(), pageDone = new Panel();
  readonly TextBox dirBox = new TextBox();
  readonly CheckBox desktopBox = new HanCheck(), launchBox = new HanCheck();
  readonly HanBar bar = new HanBar();
  readonly Label status = new Label(), doneInfo = new Label();
  Icon bigIcon;
  bool busy;

  public SetupForm(SetupOptions o) {
    opt = o;
    Text = Product.Display + " " + Product.Version + " 설치";
    // 글꼴(송명)은 설치 파일 안의 payload 에서 꺼내 쓴다. 못 찾으면 맑은 고딕.
    try {
      using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
      using (var zip = new ZipArchive(s, ZipArchiveMode.Read))
        foreach (var en in zip.Entries) {
          string n = en.FullName.Replace('\\', '/');
          if (n.StartsWith("portable_config/fonts/", StringComparison.OrdinalIgnoreCase) && n.EndsWith(".ttf", StringComparison.OrdinalIgnoreCase)) {
            using (var es = en.Open()) using (var ms = new MemoryStream()) { es.CopyTo(ms); Han.AddBytes(ms.ToArray()); }
          }
        }
    } catch { }
    Font = Han.Body(9.75f, false);
    AutoScaleDimensions = new SizeF(96f, 96f); AutoScaleMode = AutoScaleMode.Dpi;
    ClientSize = new Size(620, 440);
    FormBorderStyle = FormBorderStyle.FixedSingle; MaximizeBox = false; StartPosition = FormStartPosition.CenterScreen;
    BackColor = Han.Ivory; ForeColor = Han.Ink;
    try {
      using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("app.ico")) { Icon = new Icon(s); }
      using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("app.ico")) { bigIcon = new Icon(s, 64, 64); }
    } catch { }

    header.Dock = DockStyle.Top; header.Height = 96;
    header.Paint += PaintHeader;
    foreach (var p in new[] { pageOptions, pageProgress, pageDone }) { p.Dock = DockStyle.Fill; p.Padding = new Padding(32, 24, 32, 20); p.Visible = false; Controls.Add(p); }
    Controls.Add(header);

    BuildOptions(); BuildProgress(); BuildDone();
    dirBox.Font = new Font("Malgun Gothic", 9.75f); dirBox.BackColor = Color.FromArgb(0xFB, 0xF6, 0xEC); dirBox.ForeColor = Han.Ink; dirBox.BorderStyle = BorderStyle.FixedSingle;
    Han.Compat(this);
    pageOptions.Visible = true;
    FormClosing += (s, e) => { if (busy) e.Cancel = true; };
    FormClosed += (s, e) => Han.DisposeFonts(this);
  }

  void PaintHeader(object s, PaintEventArgs e) {
    float k = DeviceDpi / 96f;
    Han.PaintBand(e.Graphics, header.ClientRectangle, k, Product.Display, Product.Description + "  ·  버전 " + Product.Version, bigIcon);
  }

  Label Text1(string t, bool bold, Color c, int y, Panel p, float size = 9.75f) {
    var l = new Label { Text = t, AutoSize = false, Left = 32, Top = y, Width = 556, Height = (int)(size * 2.6f), ForeColor = c, UseCompatibleTextRendering = true, Font = Han.Body(bold ? size + 1f : size, bold) };
    p.Controls.Add(l); return l;
  }

  Button MakeButton(string t, bool primary, int x, int y, int w, Panel p) {
    var b = new Button { Text = t, Left = x, Top = y, Width = w, Height = 36, UseCompatibleTextRendering = true };
    Han.StyleButton(b, primary);
    p.Controls.Add(b); return b;
  }

  void BuildOptions() {
    var p = pageOptions;
    Text1("설치 위치", true, Ink, 22, p);
    dirBox.SetBounds(32, 50, 450, 28); dirBox.Text = Installer.NormalizeDir(opt.Dir); p.Controls.Add(dirBox);
    var browse = MakeButton("찾아보기…", false, 490, 48, 98, p); browse.Height = 30;
    browse.Click += (s, e) => {
      using (var d = new FolderBrowserDialog { Description = "틀음을 설치할 폴더를 고르세요. (그 안에 HongrangiPlayer 폴더를 만들어요)", SelectedPath = Path.GetDirectoryName(dirBox.Text.TrimEnd('\\')) })
        if (d.ShowDialog(this) == DialogResult.OK) dirBox.Text = Installer.NormalizeDir(d.SelectedPath);
    };
    Text1("틀음 동영상 플레이어를 이 PC의 모든 사용자가 쓸 수 있게 설치해요. 내 설정과 이어보기 기록은 사용자마다 따로 저장돼요.", false, Muted, 86, p, 9f).Height = 40;
    desktopBox.Text = "바탕화면에 바로가기 만들기"; desktopBox.Checked = opt.Desktop; desktopBox.SetBounds(32, 132, 400, 26); p.Controls.Add(desktopBox);
    var lic = new LinkLabel { Text = "오픈소스 라이선스 안내", Left = 32, Top = 172, AutoSize = true, LinkColor = Muted, ActiveLinkColor = Accent };
    lic.Click += (s, e) => MessageBox.Show(this,
      "틀음은 mpv(GPLv2 이상), FFmpeg, libass, uosc, thumbfast 등 오픈소스로 만들어졌어요.\n" +
      "설치 후 설치 폴더의 '라이선스' 폴더에서 각 라이선스 전문과 소스 안내를 볼 수 있어요.\n\n광고·사용 통계 전송·자동 업데이트는 없어요.",
      "오픈소스 라이선스", MessageBoxButtons.OK, MessageBoxIcon.Information);
    p.Controls.Add(lic);
    var install = MakeButton("설치", true, 386, 262, 100, p);
    var cancel = MakeButton("취소", false, 494, 262, 94, p);
    install.Click += (s, e) => StartInstall();
    cancel.Click += (s, e) => Close();
    AcceptButton = install;
  }

  void BuildProgress() {
    var p = pageProgress;
    Text1("설치하는 중…", true, Ink, 40, p, 12f);
    bar.SetBounds(32, 96, 556, 14); p.Controls.Add(bar);
    status.SetBounds(32, 120, 556, 24); status.ForeColor = Muted; status.AutoEllipsis = true; p.Controls.Add(status);
  }

  void BuildDone() {
    var p = pageDone;
    Text1("설치가 끝났어요", true, Ink, 20, p, 13f);
    doneInfo.SetBounds(32, 58, 556, 104); doneInfo.ForeColor = Ink; p.Controls.Add(doneInfo);
    var def = MakeButton("기본 플레이어로 설정", true, 32, 166, 190, p);
    // 클릭 처리 안에서 바로 하지 않고 메시지 루프로 미룬다: 보조 기술·자동화가 다른 프로세스에서 SendMessage 로 누르면
    // 그 처리 중에는 COM 외부 호출이 막히기 때문(RPC_E_CANTCALLOUT_ININPUTSYNCCALL)
    def.Click += (s, e) => BeginInvoke((Action)Installer.OpenDefaultAppsPage);
    Text1("Windows 설정이 열리면 .mp4 같은 파일 형식을 눌러 '" + Product.ListName + "'을 고르세요.", false, Muted, 208, p, 9f);
    Text1("Windows의 설치된 앱 목록에도 '" + Product.ListName + "'으로 보여요.", false, Muted, 230, p, 9f);
    launchBox.Text = Product.Display + " 실행"; launchBox.Checked = opt.Launch; launchBox.SetBounds(32, 268, 300, 26); p.Controls.Add(launchBox);
    var finish = MakeButton("마침", false, 494, 262, 94, p);
    // 실행은 클릭 처리가 끝난 뒤 메시지 루프에서 (위 '기본 플레이어로 설정'과 같은 이유)
    finish.Click += (s, e) => BeginInvoke((Action)(() => {
      if (launchBox.Checked) {
        string err = Installer.LaunchAsUser(opt.Dir);
        if (err != null) MessageBox.Show(this, "틀음을 자동으로 실행하지 못했어요. 시작 메뉴나 바탕화면에서 실행해 주세요.\n(" + err + ")", Text, MessageBoxButtons.OK, MessageBoxIcon.Information);
      }
      Close();
    }));
  }

  void StartInstall() {
    opt.Dir = Installer.NormalizeDir(dirBox.Text);
    opt.Desktop = desktopBox.Checked;
    var running = Installer.Running(opt.Dir);
    if (running.Count > 0 && MessageBox.Show(this, "실행 중인 틀음을 닫고 설치할까요?\n보던 위치는 저장돼요.", Text, MessageBoxButtons.OKCancel, MessageBoxIcon.Question) != DialogResult.OK) return;
    pageOptions.Visible = false; pageProgress.Visible = true; busy = true;
    var t = new Thread(() => {
      try {
        var result = Installer.Run(opt, (pct, msg) => BeginInvoke((Action)(() => { bar.Value = Math.Min(100, pct); status.Text = msg; })));
        BeginInvoke((Action)(() => ShowDone(result)));
      } catch (Exception ex) {
        BeginInvoke((Action)(() => {
          busy = false; pageProgress.Visible = false; pageOptions.Visible = true;
          MessageBox.Show(this, "설치하지 못했어요.\n\n" + ex.Message, Text, MessageBoxButtons.OK, MessageBoxIcon.Error);
        }));
      }
    }) { IsBackground = true };
    t.Start();
  }

  void ShowDone(SetupResult r) {
    busy = false; pageProgress.Visible = false; pageDone.Visible = true;
    var sb = new StringBuilder("시작 메뉴" + (opt.Desktop ? "와 바탕화면" : "") + "에서 틀음을 실행할 수 있어요.\n");
    sb.Append(Installer.Mp4IsOurs() ? "동영상(.mp4)은 이미 틀음으로 열려요.\n"
                                    : "동영상을 더블클릭하면 틀음으로 열리게 하려면 아래 단추를 누르세요.\n");
    if (r.LegacyKept.Count > 0) sb.Append("이전 버전에서 바꾸거나 만든 파일 " + r.LegacyKept.Count + "개는 지우지 않고 남겼어요 (내 설정 폴더의 migrated-1.1.txt).\n");
    if (r.Warnings.Count > 0) sb.Append("확인이 필요한 항목 " + r.Warnings.Count + "건: " + r.Warnings[0] + (r.Warnings.Count > 1 ? " 외" : "") + " (설치 폴더 setup.log)");
    doneInfo.Text = sb.ToString();
  }
}

static class Setup {
  [STAThread]
  static int Main(string[] args) {
    var o = new SetupOptions();
    bool launch = false;
    foreach (var a in args) {
      string u = a.ToUpperInvariant();
      if (u == "/S") o.Silent = true;
      else if (u.StartsWith("/D=")) o.Dir = a.Substring(3);
      else if (u == "/NODESKTOP") o.Desktop = false;
      else if (u == "/NOLAUNCH") o.Launch = false;
      else if (u == "/LAUNCH") launch = true;
      else if (u == "/NOREG") o.NoReg = true;
    }
    if (o.NoReg) {   // 시험 모드에서만 이관 경로를 바꿀 수 있다
      string od = Environment.GetEnvironmentVariable("HONGRANGI_TEST_OLDDIR"), ud = Environment.GetEnvironmentVariable("HONGRANGI_TEST_USERDATA");
      if (!string.IsNullOrEmpty(od)) Product.TestOldUserDir = od;
      if (!string.IsNullOrEmpty(ud)) Product.TestUserDataDir = ud;
    }
    if (o.Silent) {
      try {
        var r = Installer.Run(o, (p, m) => { });
        if (launch) {
          string err = Installer.LaunchAsUser(o.Dir);
          if (err != null) {
            r.Warn("플레이어를 일반 권한으로 실행하지 못했어요: " + err);
            Installer.WriteLog(Installer.NormalizeDir(o.Dir), r);
          }
        }
        return r.Warnings.Count > 0 ? 2 : 0;
      } catch (Exception e) {
        try { Common.WriteTextFresh(null, Path.Combine(Path.GetTempPath(), "hongrangi-setup-error.txt"), e.ToString()); } catch { }
        return 1;
      }
    }
    Application.EnableVisualStyles();
    Application.SetCompatibleTextRenderingDefault(false);
    Application.Run(new SetupForm(o));
    return 0;
  }
}
