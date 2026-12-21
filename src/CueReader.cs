// Local text subtitles with optional Windows narration. The helper has no GUI and never writes a file.
// Output is UTF-8, one cue per line: start_ms <TAB> end_ms <TAB> text.
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;

[assembly: AssemblyTitle("틀음 자막 탐색기")]
[assembly: AssemblyProduct("틀음")]
[assembly: AssemblyCompany("홍랑")]
[assembly: AssemblyVersion("1.6.1.0")]
[assembly: AssemblyFileVersion("1.6.1.0")]

static class CueReader {
  const int MaxBytes = 8 * 1024 * 1024;
  const int MaxRows = 20000;
  static readonly Regex Time = new Regex(@"^(?:(\d{1,3}):)?(\d{1,2}):(\d{2})[.,](\d{1,3})(?:\s|$)", RegexOptions.CultureInvariant);
  class Cue {
    public int Start, End;
    public string Text;
  }
  static int ParseTime(string s) {
    var m = Time.Match(s.Trim());
    if (!m.Success) return -1;
    int hours = m.Groups[1].Success ? int.Parse(m.Groups[1].Value) : 0;
    int mins = int.Parse(m.Groups[2].Value), secs = int.Parse(m.Groups[3].Value);
    if (mins > 59 || secs > 59 || hours > 500) return -1;
    return ((hours * 60 + mins) * 60 + secs) * 1000 + int.Parse(m.Groups[4].Value.PadRight(3, '0'));
  }
  static string Clean(string text, bool ass) {
    if (ass) text = text.Replace("\\N", " ").Replace("\\n", " ").Replace("\\h", " ");
    var sb = new StringBuilder();
    char closing = '\0';
    foreach (char c in text) {
      if (closing != '\0') { if (c == closing) closing = '\0'; continue; }
      if (c == '{' || (!ass && c == '<')) { closing = c == '{' ? '}' : '>'; continue; }
      sb.Append(c);
      if (sb.Length >= 1200) break;
    }
    var plain = WebUtility.HtmlDecode(sb.ToString());
    var result = new StringBuilder();
    bool space = true;
    foreach (char c in plain) {
      if (char.IsWhiteSpace(c) || char.IsControl(c)) {
        if (!space) result.Append(' ');
        space = true;
      } else {
        if (c == '{' || c == '}' || c == '\\') continue;
        result.Append(c);
        space = false;
      }
      if (result.Length >= 320 && !char.IsHighSurrogate(c)) break;
    }
    return result.ToString().Trim();
  }
  static void Add(List<Cue> rows, int a, int b, string text, bool ass) {
    if (a < 0 || b <= a || rows.Count >= MaxRows) return;
    var plain = Clean(text, ass);
    if (plain.Length != 0) rows.Add(new Cue {Start=a, End=b, Text=plain});
  }
  static List<Cue> Parse(string text, bool ass) {
    var rows = new List<Cue>();
    var body = new StringBuilder();
    int a = -1, b = -1;
    int startColumn = 1, endColumn = 2, textColumn = 9;
    bool events = false;
    using (var reader = new StringReader(text)) {
      string line;
      while ((line = reader.ReadLine()) != null && rows.Count < MaxRows) {
        line = line.Trim();
        if (line.Length > 65536) continue;
        if (ass) {
          if (line.StartsWith("[")) { events = line.Equals("[Events]", StringComparison.OrdinalIgnoreCase); continue; }
          if (!events) continue;
          if (line.StartsWith("Format:", StringComparison.OrdinalIgnoreCase)) {
            var fields = line.Substring(7).ToLowerInvariant().Split(',');
            for (int i=0; i<fields.Length; i++) {
              switch (fields[i].Trim()) {
                case "start": startColumn=i;break;
                case "end": endColumn=i;break;
                case "text": textColumn=i;break;
              }
            }
          } else if (line.StartsWith("Dialogue:", StringComparison.OrdinalIgnoreCase) && textColumn < 40 && startColumn < textColumn && endColumn < textColumn) {
            var col = line.Substring(9).Split(new[]{','},textColumn+1);
            if (col.Length > textColumn) Add(rows, ParseTime(col[startColumn]),ParseTime(col[endColumn]),col[textColumn],true);
          }
          continue;
        }
        int sep = line.IndexOf("-->",StringComparison.Ordinal);
        if (sep >= 0 && ParseTime(line.Substring(0,sep)) >= 0) {
          if (a >= 0) Add(rows,a,b,body.ToString(),false);
          a = ParseTime(line.Substring(0,sep)); b = ParseTime(line.Substring(sep+3));
          body.Length = 0;
        } else if (a >= 0 && line.Length == 0) {
          Add(rows,a,b,body.ToString(),false); a = -1; body.Length = 0;
        } else if (a>=0 && body.Length < 4096) body.Append(' ').Append(line);
      }
    }
    if (a>=0) Add(rows,a,b,body.ToString(),false);
    rows.Sort((x,y) => x.Start.CompareTo(y.Start));
    return rows;
  }
  static string Decode(byte[] data) {
    if (data.Length >= 2) {
      if (data[0]==255 && data[1]==254) return Encoding.Unicode.GetString(data,2,data.Length-2);
      if (data[0]==254 && data[1]==255) return Encoding.BigEndianUnicode.GetString(data,2,data.Length-2);
    }
    try { return new UTF8Encoding(false,true).GetString(data).TrimStart('\uFEFF'); }
    catch (DecoderFallbackException) { return Encoding.GetEncoding(949).GetString(data); }
  }
  static int Main(string[] args) {
    try {
      if (args.Length==3 && (args[0]=="--probe-voice" || args[0]=="--speak-voice")) return Narrator.Run(args);
      if (args.Length != 1) return 1;
      var path = Path.GetFullPath(args[0]);
      if (!Regex.IsMatch(path,@"^[A-Za-z]:[\\/]") || path.IndexOf(':',2)>=0) return 1;
      string ext = Path.GetExtension(path).ToLowerInvariant();
      bool ass = ext==".ass" || ext==".ssa";
      if (!ass && ext!=".srt" && ext!=".vtt") return 1;
      byte[] data;
      using (var f = new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.ReadWrite | FileShare.Delete)) {
        if (f.Length < 2 || f.Length > MaxBytes) return 2;
        using (var reader = new BinaryReader(f)) data=reader.ReadBytes((int)f.Length);
      }
      var rows=Parse(Decode(data),ass);
      if (rows.Count==0) return 3;
      using (var writer=new StreamWriter(Console.OpenStandardOutput(),new UTF8Encoding(false))) {
        int count=0;
        foreach (var cue in rows) {
          var line=cue.Start.ToString()+"\t"+cue.End.ToString()+"\t"+cue.Text;
          count+=Encoding.UTF8.GetByteCount(line)+2;
          if (count>MaxBytes) return 2;
          writer.WriteLine(line);
        }
      }
      return 0;
    } catch {return 4;}
  }
}

// Only this optional path needs the desktop System.Speech component.
// Receive one bounded cue in the child environment; never parse SSML or write an audio file.
static class Narrator {
  static string ReadCue() {
    string input=Environment.GetEnvironmentVariable("TEUREUM_VOICE_CUE");
    if (string.IsNullOrEmpty(input) || input.Length>512) return "";
    return Regex.Replace(input,@"[\s\p{Cc}\p{Cf}<>]+"," ").Trim();
  }
  public static int Run(string[] args) {
    int volume,rate;
    if (!int.TryParse(args[1],out volume) || volume<1 || volume>100 ||
        !int.TryParse(args[2],out rate) || rate < -5 || rate>10) return 1;
    string cue=ReadCue();
    if (cue.Length==0) return 10;
    string lang=Regex.IsMatch(cue,@"[가-힣ㄱ-ㆎ\u1100-\u11FF]") ? "ko" :
                Regex.IsMatch(cue,"[a-zA-Z]") ? "en" : "";
    using (var wave=new MemoryStream()) {
      using (var synth=new System.Speech.Synthesis.SpeechSynthesizer()) {
        synth.SetOutputToWaveStream(wave);
        string voice=null, fallback=null;
        foreach (var installed in synth.GetInstalledVoices()) {
          if (!installed.Enabled) continue;
          var info=installed.VoiceInfo;
          if (!info.Name.StartsWith("Microsoft ",StringComparison.OrdinalIgnoreCase)) continue;
          if (fallback==null) fallback=info.Name;
          if (info.Culture.TwoLetterISOLanguageName==lang) {voice=info.Name;break;}
        }
        if (voice==null && lang=="") voice=fallback;
        if (voice==null) return 11;
        synth.SelectVoice(voice);
        synth.Volume=volume;
        synth.Rate=rate;
        lang=synth.Voice.Culture.TwoLetterISOLanguageName;
        synth.Speak(cue);
        synth.SetOutputToNull();
      }
      if (wave.Length<=44) return 12;
      wave.Position=0;
      using (var player=new System.Media.SoundPlayer(wave)) {
        player.Load();
        if (!player.IsLoadCompleted) return 12;
        if (args[0]=="--speak-voice") {
          player.PlaySync();
          return 0;
        }
      }
      if (args[0]=="--probe-voice") {
        var buf=wave.GetBuffer();
        int peak=0;
        for (int i=64;i+1<wave.Length;i+=2)
          peak=Math.Max(peak,Math.Abs((int)BitConverter.ToInt16(buf,i)));
        using(var w=new StreamWriter(Console.OpenStandardOutput(),new UTF8Encoding(false)))
          w.WriteLine("{0} {1} {2}",lang,wave.Length,peak);
      }
    }
    return 0;
  }
}
