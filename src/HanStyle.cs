// 홍랑 「한복」 설치형 공용 모양: 색 4가지(먹·상아·진홍·금) + 글꼴(제목만 송명, 나머지는 맑은 고딕).
// 송명을 못 찾으면 맑은 고딕으로 바뀐다(설치·제거·파일 고르기는 글꼴이 없어도 그대로 동작).
// Setup/Uninstall/Picker 가 함께 컴파일한다. C# 5 문법만 쓴다. (UTF-8 BOM 으로 저장)
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.IO;
using System.Windows.Forms;

static class Han {
  public static readonly Color Ink = Color.FromArgb(0x1C, 0x15, 0x12);       // 먹
  public static readonly Color Ivory = Color.FromArgb(0xF4, 0xEA, 0xDB);     // 상아
  public static readonly Color Crimson = Color.FromArgb(0x9B, 0x1E, 0x1C);   // 진홍
  public static readonly Color Gold = Color.FromArgb(0xA4, 0x7B, 0x2C);      // 금
  public static readonly Color Muted = Color.FromArgb(0x5C, 0x4D, 0x43);     // 상아 위 흐린 글씨
  public static readonly Color SubOnInk = Color.FromArgb(0xB8, 0xAC, 0x9C);  // 먹 위 흐린 상아 (대비 7 이상)

  static readonly PrivateFontCollection pfc = new PrivateFontCollection();
  static readonly System.Collections.Generic.List<IntPtr> pins = new System.Collections.Generic.List<IntPtr>();
  static readonly System.Collections.Generic.Dictionary<string, FontFamily> fams = new System.Collections.Generic.Dictionary<string, FontFamily>();

  public static void AddFile(string path) {
    try { if (File.Exists(path)) pfc.AddFontFile(path); } catch { }
  }
  public static void AddBytes(byte[] data) {
    try {
      IntPtr p = System.Runtime.InteropServices.Marshal.AllocCoTaskMem(data.Length);   // 프로그램이 끝날 때까지 붙잡아 둔다
      System.Runtime.InteropServices.Marshal.Copy(data, 0, p, data.Length);
      pfc.AddMemoryFont(p, data.Length); pins.Add(p);
    } catch { }
  }
  public static void AddDir(string dir) {
    try {
      foreach (var f in Directory.GetFiles(dir, "*.ttf")) AddFile(f);
    } catch { }
  }

  static FontFamily Fam(string name) {
    FontFamily f = null;
    if (fams.TryGetValue(name, out f)) return f;
    try { foreach (var x in pfc.Families) if (x.Name == name) { f = x; break; } } catch { }
    fams[name] = f; return f;
  }

  // 큰 제목만 송명. 본문·단추·안내문은 맑은 고딕. 송명이 없으면 맑은 고딕.
  public static Font Title(float size) {
    try { var f = Fam("Song Myung"); if (f != null && f.IsStyleAvailable(FontStyle.Regular)) return new Font(f, size, FontStyle.Regular, GraphicsUnit.Point); } catch { }
    return new Font("Malgun Gothic", size, FontStyle.Bold);
  }
  public static Font Body(float size, bool bold) { return new Font("Malgun Gothic", size, bold ? FontStyle.Bold : FontStyle.Regular); }
  // 폼이 닫힐 때 호출: 폼과 안의 모든 칸이 쓰던 글꼴(Body·Title·new Font)을 풀어 놓는다.
  public static void DisposeFonts(Control root) {
    try {
      var seen = new System.Collections.Generic.List<Font>();
      Collect(root, seen);
      foreach (var f in seen) { try { f.Dispose(); } catch { } }
    } catch { }
  }
  static void Collect(Control c, System.Collections.Generic.List<Font> seen) {
    var f = c.Font; if (f != null && !seen.Contains(f)) seen.Add(f);
    foreach (Control k in c.Controls) Collect(k, seen);
  }
  public static bool HasFonts { get { return Fam("Song Myung") != null; } }

  // 글자는 GDI+ 로 그려야 불러온 글꼴이 보인다(기본 GDI 는 설치되지 않은 글꼴을 못 찾음). 입력칸은 IME 때문에 그대로 둔다.
  public static void Compat(Control c) {
    var l = c as Label; if (l != null) l.UseCompatibleTextRendering = true;
    var b = c as ButtonBase; if (b != null && !(b is CheckBox)) b.UseCompatibleTextRendering = true;
    foreach (Control k in c.Controls) Compat(k);
  }

  // 상아 바탕 위 단추. 주 단추 = 진홍 바탕 + 금 테두리 + 상아 글씨, 보조 = 상아 바탕 + 금 테두리 + 먹 글씨
  public static void StyleButton(Button b, bool primary) {
    b.FlatStyle = FlatStyle.Flat; b.UseVisualStyleBackColor = false; b.Cursor = Cursors.Hand;
    b.FlatAppearance.BorderColor = Gold; b.FlatAppearance.BorderSize = 1;
    if (primary) {
      b.BackColor = Crimson; b.ForeColor = Ivory; b.Font = Body(b.Font.Size, true);
      b.FlatAppearance.MouseOverBackColor = Color.FromArgb(0xB3, 0x2A, 0x27); b.FlatAppearance.MouseDownBackColor = Color.FromArgb(0x7E, 0x16, 0x15);
    } else {
      b.BackColor = Ivory; b.ForeColor = Ink; b.Font = Body(b.Font.Size, false);
      b.FlatAppearance.MouseOverBackColor = Color.FromArgb(0xE8, 0xDA, 0xC4); b.FlatAppearance.MouseDownBackColor = Color.FromArgb(0xDC, 0xCB, 0xB0);
    }
  }

  // 「깃」: 상아 사선 띠 + 진홍 가장자리 띠. 띠 오른쪽 위 끝이 right 에 닿는다. 왼쪽 끝 x 를 돌려준다.
  public static float DrawFlag(Graphics g, float right, float top, float h, float k) {
    var old = g.SmoothingMode; g.SmoothingMode = SmoothingMode.AntiAlias;
    float slant = Math.Min(22f * k, h * 0.5f), wv = 24f * k, wc = 7f * k;
    float x0 = right - slant - wv - wc;
    using (var ib = new SolidBrush(Ivory))
      g.FillPolygon(ib, new[] { new PointF(x0 + slant, top), new PointF(x0 + slant + wv, top), new PointF(x0 + wv, top + h), new PointF(x0, top + h) });
    using (var cb = new SolidBrush(Crimson))
      g.FillPolygon(cb, new[] { new PointF(x0 + slant + wv, top), new PointF(right, top), new PointF(x0 + wv + wc, top + h), new PointF(x0 + wv, top + h) });
    g.SmoothingMode = old;
    return x0;
  }

  // 먹빛 띠(비단) + 상아 제품 이름(송명) + 오른쪽 끝 깃 + 紅狼 도장(깃과 겹치지 않음) + 아래에 진홍 가는 선, 금 1px 선.
  // 띠 높이 전체가 r.Height. 큰 창(높이 80k 이상)이면 아이콘·설명 줄도 그린다.
  public static void PaintBand(Graphics g, Rectangle r, float k, string title, string sub, Icon icon) {
    g.SmoothingMode = SmoothingMode.AntiAlias; g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit;
    int cl = Math.Max(2, (int)Math.Round(3 * k)), gl = 1;
    int bh = r.Height - cl - gl;
    using (var ink = new SolidBrush(Ink)) g.FillRectangle(ink, r.X, r.Y, r.Width, bh);
    using (var cb = new SolidBrush(Crimson)) g.FillRectangle(cb, r.X, r.Y + bh, r.Width, cl);
    using (var gb = new SolidBrush(Gold)) g.FillRectangle(gb, r.X, r.Y + bh + cl, r.Width, gl);
    float fx = DrawFlag(g, r.Right, r.Y, bh, k);
    bool big = bh >= 80 * k;
    float ss = Math.Min(54f * k, bh * (big ? 0.62f : 0.86f)), sx = fx - 16f * k - ss, sy = r.Y + (bh - ss) / 2f;
    float x = 28 * k;
    if (icon != null && big) { int s = (int)(56 * k); g.DrawIcon(icon, new Rectangle((int)x, (int)(r.Y + (bh - s) / 2f), s, s)); x += s + 16 * k; }
    else if (!big) x = 24 * k;
    using (var f1 = Title(big ? 22f : 15f))
    using (var wb = new SolidBrush(Ivory)) {
      float th = g.MeasureString(title, f1).Height;
      float ty = !string.IsNullOrEmpty(sub) && big ? r.Y + 20 * k : r.Y + (bh - th) / 2f;
      g.DrawString(title, f1, wb, x, ty);
    }
    if (!string.IsNullOrEmpty(sub) && big)
      using (var f2 = Body(10f, false))
      using (var sb = new SolidBrush(SubOnInk)) g.DrawString(sub, f2, sb, x + 2 * k, r.Y + 62 * k);
    // 도장: 상아 바탕 사각 + 금 속테두리 + 진홍 글씨 「紅狼」
    using (var ib = new SolidBrush(Ivory)) g.FillRectangle(ib, sx, sy, ss, ss);
    using (var gp = new Pen(Gold, Math.Max(1f, k))) g.DrawRectangle(gp, sx + 3 * k, sy + 3 * k, ss - 6 * k, ss - 6 * k);
    if (big) {
      using (var sf = Title(Math.Max(8f, ss / k * 0.28f)))
      using (var crb = new SolidBrush(Crimson)) {
        var fmt = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center };
        g.DrawString("紅", sf, crb, new RectangleF(sx, sy + 2 * k, ss, ss / 2f), fmt);
        g.DrawString("狼", sf, crb, new RectangleF(sx, sy + ss / 2f - 2 * k, ss, ss / 2f), fmt);
      }
    } else {
      // 작은 띠: 글자 크기를 칸 높이(픽셀)에 맞추고 칸마다 가운데에 놓아 두 글자가 다 들어가게 한다.
      float cell = (ss - 6 * k) / 2f;
      using (var sf = new Font("Malgun Gothic", Math.Max(8f, cell * 0.85f), FontStyle.Bold, GraphicsUnit.Pixel))
      using (var crb = new SolidBrush(Crimson)) {
        var fmt = new StringFormat(StringFormat.GenericTypographic) { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center, FormatFlags = StringFormatFlags.NoWrap | StringFormatFlags.NoClip };
        g.DrawString("紅", sf, crb, new RectangleF(sx, sy + 3 * k, ss, cell), fmt);
        g.DrawString("狼", sf, crb, new RectangleF(sx, sy + 3 * k + cell, ss, cell), fmt);
      }
    }
  }
}

// 손으로 그린 확인 칸: 상아 바탕 + 금 테두리, 켜지면 진홍 체크. 눌러서 켜고 끄는 일은 CheckBox 와 같다.
class HanCheck : CheckBox {
  public HanCheck() {
    SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer, true);
    Cursor = Cursors.Hand;
  }
  protected override void OnPaint(PaintEventArgs e) {
    var g = e.Graphics; float k = DeviceDpi / 96f;
    g.Clear(Parent != null ? Parent.BackColor : Han.Ivory);
    g.SmoothingMode = SmoothingMode.AntiAlias; g.TextRenderingHint = TextRenderingHint.ClearTypeGridFit;
    float s = 18f * k, y = (Height - s) / 2f;
    using (var bb = new SolidBrush(Color.FromArgb(0xFB, 0xF6, 0xEC))) g.FillRectangle(bb, 1, y, s, s);
    using (var bp = new Pen(Focused && ShowFocusCues ? Han.Crimson : Han.Gold, Math.Max(1f, k))) g.DrawRectangle(bp, 1, y, s, s);
    if (Checked)
      using (var cp = new Pen(Han.Crimson, 2.6f * k) { StartCap = LineCap.Round, EndCap = LineCap.Round, LineJoin = LineJoin.Round })
        g.DrawLines(cp, new[] { new PointF(1 + s * 0.2f, y + s * 0.54f), new PointF(1 + s * 0.42f, y + s * 0.76f), new PointF(1 + s * 0.82f, y + s * 0.24f) });
    var tr = new RectangleF(1 + s + 8 * k, 0, Width - s - 10 * k, Height);
    using (var tb = new SolidBrush(ForeColor))
    using (var fmt = new StringFormat { LineAlignment = StringAlignment.Center, Trimming = StringTrimming.EllipsisCharacter, FormatFlags = StringFormatFlags.NoWrap })
      g.DrawString(Text, Font, tb, tr, fmt);
  }
}
