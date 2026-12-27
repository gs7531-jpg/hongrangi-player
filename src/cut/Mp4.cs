// 시각을 손대지 않고 프레임 조각을 이어 붙이기 위한 작은 MP4 쓰기.
// ffmpeg 의 이어 붙이기(concat)는 조각마다 다른 H.264 머리말(SPS/PPS)을 하나만 남기므로 직접 쓴다.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

class Sample { public long Pos, Pts; public int Size; public bool Key; public double Time; }

static class Nal {
  // Annex-B 바이트열 → (시작, 길이) 목록
  public static List<int[]> Split(byte[] b, int n) {
    var r = new List<int[]>(); int st = -1;
    for (int i = 0; i + 2 < n; i++) {
      if (b[i + 2] > 1) { i += 2; continue; }
      if (b[i] == 0 && b[i + 1] == 0 && b[i + 2] == 1) {
        if (st >= 0) { int e = i; while (e > st && b[e - 1] == 0) e--; if (e > st) r.Add(new[] { st, e - st }); }
        st = i + 3; i += 2;
      }
    }
    if (st >= 0) { int e = n; while (e > st + 1 && b[e - 1] == 0) e--; if (e > st) r.Add(new[] { st, e - st }); }
    return r;
  }
  public static int Type(string codec, byte first) { return codec == "h264" ? first & 31 : (first >> 1) & 63; }
  public static bool Param(string codec, int t) { return codec == "h264" ? t == 7 || t == 8 || t == 13 : t >= 32 && t <= 34; }
  // 파라미터 묶음 번호 (Exp-Golomb)
  public static int Id(string codec, int type, byte[] nal) {
    var rb = new List<byte>(); int z = 0;
    for (int i = 0; i < nal.Length && rb.Count < 200; i++) { if (z >= 2 && nal[i] == 3) { z = 0; continue; } z = nal[i] == 0 ? z + 1 : 0; rb.Add(nal[i]); }
    int bit = codec == "h264" ? (type == 7 ? 32 : 8) : 16;
    Func<int> one = () => { if (bit / 8 >= rb.Count) return 1; int v = rb[bit / 8] >> (7 - bit % 8) & 1; bit++; return v; };
    int zeros = 0; while (one() == 0 && zeros < 20) zeros++;
    int x = 1; for (int i = 0; i < zeros; i++) x = x * 2 + one(); return x - 1;
  }
}

class Mp4Track {
  public bool Video; public int Scale, W, H; public byte[] Entry; public string Lang = "und";
  public List<long> Pts = new List<long>(); public List<int> Sizes = new List<int>(); public List<long> Offs = new List<long>(); public List<bool> Keys = new List<bool>();
  public long End;
}

class Mp4Writer : IDisposable {
  readonly FileStream f; readonly long mdat; public readonly List<Mp4Track> Tracks = new List<Mp4Track>();
  public Mp4Writer(string path) {
    f = new FileStream(path, FileMode.CreateNew, FileAccess.ReadWrite, FileShare.None, 1 << 20);
    Raw(Box("ftyp", Cat(A("isom"), U32(512), A("isom"), A("iso6"), A("mp41"))));
    mdat = f.Position; Raw(U32(1)); Raw(A("mdat")); Raw(U64(16));
  }
  void Raw(byte[] b) { f.Write(b, 0, b.Length); }
  public void Add(Mp4Track t, byte[] data, int off, int n, long pts, bool key) {
    t.Offs.Add(f.Position); t.Sizes.Add(n); t.Pts.Add(pts); t.Keys.Add(key); f.Write(data, off, n);
  }
  public static byte[] A(string s) { return Encoding.ASCII.GetBytes(s); }
  public static byte[] U16(int v) { return new[] { (byte)(v >> 8), (byte)v }; }
  public static byte[] U32(long v) { return new[] { (byte)(v >> 24), (byte)(v >> 16), (byte)(v >> 8), (byte)v }; }
  public static byte[] U64(long v) { return Cat(U32(v >> 32 & 0xffffffffL), U32(v & 0xffffffffL)); }
  public static byte[] Cat(params byte[][] p) { var r = new byte[p.Sum(x => x.Length)]; int o = 0; foreach (var x in p) { Buffer.BlockCopy(x, 0, r, o, x.Length); o += x.Length; } return r; }
  public static byte[] Box(string t, params byte[][] p) { var b = Cat(p); return Cat(U32(b.Length + 8), A(t), b); }
  static byte[] Table(string t, int count, MemoryStream body) { return Box(t, U32(0), U32(count), body.ToArray()); }
  static void W32(MemoryStream m, long v) { m.WriteByte((byte)(v >> 24)); m.WriteByte((byte)(v >> 16)); m.WriteByte((byte)(v >> 8)); m.WriteByte((byte)v); }
  static readonly byte[] Unity = Cat(U32(0x10000), U32(0), U32(0), U32(0), U32(0x10000), U32(0), U32(0), U32(0), U32(0x40000000));

  byte[] Trak(Mp4Track t, int id, int movie) {
    int n = t.Pts.Count; var sorted = t.Pts.ToArray(); Array.Sort(sorted);
    // 같은 시각이 겹치면 1틱씩 밀어 시각이 거꾸로 가지 않게 한다
    long shift = 0; for (int i = 0; i < n; i++) shift = Math.Max(shift, sorted[i] - t.Pts[i]);
    long end = Math.Max(t.End, n > 0 ? sorted[n - 1] + 1 : 0), first = n > 0 ? sorted[0] : 0;
    var stts = new MemoryStream(); int cs = 0; long run = 0, prev = -1;
    for (int i = 0; i < n; i++) { long d = (i + 1 < n ? sorted[i + 1] : end) - sorted[i]; if (d == prev) run++; else { if (run > 0) { W32(stts, run); W32(stts, prev); cs++; } prev = d; run = 1; } }
    if (run > 0) { W32(stts, run); W32(stts, prev); cs++; }
    var ctts = new MemoryStream(); int cc = 0; run = 0; prev = -1;
    for (int i = 0; i < n; i++) { long d = t.Pts[i] - sorted[i] + shift; if (d == prev) run++; else { if (run > 0) { W32(ctts, run); W32(ctts, prev); cc++; } prev = d; run = 1; } }
    if (run > 0) { W32(ctts, run); W32(ctts, prev); cc++; }
    var stsz = new MemoryStream(); W32(stsz, 0); W32(stsz, n); foreach (int s in t.Sizes) W32(stsz, s);
    var co = new MemoryStream(); foreach (long o in t.Offs) { W32(co, o >> 32); W32(co, o & 0xffffffffL); }
    var ss = new MemoryStream(); int ks = 0; for (int i = 0; i < n; i++) if (t.Keys[i]) { W32(ss, i + 1); ks++; }
    var stbl = new List<byte[]> { Box("stsd", U32(0), U32(1), t.Entry), Table("stts", cs, stts) };
    if (shift > 0 || t.Video) stbl.Add(Table("ctts", cc, ctts));
    if (t.Video) stbl.Add(Table("stss", ks, ss));
    stbl.Add(Box("stsc", U32(0), U32(1), U32(1), U32(1), U32(1))); stbl.Add(Box("stsz", U32(0), stsz.ToArray())); stbl.Add(Table("co64", n, co));
    long md = end - first, mv = (long)Math.Round((double)md * movie / t.Scale), lead = (long)Math.Round((double)first * movie / t.Scale);
    var edits = new List<byte[]>(); 
    if (lead > 0) edits.Add(Cat(U64(lead), U64(-1), U32(0x10000)));
    edits.Add(Cat(U64(mv), U64(shift), U32(0x10000)));
    var tkhd = Box("tkhd", U32(0x01000003), U64(0), U64(0), U32(id), U32(0), U64(mv + lead), U64(0), U16(0), U16(0), U16(t.Video ? 0 : 0x100), U16(0), Unity, U32((long)t.W << 16), U32((long)t.H << 16));
    var l = (t.Lang ?? "").Length == 3 && t.Lang.All(c => c >= 'a' && c <= 'z') ? t.Lang : "und"; int lc = (l[0] - 96) << 10 | (l[1] - 96) << 5 | (l[2] - 96);
    var mdia = Box("mdia", Box("mdhd", U32(0x01000000), U64(0), U64(0), U32(t.Scale), U64(md), U16(lc), U16(0)),
      Box("hdlr", U32(0), U32(0), A(t.Video ? "vide" : "soun"), U64(0), U32(0), A("t\0")),
      Box("minf", t.Video ? Box("vmhd", U32(1), U64(0)) : Box("smhd", U32(0), U32(0)), Box("dinf", Box("dref", U32(0), U32(1), Box("url ", U32(1)))), Box("stbl", stbl.ToArray())));
    return Box("trak", tkhd, Box("edts", Box("elst", new[] { U32(0x01000000), U32(edits.Count) }.Concat(edits).ToArray())), mdia);
  }
  public void Finish() {
    long end = f.Position; const int mv = 90000; double len = 0;
    foreach (var t in Tracks) len = Math.Max(len, (double)t.End / t.Scale);
    var parts = new List<byte[]> { Box("mvhd", U32(0x01000000), U64(0), U64(0), U32(mv), U64((long)(len * mv)), U32(0x10000), U16(0x100), U16(0), U64(0), Unity, U64(0), U64(0), U64(0), U32(Tracks.Count + 1)) };
    int id = 1; foreach (var t in Tracks) parts.Add(Trak(t, id++, mv));
    Raw(Box("moov", parts.ToArray()));
    f.Position = mdat + 8; Raw(U64(end - mdat)); f.Flush();
  }
  public void Dispose() { f.Dispose(); }

  // ---- 견본 MP4 에서 stsd 항목 하나를 꺼낸다 ----
  static byte[] Find(byte[] b, int s, int e, string name, int nth) {
    while (s + 8 <= e) {
      long n = (long)b[s] << 24 | (long)b[s + 1] << 16 | (long)b[s + 2] << 8 | b[s + 3]; int h = 8;
      if (n == 1) { n = 0; for (int i = 8; i < 16; i++) n = n << 8 | b[s + i]; h = 16; } if (n == 0) n = e - s; if (n < h || s + n > e) return null;
      if (Encoding.ASCII.GetString(b, s + 4, 4) == name && nth-- == 0) { var r = new byte[n - h]; Buffer.BlockCopy(b, s + h, r, 0, r.Length); return r; }
      s += (int)n;
    }
    return null;
  }
  public static byte[] StsdOf(string mp4) {
    var b = File.ReadAllBytes(mp4); var x = Find(b, 0, b.Length, "moov", 0);
    foreach (var n in new[] { "trak", "mdia", "minf", "stbl", "stsd" }) { if (x == null) throw new CutError("형식 정보를 읽지 못했습니다."); x = Find(x, 0, x.Length, n, 0); }
    if (x == null) throw new CutError("형식 정보를 읽지 못했습니다.");
    int len = x[8] << 24 | x[9] << 16 | x[10] << 8 | x[11]; var r = new byte[len]; Buffer.BlockCopy(x, 8, r, 0, len); return r;
  }
  // 영상 stsd 항목(머리 86바이트) 안의 상자 하나를 바꾸고 이름표(avc1/avc3/hev1)를 정한다
  public static byte[] Patch(byte[] entry, string tag, string box, byte[] body) {
    var parts = new List<byte[]>(); int s = 86; bool done = false;
    while (s + 8 <= entry.Length) {
      int n = entry[s] << 24 | entry[s + 1] << 16 | entry[s + 2] << 8 | entry[s + 3]; if (n < 8 || s + n > entry.Length) break;
      if (body != null && Encoding.ASCII.GetString(entry, s + 4, 4) == box) { parts.Add(Box(box, body)); done = true; }
      else { var c = new byte[n]; Buffer.BlockCopy(entry, s, c, 0, n); parts.Add(c); }
      s += n;
    }
    if (body != null && !done) parts.Add(Box(box, body));
    var head = new byte[78]; Buffer.BlockCopy(entry, 8, head, 0, 78);
    return Box(tag, new[] { head }.Concat(parts).ToArray());
  }
  public static byte[] AvcC(List<byte[]> sps, List<byte[]> pps) {
    var best = sps.OrderByDescending(x => x[1]).First(); byte lvl = sps.Max(x => x[3]);
    var r = new List<byte[]> { new byte[] { 1, best[1], best[2], lvl, 0xFF, (byte)(0xE0 | sps.Count) } };
    foreach (var s in sps) { r.Add(U16(s.Length)); r.Add(s); }
    r.Add(new[] { (byte)pps.Count }); foreach (var p in pps) { r.Add(U16(p.Length)); r.Add(p); }
    if (best[1] == 100 || best[1] == 110 || best[1] == 122 || best[1] == 244) {
      // chroma_format_idc, bit depth: SPS 앞부분에서 읽는다
      var b = best; int bit = 32; Func<int> one = () => { int v = b[bit / 8] >> (7 - bit % 8) & 1; bit++; return v; };
      Func<int> ue = () => { int z = 0; while (one() == 0 && z < 20) z++; int x = 1; for (int i = 0; i < z; i++) x = x * 2 + one(); return x - 1; };
      ue(); int cf = ue(); if (cf == 3) one(); int bl = ue(), bc = ue();
      r.Add(new[] { (byte)(0xFC | cf), (byte)(0xF8 | bl), (byte)(0xF8 | bc), (byte)0 });
    }
    return Cat(r.ToArray());
  }
}
