// 틀음 제거 (HongrangiUninstall.exe) — 설정 > 앱 > 설치된 앱 > 제거 에서 실행된다
// 설치 목록(install.lst)에 적힌 파일과 홍랑이 등록·바로가기만 지운다. 연결 폴더(junction 등)는 따라가지 않는다.
// 지우지 못한 항목은 %TEMP%\hongrangi-uninstall.log 에 남기고 끝에 알려 준다.
// /S = 묻지 않고 제거 (내 설정·기록은 남김), /S /REMOVEDATA = 내 설정·기록도 삭제
// 시험용: /NOREG = 등록·바로가기 생략 (+ HONGRANGI_TEST_USERDATA 로 사용자 데이터 경로 대체)
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Text;
using System.Windows.Forms;

[assembly: AssemblyTitle("틀음 제거")]
[assembly: AssemblyProduct("틀음")]
[assembly: AssemblyDescription("틀음 동영상 플레이어 제거 프로그램")]
[assembly: AssemblyCompany("홍랑")]
[assembly: AssemblyCopyright("틀음 · mpv 엔진 기반 (GPLv2+)")]
[assembly: AssemblyVersion("1.6.1.0")]
[assembly: AssemblyFileVersion("1.6.1.0")]

class ConfirmForm : Form {
  public readonly CheckBox RemoveData = new HanCheck();
  public ConfirmForm() {
    try { Han.AddDir(Path.Combine(Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location), @"portable_config\fonts")); } catch { }
    Text = Product.Display + " 제거";
    Font = Han.Body(9.75f, false);
    AutoScaleDimensions = new SizeF(96f, 96f); AutoScaleMode = AutoScaleMode.Dpi;
    ClientSize = new Size(440, 230);
    FormBorderStyle = FormBorderStyle.FixedDialog; MaximizeBox = false; MinimizeBox = false; StartPosition = FormStartPosition.CenterScreen;
    BackColor = Han.Ivory; ForeColor = Han.Ink;
    try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }
    var band = new Panel { Dock = DockStyle.Top, Height = 56 };
    band.Paint += (s, e) => Han.PaintBand(e.Graphics, band.ClientRectangle, DeviceDpi / 96f, Product.Display, null, null);
    Controls.Add(band);
    Controls.Add(new Label { Text = Product.Display + "을 제거할까요?", Left = 24, Top = 64, Width = 392, Height = 28, Font = Han.Body(12f, true), ForeColor = Han.Ink });
    Controls.Add(new Label { Text = "프로그램 파일, 바로가기, 파일 연결이 지워져요.", Left = 24, Top = 98, Width = 392, Height = 22, ForeColor = Han.Muted });
    RemoveData.Text = "내 설정과 이어보기 기록도 지우기"; RemoveData.SetBounds(24, 130, 392, 26); RemoveData.ForeColor = Han.Ink; Controls.Add(RemoveData);
    var ok = new Button { Text = "제거", Left = 236, Top = 178, Width = 90, Height = 34, DialogResult = DialogResult.OK };
    var cancel = new Button { Text = "취소", Left = 334, Top = 178, Width = 82, Height = 34, DialogResult = DialogResult.Cancel };
    Han.StyleButton(ok, true); Han.StyleButton(cancel, false);
    Controls.Add(ok); Controls.Add(cancel); AcceptButton = ok; CancelButton = cancel;
    Han.Compat(this);
    FormClosed += (s, e) => Han.DisposeFonts(this);
  }
}

static class Uninstall {
  [System.Runtime.InteropServices.DllImport("kernel32.dll", CharSet=System.Runtime.InteropServices.CharSet.Unicode, SetLastError=true)]
  static extern bool MoveFileEx(string existing, string newName, int flags);
  [STAThread]
  static int Main(string[] args) {
    bool silent = false, noReg = false, removeData = false;
    foreach (var a in args) {
      string u = a.ToUpperInvariant();
      if (u == "/S") silent = true; else if (u == "/NOREG") noReg = true; else if (u == "/REMOVEDATA") removeData = true;
    }
    if (noReg) { string ud = Environment.GetEnvironmentVariable("HONGRANGI_TEST_USERDATA"); if (!string.IsNullOrEmpty(ud)) Product.TestUserDataDir = ud; }
    string self = Assembly.GetExecutingAssembly().Location;
    string dir = Path.GetDirectoryName(self).TrimEnd('\\');
    if (!silent) {
      Application.EnableVisualStyles();
      using (var f = new ConfirmForm()) { if (f.ShowDialog() != DialogResult.OK) return 3; removeData = f.RemoveData.Checked; }
    }
    try { return Common.WithUpdateLock(() => Remove(silent,noReg,removeData,self,dir)); }
    catch (Exception e) {
      if (!silent) MessageBox.Show(e.Message, Product.Display + " 제거", MessageBoxButtons.OK, MessageBoxIcon.Warning);
      return 1;
    }
  }

  static int Remove(bool silent, bool noReg, bool removeData, string self, string dir) {
    var log = new List<string> { Product.Display + " 제거 " + DateTime.Now.ToString("s") + " · " + dir };
    var problems = new List<string>();
    HashSet<string> owned;
    try {
      owned = Common.InstallationFiles(dir);
      if (owned.Count == 0) throw new InvalidDataException("설치 목록이 없습니다. 기존 파일을 보존했습니다.");
    } catch (Exception e) {
      if (!silent) MessageBox.Show(e.Message, Product.Display + " 제거", MessageBoxButtons.OK, MessageBoxIcon.Warning);
      return 1;
    }
    int me = Process.GetCurrentProcess().Id;
    var running = Common.RunningIn(dir); running.RemoveAll(p => p.Id == me);
    try { Common.CloseAll(running); }
    catch (Exception ex) {
      if (!silent) MessageBox.Show(ex.Message, Product.Display + " 제거", MessageBoxButtons.OK, MessageBoxIcon.Warning);
      return 1;
    }

    var skipped = new List<string>();
    Common.RemoveListedFiles(dir, self, owned, skipped);
    foreach (var s in skipped) problems.Add("파일: " + s);

    if (!noReg) {
      using (var m = Common.Machine()) foreach (var f in Common.RemoveRegistration(m)) problems.Add("등록(HKLM): " + f);
      using (var u = Common.User()) foreach (var f in Common.RemoveRegistration(u)) problems.Add("등록(HKCU): " + f);
      var notes = new List<string>();
      var exes = Common.ProductExes(dir, Product.DefaultDir);
      foreach (var l in Common.ShortcutLocations()) Common.RemoveOurShortcut(l, exes, notes);
      log.AddRange(notes);
      Common.NotifyAssociations();
    }
    if (removeData) {
      var fail = new List<string>();
      Common.SafeDeleteTree(Product.UserDataDir, fail);
      foreach (var f in fail) problems.Add("내 설정 폴더: " + f);
      log.Add("내 설정·기록 삭제: " + Product.UserDataDir);
    } else log.Add("내 설정·기록 보존: " + Product.UserDataDir);

    // Retire the running uninstaller under a unique name. A later installation
    // must never lose its own executable on reboot. No shell or command strings.
    if (!noReg && !Common.IsReparsePoint(dir)) {
      string retired = Path.Combine(dir, "Teureum-" + Guid.NewGuid().ToString("N") + ".remove");
      try {
        Common.EnsureNoReparse(dir, self);
        File.Move(self, retired);
        const int DelayUntilReboot = 4;
        if (!MoveFileEx(retired, null, DelayUntilReboot)) {
          problems.Add("제거 파일은 재시작 후 직접 지울 수 있습니다. " + retired);
        } else {
          log.Add("다음 재시작 때 제거 프로그램 정리 예정");
          // Windows removes a scheduled directory only if empty.
          if (Directory.GetFileSystemEntries(dir).Length == 1) MoveFileEx(dir, null, DelayUntilReboot);
        }
      } catch (Exception e) { problems.Add("제거 프로그램 정리: " + e.Message); }
    }
    foreach (var p in problems) log.Add("지우지 못함: " + p);
    try { Common.WriteLinesFresh(null, Path.Combine(Path.GetTempPath(), "hongrangi-uninstall.log"), log); } catch { }

    if (!silent) {
      if (problems.Count == 0) MessageBox.Show(Product.Display + "을 제거했어요. 제거 프로그램 자체는 Windows를 다시 시작하면 정리됩니다.", Product.Display + " 제거", MessageBoxButtons.OK, MessageBoxIcon.Information);
      else MessageBox.Show(Product.Display + "을 제거했지만 " + problems.Count + "개 항목은 지우지 못했어요.\n" + problems[0] + (problems.Count > 1 ? "\n외 " + (problems.Count - 1) + "건" : "") +
                           "\n\n자세한 내용: " + Path.Combine(Path.GetTempPath(), "hongrangi-uninstall.log"), Product.Display + " 제거", MessageBoxButtons.OK, MessageBoxIcon.Warning);
    }
    return problems.Count == 0 ? 0 : 2;
  }
}
