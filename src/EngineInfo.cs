using System.Reflection;
[assembly: AssemblyTitle("틀음")]
[assembly: AssemblyProduct("틀음")]
[assembly: AssemblyDescription("틀음 재생 엔진 (mpv 기반)")]
[assembly: AssemblyCompany("홍랑")]
[assembly: AssemblyCopyright("틀음 · mpv 엔진 기반 (GPLv2+)")]
[assembly: AssemblyVersion("1.6.1.0")]
[assembly: AssemblyFileVersion("1.6.1.0")]

// Used only to produce Windows EXE version and icon resources during packaging.
// The build copies those resources to the released engine and discards the stub.
internal static class EngineInfo
{
    private static void Main() { }
}
