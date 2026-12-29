// 미리보기: 틀음 엔진(mpv)을 창 안에 심고 파이프로 다룬다
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Pipes;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Interop;

class VideoHost : HwndHost {
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr CreateWindowEx(int ex, string cls, string name, int style, int x, int y, int w, int h, IntPtr parent, IntPtr menu, IntPtr inst, IntPtr p);
  [DllImport("user32.dll")] static extern bool DestroyWindow(IntPtr h);
  public IntPtr Child; public event Action Ready;
  protected override HandleRef BuildWindowCore(HandleRef parent) { Child = CreateWindowEx(0, "static", "", 0x40000000 | 0x10000000 | 0x02000000 | 4, 0, 0, 10, 10, parent.Handle, IntPtr.Zero, IntPtr.Zero, IntPtr.Zero); Dispatcher.BeginInvoke(new Action(() => { if (Ready != null) Ready(); })); return new HandleRef(this, Child); }
  protected override void DestroyWindowCore(HandleRef h) { DestroyWindow(h.Handle); }
}

class Player : IDisposable {
  Process p; NamedPipeClientStream pipe; readonly object gate = new object(); volatile bool dead;
  public event Action<string, object> Changed; public event Action<string> Event;
  readonly Dictionary<int, Action<object>> waits = new Dictionary<int, Action<object>>(); int id = 100;
  public static string Engine { get { var a = Path.Combine(Tool.Root, "HongrangiEngine.exe"); return File.Exists(a) ? a : Environment.GetEnvironmentVariable("TEUREUM_ENGINE") ?? a; } }
  public string Dir;
  public void Start(IntPtr wid, bool mute) {
    var name = "teureum-cut-" + Process.GetCurrentProcess().Id + "-" + Guid.NewGuid().ToString("N").Substring(0, 6);
    var args = new List<string> { "--no-config", "--wid=" + wid.ToInt64(), "--input-ipc-server=\\\\.\\pipe\\" + name, "--idle=yes", "--force-window=yes", "--keep-open=always", "--pause", "--osc=no", "--osd-level=0", "--input-default-bindings=no", "--input-vo-keyboard=no", "--input-cursor=no", "--hr-seek=yes", "--hr-seek-framedrop=no", "--hwdec=auto-safe", "--vo=gpu-next", "--ytdl=no", "--sub-auto=no", "--sid=no", "--audio-client-name=틀음 자르기", "--background-color=#090C12", "--load-scripts=no", "--terminal=no", "--audio-display=no" };
    if (mute) args.Add("--ao=null");
    var si = Tool.Info(Engine, args, Dir); si.RedirectStandardError = si.RedirectStandardInput = si.RedirectStandardOutput = false; si.StandardErrorEncoding = si.StandardOutputEncoding = null; p = Process.Start(si);
    pipe = new NamedPipeClientStream(".", name, PipeDirection.InOut, PipeOptions.Asynchronous);
    for (int i = 0; ; i++) try { pipe.Connect(200); break; } catch (Exception) { if (i > 50 || p.HasExited) throw new CutError("미리보기 엔진을 켜지 못했습니다."); Thread.Sleep(100); }
    new Thread(ReadLoop) { IsBackground = true }.Start(); int k = 1; foreach (var n in new[] { "time-pos", "pause", "eof-reached" }) Send(new object[] { "observe_property", k++, n });
  }
  void ReadLoop() {
    try { using (var r = new StreamReader(pipe, new UTF8Encoding(false), false, 4096, true)) { string s; while ((s = r.ReadLine()) != null) {
      var j = U.Obj(U.Json(s)); var ev = U.S(U.Get(j, "event"));
      if (ev == "property-change") { if (Changed != null) Changed(U.S(U.Get(j, "name")), U.Get(j, "data")); } else if (ev.Length > 0) { if (Event != null) Event(ev); }
      else if (j.ContainsKey("request_id")) { Action<object> a = null; int q = (int)U.L(j["request_id"]); lock (waits) if (waits.TryGetValue(q, out a)) waits.Remove(q); if (a != null) a(U.S(U.Get(j, "error")) == "success" ? U.Get(j, "data") : null); }
    } } } catch { }
    dead = true;
  }
  public void Ask(Action<object> got, params object[] cmd) { int q; lock (waits) { q = ++id; waits[q] = got; } Write(U.ToJson(new Dictionary<string, object> { { "command", cmd }, { "request_id", q } })); }
  void Send(object[] cmd) { Write(U.ToJson(new Dictionary<string, object> { { "command", cmd } })); }
  public void Do(params object[] cmd) { Send(cmd); }
  void Write(string s) { if (dead || pipe == null) return; var b = Encoding.UTF8.GetBytes(s + "\n"); lock (gate) try { pipe.Write(b, 0, b.Length); pipe.Flush(); } catch { dead = true; } }
  // TS 처럼 색인이 없는 형식은 찾아간 자리가 목표를 지나치므로 넉넉히 앞에서부터 풀어 맞춘다
  public void Load(string url, bool loose) { Do("set_property", "hr-seek-demuxer-offset", loose ? 2.0 : 0.0); Do("loadfile", url, "replace"); }
  public void Seek(double t) { Do("seek", U.N(t), "absolute+exact"); }
  public void Pause(bool on) { Do("set_property", "pause", on); }
  public static string Edl(IEnumerable<KeyValuePair<string, double[]>> parts) { return "edl://" + string.Join(";", parts.Select(x => "%" + Encoding.UTF8.GetByteCount(x.Key) + "%" + x.Key + "," + U.N(x.Value[0]) + "," + U.N(x.Value[1])).ToArray()); }
  public void Dispose() { Do("quit"); try { if (p != null && !p.WaitForExit(1500)) p.Kill(); } catch { } try { if (pipe != null) pipe.Dispose(); } catch { } }
}
