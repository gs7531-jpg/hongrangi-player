// 리소스 복사: ResCopy.exe <원본(리소스 제공) exe/dll> <대상 exe>
// 대상의 버전 정보(RT_VERSION)와 아이콘(RT_GROUP_ICON/RT_ICON)을 원본 것으로 바꾼다.
// 대상의 아이콘 그룹 이름은 그대로 둔다: mpv 는 창 아이콘을 "IDI_ICON1" 이라는 이름으로 불러오므로
// 같은 이름 아래에 원본 아이콘 그룹을 넣어야 창·작업 관리자·탐색기 아이콘이 모두 바뀐다.
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Runtime.InteropServices;

static class ResCopy {
  [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern IntPtr LoadLibraryEx(string f, IntPtr h, uint flags);
  [DllImport("kernel32.dll")] static extern bool FreeLibrary(IntPtr h);
  delegate bool EnumNameProc(IntPtr h, IntPtr type, IntPtr name, IntPtr l);
  delegate bool EnumLangProc(IntPtr h, IntPtr type, IntPtr name, ushort lang, IntPtr l);
  [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool EnumResourceNames(IntPtr h, IntPtr type, EnumNameProc cb, IntPtr l);
  [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool EnumResourceLanguages(IntPtr h, IntPtr type, IntPtr name, EnumLangProc cb, IntPtr l);
  [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern IntPtr FindResourceEx(IntPtr h, IntPtr type, IntPtr name, ushort lang);
  [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr LoadResource(IntPtr h, IntPtr r);
  [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr LockResource(IntPtr r);
  [DllImport("kernel32.dll", SetLastError = true)] static extern uint SizeofResource(IntPtr h, IntPtr r);
  [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern IntPtr BeginUpdateResource(string f, bool del);
  [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool UpdateResource(IntPtr h, IntPtr type, IntPtr name, ushort lang, byte[] data, uint size);
  [DllImport("kernel32.dll", SetLastError = true)] static extern bool EndUpdateResource(IntPtr h, bool discard);

  const uint LOAD_LIBRARY_AS_DATAFILE = 0x2, LOAD_LIBRARY_AS_IMAGE_RESOURCE = 0x20;
  const int RT_ICON = 3, RT_GROUP_ICON = 14, RT_VERSION = 16;

  class Res { public int Type; public int Id; public string Name; public ushort Lang; public byte[] Data; }

  static bool IsInt(IntPtr p) { return ((long)p >> 16) == 0; }

  static List<Res> Read(string file, int type) {
    var list = new List<Res>();
    IntPtr h = LoadLibraryEx(file, IntPtr.Zero, LOAD_LIBRARY_AS_DATAFILE | LOAD_LIBRARY_AS_IMAGE_RESOURCE);
    if (h == IntPtr.Zero) throw new Win32Exception();
    try {
      EnumResourceNames(h, (IntPtr)type, (m, t, n, l) => {
        EnumResourceLanguages(m, t, n, (m2, t2, n2, lang, l2) => {
          IntPtr r = FindResourceEx(m2, t2, n2, lang);
          uint size = SizeofResource(m2, r);
          var data = new byte[size];
          Marshal.Copy(LockResource(LoadResource(m2, r)), data, 0, (int)size);
          list.Add(new Res { Type = type, Id = IsInt(n2) ? (int)n2 : 0, Name = IsInt(n2) ? null : Marshal.PtrToStringUni(n2), Lang = lang, Data = data });
          return true;
        }, IntPtr.Zero);
        return true;
      }, IntPtr.Zero);
    } finally { FreeLibrary(h); }
    return list;
  }

  static void Put(IntPtr u, Res r, byte[] data) {
    IntPtr name = r.Name == null ? (IntPtr)r.Id : Marshal.StringToHGlobalUni(r.Name);
    try {
      if (!UpdateResource(u, (IntPtr)r.Type, name, r.Lang, data, data == null ? 0u : (uint)data.Length)) throw new Win32Exception();
    } finally { if (r.Name != null) Marshal.FreeHGlobal(name); }
  }

  static int Main(string[] a) {
    string src = a[0], dst = a[1];
    var srcVer = Read(src, RT_VERSION); var srcGroups = Read(src, RT_GROUP_ICON); var srcIcons = Read(src, RT_ICON);
    var dstVer = Read(dst, RT_VERSION); var dstGroups = Read(dst, RT_GROUP_ICON); var dstIcons = Read(dst, RT_ICON);
    if (srcVer.Count == 0 || srcGroups.Count == 0) throw new Exception("source has no version or icon");
    IntPtr u = BeginUpdateResource(dst, false);
    if (u == IntPtr.Zero) throw new Win32Exception();
    foreach (var r in dstVer) Put(u, r, null);
    foreach (var r in dstIcons) Put(u, r, null);
    foreach (var r in dstGroups) Put(u, r, null);
    foreach (var r in srcVer) Put(u, r, r.Data);
    foreach (var r in srcIcons) Put(u, r, r.Data);
    // 원본 그룹 그대로 + 대상이 쓰던 그룹 이름(예: IDI_ICON1)에도 같은 그룹을 넣는다
    var g = srcGroups[0];
    Put(u, g, g.Data);
    foreach (var r in dstGroups)
      if (!(r.Name == null && r.Id == g.Id)) Put(u, new Res { Type = RT_GROUP_ICON, Id = r.Id, Name = r.Name, Lang = g.Lang }, g.Data);
    if (!EndUpdateResource(u, false)) throw new Win32Exception();
    var names = new List<string>(); foreach (var r in dstGroups) names.Add(r.Name ?? ("#" + r.Id));
    Console.WriteLine("version " + dstVer.Count + "->" + srcVer.Count + ", icons " + dstIcons.Count + "->" + srcIcons.Count + ", groups [" + string.Join(",", names) + "] -> source group");
    return 0;
  }
}
