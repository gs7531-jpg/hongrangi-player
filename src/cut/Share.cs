// 휴대폰으로 보내기: 같은 와이파이 안에서만 여는 작은 서버와 QR 그림
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Threading;

static class Qr {   // 바이트 방식, 오류 복원 M, 1~6판(106자까지)
  static readonly int[] Blocks = { 1, 1, 1, 2, 2, 4 }, Data = { 16, 28, 44, 32, 43, 27 }, Ecc = { 10, 16, 26, 18, 24, 16 };
  static readonly byte[] Exp = new byte[512]; static readonly int[] Log = new int[256];
  static Qr() { int x = 1; for (int i = 0; i < 255; i++) { Exp[i] = Exp[i + 255] = (byte)x; Log[x] = i; x <<= 1; if (x > 255) x ^= 0x11D; } }
  static byte Mul(int a, int b) { return a == 0 || b == 0 ? (byte)0 : Exp[Log[a] + Log[b]]; }
  static byte[] Rs(byte[] d, int n) {
    var g = new byte[n]; g[n - 1] = 1; int root = 1; for (int i = 0; i < n; i++) { for (int j = 0; j < n; j++) { g[j] = Mul(g[j], root); if (j + 1 < n) g[j] ^= g[j + 1]; } root = Mul(root, 2); }
    var r = new byte[n]; foreach (var b in d) { int f = b ^ r[0]; Array.Copy(r, 1, r, 0, n - 1); r[n - 1] = 0; for (int j = 0; j < n; j++) r[j] ^= Mul(g[j], f); } return r;
  }
  public static bool[,] Make(string text) {
    var t = Encoding.UTF8.GetBytes(text); int v = 0; while (v < 6 && Blocks[v] * Data[v] < t.Length + 2) v++; if (v == 6) throw new ArgumentException("QR"); int size = 21 + 4 * v, cap = Blocks[v] * Data[v];
    var bits = new List<bool>(); Action<int, int> put = (val, n) => { for (int i = n - 1; i >= 0; i--) bits.Add((val >> i & 1) != 0); }; put(4, 4); put(t.Length, 8); foreach (var b in t) put(b, 8); put(0, Math.Min(4, cap * 8 - bits.Count)); while (bits.Count % 8 != 0) bits.Add(false); for (int p = 0; bits.Count < cap * 8; p++) put(p % 2 == 0 ? 0xEC : 0x11, 8);
    var all = Enumerable.Range(0, cap).Select(i => { int b = 0; for (int k = 0; k < 8; k++) b = b << 1 | (bits[i * 8 + k] ? 1 : 0); return (byte)b; }).ToArray(); var ds = Enumerable.Range(0, Blocks[v]).Select(i => all.Skip(i * Data[v]).Take(Data[v]).ToArray()).ToArray(); var es = ds.Select(d => Rs(d, Ecc[v])).ToArray();
    var o = new List<byte>(); for (int i = 0; i < Data[v]; i++) foreach (var d in ds) o.Add(d[i]); for (int i = 0; i < Ecc[v]; i++) foreach (var e in es) o.Add(e[i]);
    var m = new bool[size, size]; var f = new bool[size, size]; Action<int, int, bool> set = (x, y, on) => { m[y, x] = on; f[y, x] = true; };
    for (int i = 0; i < size; i++) { set(6, i, i % 2 == 0); set(i, 6, i % 2 == 0); }
    foreach (var c in new[] { new[] { 3, 3 }, new[] { size - 4, 3 }, new[] { 3, size - 4 } }) for (int dy = -4; dy <= 4; dy++) for (int dx = -4; dx <= 4; dx++) { int x = c[0] + dx, y = c[1] + dy, q = Math.Max(Math.Abs(dx), Math.Abs(dy)); if (x >= 0 && y >= 0 && x < size && y < size) set(x, y, q != 2 && q != 4); }
    if (v > 0) { int a = size - 7; for (int dy = -2; dy <= 2; dy++) for (int dx = -2; dx <= 2; dx++) set(a + dx, a + dy, Math.Max(Math.Abs(dx), Math.Abs(dy)) != 1); }
    Action<int> format = mask => { int d = mask, r = d; for (int i = 0; i < 10; i++) r = r << 1 ^ (r >> 9) * 0x537; int b = (d << 10 | r) ^ 0x5412; Func<int, bool> g = i => (b >> i & 1) != 0; for (int i = 0; i <= 5; i++) set(8, i, g(i)); set(8, 7, g(6)); set(8, 8, g(7)); set(7, 8, g(8)); for (int i = 9; i < 15; i++) set(14 - i, 8, g(i)); for (int i = 0; i < 8; i++) set(size - 1 - i, 8, g(i)); for (int i = 8; i < 15; i++) set(8, size - 15 + i, g(i)); set(8, size - 8, true); };
    format(0); int at = 0; for (int right = size - 1; right >= 1; right -= 2) { if (right == 6) right = 5; for (int k = 0; k < size; k++) for (int j = 0; j < 2; j++) { int x = right - j, y = (right + 1 & 2) == 0 ? size - 1 - k : k; if (!f[y, x] && at < o.Count * 8) { m[y, x] = (o[at >> 3] >> 7 - (at & 7) & 1) != 0; at++; } } }
    int best = 0; long low = long.MaxValue; for (int k = 0; k < 8; k++) { Flip(m, f, k); format(k); long p = Penalty(m); if (p < low) { low = p; best = k; } Flip(m, f, k); } Flip(m, f, best); format(best); return m;
  }
  static void Flip(bool[,] m, bool[,] f, int k) { int n = m.GetLength(0); for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) { if (f[y, x]) continue; bool on = k == 0 ? (x + y) % 2 == 0 : k == 1 ? y % 2 == 0 : k == 2 ? x % 3 == 0 : k == 3 ? (x + y) % 3 == 0 : k == 4 ? (x / 3 + y / 2) % 2 == 0 : k == 5 ? x * y % 2 + x * y % 3 == 0 : k == 6 ? (x * y % 2 + x * y % 3) % 2 == 0 : ((x + y) % 2 + x * y % 3) % 2 == 0; m[y, x] ^= on; } }
  static long Penalty(bool[,] m) { int n = m.GetLength(0), dark = 0; long p = 0; for (int d = 0; d < 2; d++) for (int i = 0; i < n; i++) { int run = 0; bool was = false; for (int j = 0; j < n; j++) { bool c = d == 0 ? m[i, j] : m[j, i]; if (j > 0 && c == was) { run++; if (run == 5) p += 3; else if (run > 5) p++; } else { run = 1; was = c; } if (d == 0 && c) dark++; } } for (int y = 0; y < n - 1; y++) for (int x = 0; x < n - 1; x++) if (m[y, x] == m[y, x + 1] && m[y, x] == m[y + 1, x] && m[y, x] == m[y + 1, x + 1]) p += 3; return p + Math.Abs(dark * 20 - n * n * 10) / (n * n) * 10; }
}

class Share : IDisposable {
  readonly TcpListener srv; readonly string file, key; volatile bool off; public readonly string Url; public Action<string> Note; readonly List<TcpClient> open = new List<TcpClient>();
  public static IPAddress Lan() {
    foreach (var n in NetworkInterface.GetAllNetworkInterfaces().Where(n => n.OperationalStatus == OperationalStatus.Up && n.NetworkInterfaceType != NetworkInterfaceType.Loopback && n.NetworkInterfaceType != NetworkInterfaceType.Tunnel).OrderBy(n => n.Description.IndexOf("virtual", StringComparison.OrdinalIgnoreCase) >= 0 ? 1 : 0)) {
      var p = n.GetIPProperties(); if (!p.GatewayAddresses.Any(g => g.Address.AddressFamily == AddressFamily.InterNetwork && !g.Address.Equals(IPAddress.Any))) continue;
      var a = p.UnicastAddresses.FirstOrDefault(u => { if (u.Address.AddressFamily != AddressFamily.InterNetwork) return false; var b = u.Address.GetAddressBytes(); return b[0] == 10 || b[0] == 192 && b[1] == 168 || b[0] == 172 && b[1] >= 16 && b[1] < 32; }); if (a != null) return a.Address; } return null;
  }
  public Share(string path, IPAddress ip) {
    file = path; var r = new byte[9]; using (var g = RandomNumberGenerator.Create()) g.GetBytes(r); key = "/" + BitConverter.ToString(r).Replace("-", "").ToLowerInvariant(); srv = new TcpListener(ip, 0); srv.Start(); Url = "http://" + ip + ":" + ((IPEndPoint)srv.LocalEndpoint).Port + key;
    new Thread(() => { while (!off) try { var c = srv.AcceptTcpClient(); lock (open) { if (open.Count > 11) { c.Close(); continue; } open.Add(c); } new Thread(() => { try { Serve(c); } catch { } lock (open) open.Remove(c); c.Close(); }) { IsBackground = true }.Start(); } catch { if (!off) Thread.Sleep(50); } }) { IsBackground = true }.Start();
  }
  static string Mime(string f) { switch (Path.GetExtension(f).ToLowerInvariant()) { case ".mp4": case ".m4v": return "video/mp4"; case ".mov": return "video/quicktime"; case ".mkv": return "video/x-matroska"; case ".mp3": return "audio/mpeg"; case ".m4a": return "audio/mp4"; case ".flac": return "audio/flac"; case ".wav": return "audio/wav"; } return "application/octet-stream"; }
  void Serve(TcpClient c) {
    c.ReceiveTimeout = 15000; c.SendTimeout = 30000; var s = c.GetStream(); var h = new StringBuilder(); int b; while (h.Length < 16384 && !(h.Length > 3 && h[h.Length - 1] == '\n' && h[h.Length - 3] == '\n')) { b = s.ReadByte(); if (b < 0) return; h.Append((char)b); }
    var l = h.ToString().Replace("\r", "").Split('\n'); var q = l[0].Split(' '); if (q.Length < 2) return; bool head = q[0] == "HEAD"; string p = q[1]; Action<string, string, byte[]> say = (code, more, body) => { var o = Encoding.ASCII.GetBytes("HTTP/1.1 " + code + "\r\nConnection: close\r\nX-Content-Type-Options: nosniff\r\nReferrer-Policy: no-referrer\r\nCache-Control: no-store\r\n" + more + "\r\n"); s.Write(o, 0, o.Length); if (body != null && !head) s.Write(body, 0, body.Length); };
    if (q[0] != "GET" && !head) { say("405 Method Not Allowed", "Content-Length: 0\r\n", null); return; }
    if (p == key) { var name = WebUtility.HtmlEncode(Path.GetFileName(file)); bool snd = Mime(file).StartsWith("audio"); var tag = snd ? "audio" : "video"; var t = Encoding.UTF8.GetBytes("<!doctype html><html lang=ko><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>" + name + "</title><style>body{margin:0;background:#10141d;color:#fff6e8;font:16px/1.6 system-ui,sans-serif;padding:22px}" + tag + "{width:100%;max-height:62vh;background:#090c12;border-radius:10px}p{overflow-wrap:anywhere}a{display:block;text-align:center;background:#ffaa77;color:#20140c;font-weight:700;text-decoration:none;padding:15px;border-radius:10px}small{color:#9aa6bc}</style><" + tag + " src='" + key + "/v' controls playsinline preload=metadata></" + tag + "><p>" + name + "<br><small>" + U.Size(new FileInfo(file).Length) + "</small></p><a href='" + key + "/d'>휴대폰에 저장</a></html>"); say("200 OK", "Content-Type: text/html; charset=utf-8\r\nContent-Length: " + t.Length + "\r\n", t); if (Note != null) Note("휴대폰이 연결됐습니다."); return; }
    if (p != key + "/v" && p != key + "/d") { say("404 Not Found", "Content-Length: 0\r\n", null); return; }
    using (var f = new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete)) {
      long n = f.Length, from = 0, to = n - 1; bool part = false; var r = l.FirstOrDefault(x => x.StartsWith("Range:", StringComparison.OrdinalIgnoreCase)); if (r != null) { var m = System.Text.RegularExpressions.Regex.Match(r, @"bytes=(\d*)-(\d*)\s*$"); long u; if (m.Success && m.Groups[1].Length + m.Groups[2].Length > 0) { part = true; if (m.Groups[1].Length == 0) { long.TryParse(m.Groups[2].Value, out u); from = Math.Max(0, n - u); } else { long.TryParse(m.Groups[1].Value, out from); if (long.TryParse(m.Groups[2].Value, out u)) to = Math.Min(to, u); } if (from > to) { say("416 Range Not Satisfiable", "Content-Range: bytes */" + n + "\r\nContent-Length: 0\r\n", null); return; } } }
      bool down = p.EndsWith("/d"); say(part ? "206 Partial Content" : "200 OK", "Content-Type: " + Mime(file) + "\r\nAccept-Ranges: bytes\r\nContent-Length: " + (to - from + 1) + "\r\n" + (part ? "Content-Range: bytes " + from + "-" + to + "/" + n + "\r\n" : "") + (down ? "Content-Disposition: attachment; filename=\"video" + Path.GetExtension(file) + "\"; filename*=UTF-8''" + Uri.EscapeDataString(Path.GetFileName(file)) + "\r\n" : ""), null); if (head) return;
      f.Position = from; var buf = new byte[1 << 16]; long left = to - from + 1, sent = 0; int last = -1; while (left > 0 && !off) { int k = f.Read(buf, 0, (int)Math.Min(buf.Length, left)); if (k <= 0) return; s.Write(buf, 0, k); left -= k; sent += k; int pc = (int)((from + sent) * 100 / n); if (down && pc != last && Note != null) { last = pc; Note(pc >= 100 ? "휴대폰으로 다 보냈습니다." : "휴대폰으로 보내는 중  " + pc + "%"); } }
    }
  }
  public void Dispose() { off = true; try { srv.Stop(); } catch { } lock (open) foreach (var c in open.ToArray()) try { c.Close(); } catch { } }
}
