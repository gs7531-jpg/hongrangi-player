// Local, user-invoked text dialog. Never use SendKeys, attach input queues,
// or place subtitle text on the system clipboard. No file or network access.
using System;
using System.IO;
using System.Drawing;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using System.Windows.Forms;
[assembly:AssemblyTitle("틀음 대사 교정")]
[assembly:AssemblyProduct("틀음")]
[assembly:AssemblyVersion("4.0.0.0")]

namespace Teureum.Review {
public sealed class Cue {
    public int index, count;
    public bool review;
    public string period, source, translation;
}
public sealed class PanelForm : Form {
    static Color Ink=Color.FromArgb(25,40,53), Muted=Color.FromArgb(73,92,108);
    static Color Teal=Color.FromArgb(0,102,99), Warm=Color.FromArgb(144,63,14);
    public readonly TextBox Japanese, Korean;
    public readonly Button Apply, Cancel, Reset;
    public readonly Label Hint;
    private readonly Cue data;
    private readonly float scale;
    Font TitleFace,Strong,Entry,EntryJa,ClockFace;
    int Px(int n){return (int)Math.Round(n*scale);}
    private Label Word(string name,string value,Font face,Color color){
        var x=new Label {Name=name,Text=value,UseMnemonic=false,Font=face,
            ForeColor=color,BackColor=Color.Transparent,TextAlign=ContentAlignment.MiddleLeft};
        Controls.Add(x);
        return x;
    }
    private Button Act(string name,string label,bool main){
        var x=new Button{Name=name,Text=label,FlatStyle=FlatStyle.Flat,UseMnemonic=false,
            Cursor=Cursors.Hand,BackColor=main?Teal:Color.White,
            ForeColor=main?Color.White:Ink,Font=Strong};
        x.FlatAppearance.BorderColor=main?Teal:Color.FromArgb(195,206,214);
        x.FlatAppearance.MouseOverBackColor=main?Color.FromArgb(0,85,82):Color.FromArgb(237,244,246);
        Controls.Add(x);
        return x;
    }
    private TextBox Given(string name,string value,Font face){
        var t=new TextBox {Name=name,AcceptsReturn=true,AcceptsTab=false,
            Text=Lines(value),Multiline=true,WordWrap=true,MaxLength=1200,
            Font=face,ImeMode=ImeMode.NoControl,BorderStyle=BorderStyle.FixedSingle,
            AccessibleName=name=="ja"?"일본어 대사":"한국어 자막",ScrollBars=ScrollBars.Vertical,
            ForeColor=Ink,BackColor=Color.FromArgb(250,252,253)};
        Controls.Add(t);
        return t;
    }
    static string Lines(string value){return value.Replace("\r\n","\n").Replace("\n","\r\n");}
    static string ReadValue(TextBox t){return t.Text.Replace("\r\n","\n");}
    public string Source {get{return ReadValue(Japanese);}}
    public string Translation {get{return ReadValue(Korean);}}
    string Check(string value,string previous,int max,bool ko){
        if(value==previous)return null;
        value=value.Trim();
        if(value.Length<1)return "두 입력란을 모두 채워 주세요.";
        if(value.Length>max || value.Split('\n').Length>2)return "두 줄로 줄여 주세요.  일본어 220자 · 한국어 260자까지";
        if(Regex.IsMatch(value,@"[\x00-\x09\x0b-\x1f\x7f-\x9f\u200b\u2028-\u202e\u2066-\u2069\ufeff\ufffd<>{}\\]|-->"))
            return "자막 태그와 제어 문자는 쓸 수 없어요.";
        if(ko && !Regex.IsMatch(value,"[가-힣]"))return "한국어 번역을 입력해 주세요.";
        if(!ko && !Regex.IsMatch(value,"[ぁ-んァ-ヶ一-龯々ーa-zA-Z0-9０-９]"))return "일본어 대사를 확인해 주세요.";
        return null;
    }
    void RefreshCue(object sender,EventArgs e){
        var problem=Check(Source,data.source,220,false)??Check(Translation,data.translation,260,true);
        bool same=Source==data.source && Translation==data.translation;
        bool hold=Regex.IsMatch(data.source,@"^【(聞き取り不明|数値要確認|意味要確認)】");
        if(Source==data.source && hold && data.review && !same && !Translation.StartsWith("[")
             && !Translation.Contains("[일부 청취 불명]"))
            problem="원음을 확인했다면 일본어의 확인 표시도 지워 주세요.";
        Hint.Text=problem??(same ? "원음이 불분명하면 [청취 불명] 표시를 남겨 주세요." : "원본을 보존하고 한·일 자막을 새 버전으로 저장해요.");
        Hint.ForeColor=problem==null?Muted:Warm;
        Apply.Enabled=!same && problem==null;
        Apply.BackColor=Apply.Enabled?Teal:Color.FromArgb(225,235,237);
        Apply.FlatAppearance.BorderColor=Apply.Enabled?Teal:Color.FromArgb(219,229,233);
        Reset.Enabled=!same;
    }
    void LocateControls(){
        int w=ClientSize.Width,h=ClientSize.Height,left=Px(24),wide=w-left*2;
        int input=(h-Px(264))/2;
        if(input<Px(56))return;
        Controls["head"].SetBounds(left,Px(12),wide-Px(164),Px(40));
        Controls["index"].SetBounds(w-left-Px(155),Px(16),Px(155),Px(34));
        Controls["time"].SetBounds(left,Px(54),wide,Px(26));
        Controls["src"].SetBounds(left,Px(89),wide,Px(26));
        Japanese.SetBounds(left,Px(119),wide,input);
        Controls["dest"].SetBounds(left,Px(127)+input,wide,Px(26));
        Korean.SetBounds(left,Px(158)+input,wide,input);
        Hint.SetBounds(left,h-Px(101),wide,Px(30));
        Reset.SetBounds(left,h-Px(58),Px(102),Px(38));
        Cancel.SetBounds(w-left-Px(225),h-Px(58),Px(78),Px(38));
        Apply.SetBounds(w-left-Px(137),h-Px(58),Px(137),Px(38));
    }
    public PanelForm(Cue cue,float ratio){
        data=cue;
        scale=ratio;
        AutoScaleMode=AutoScaleMode.None;
        SuspendLayout();
        Text="틀음 · 대사 교정";
        ShowIcon=false;
        BackColor=Color.White;
        StartPosition=FormStartPosition.CenterScreen;
        Font=new Font("Malgun Gothic",Px(14),FontStyle.Regular,GraphicsUnit.Pixel);
        TitleFace=new Font(Font.FontFamily,Px(22),FontStyle.Bold,GraphicsUnit.Pixel);
        Strong=new Font(Font.FontFamily,Px(15),FontStyle.Bold,GraphicsUnit.Pixel);
        Entry=new Font(Font.FontFamily,Px(18),FontStyle.Regular,GraphicsUnit.Pixel);
        EntryJa=new Font("Yu Gothic UI",Px(18),FontStyle.Regular,GraphicsUnit.Pixel);
        ClockFace=new Font("Consolas",Px(16),FontStyle.Regular,GraphicsUnit.Pixel);
        Word("head",cue.review?"확인할 대사":"대사 교정",TitleFace,cue.review?Warm:Ink);
        Word("index",cue.index+" / "+cue.count+" 문장",Strong,Teal).TextAlign=ContentAlignment.MiddleRight;
        Word("time",cue.period,ClockFace,Muted);
        Word("src","일본어 원문",Strong,Ink);
        Japanese=Given("ja",cue.source,EntryJa);
        Word("dest","한국어 자막",Strong,Ink);
        Korean=Given("ko",cue.translation,Entry);
        Hint=Word("hint","",Font,Muted);
        Reset=Act("reset","원래대로",false);
        Cancel=Act("cancel","취소",false);
        Apply=Act("apply","교정본 저장",true);
        Cancel.DialogResult=DialogResult.Cancel;
        Apply.DialogResult=DialogResult.OK;
        CancelButton=Cancel;
        Japanese.TabIndex=0; Korean.TabIndex=1;
        Apply.TabIndex=2; Reset.TabIndex=3; Cancel.TabIndex=4;
        Reset.Click+=delegate {Japanese.Text=Lines(data.source);Korean.Text=Lines(data.translation);};
        Japanese.TextChanged+=RefreshCue; Korean.TextChanged+=RefreshCue;
        ActiveControl=Korean;
        KeyPreview=true;
        KeyDown+=delegate(object o,KeyEventArgs e){
            if(e.Control && e.KeyCode==Keys.Enter && Apply.Enabled){
                e.SuppressKeyPress=true;Apply.PerformClick();
            }
        };
        MinimumSize=SizeFromClientSize(new Size(Px(460),Px(396)));
        ClientSize=new Size(Px(644),Px(448));
        ClientSizeChanged+=delegate{LocateControls();};
        ResumeLayout(false);
        LocateControls();
        RefreshCue(null,EventArgs.Empty);
    }
    protected override void Dispose(bool disposing){
        base.Dispose(disposing);
        if(disposing){
            foreach(var f in new Font[]{TitleFace,Strong,Entry,EntryJa,ClockFace})if(f!=null)f.Dispose();
        }
    }
}
internal static class Editor {
    [STAThread]
    public static int Main(string[] args) {
        int owner;
        if(args.Length!=2 || (args[0]!="--caption" && args[0]!="--check-pipe") || !Int32.TryParse(args[1],out owner)
              || owner<=0 || !Console.IsInputRedirected || !Console.IsOutputRedirected)return 3;
        try {
            var json=new JavaScriptSerializer {MaxJsonLength=16384,RecursionLimit=4};
            string raw;
            using(var r=new StreamReader(Console.OpenStandardInput(),new UTF8Encoding(false,true))){
                char[] buf=new char[16385]; int n=r.ReadBlock(buf,0,buf.Length);if(n>=buf.Length)return 3;
                raw=new string(buf,0,n);
            }
            var c=json.Deserialize<Cue>(raw);
            if(c==null || c.index<1 || c.index>c.count || c.count>120000 || c.source==null || c.translation==null ||
                c.source.Length>1200 || c.translation.Length>1200 || c.period==null || c.period.Length>42)return 3;
            if(args[0]=="--check-pipe"){
                using(var w=new StreamWriter(Console.OpenStandardOutput(),new UTF8Encoding(false))){
                    w.Write(json.Serialize(new {source=c.source,translation=c.translation}));
                }
                return 0;
            }
            Application.SetUnhandledExceptionMode(UnhandledExceptionMode.ThrowException);
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            float ratio;
            using(Bitmap b=new Bitmap(2,2))using(Graphics g=Graphics.FromImage(b)){ratio=Math.Max(1f,g.DpiX/96f);}
            using(var parent=System.Diagnostics.Process.GetProcessById(owner))
            using(var timer=new Timer{Interval=550})
            using(var form=new PanelForm(c,ratio)){
                if(parent.HasExited)return 2;
                timer.Tick+=delegate {
                    if(parent.HasExited){timer.Stop();form.DialogResult=DialogResult.Cancel;form.Close();}
                };
                timer.Start();
                var area=Screen.PrimaryScreen.WorkingArea;
                if(form.Height>area.Height || form.Width>area.Width)
                    form.Size=new Size(Math.Min(area.Width,form.Width),Math.Min(area.Height,form.Height));
                if(form.ShowDialog()!=DialogResult.OK)return 2;
                timer.Stop();
                if(parent.HasExited)return 2;
                if(!form.Apply.Enabled)return 3;
                var result=new {source=form.Source,translation=form.Translation};
                using(var w=new StreamWriter(Console.OpenStandardOutput(),new UTF8Encoding(false))){w.Write(json.Serialize(result));}
            }
            return 0;
        } catch {return 3;}
    }
}
}