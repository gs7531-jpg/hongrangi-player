# Windows PowerShell 5.1 or PowerShell 7. Uses a local English desktop voice.
# Output only to a new folder. Does not play audio or download anything.
param([string]$Destination=(Join-Path $PSScriptRoot 'Cafe'))
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Speech
if(Test-Path -LiteralPath $Destination){throw 'Use a new folder for the lesson.'}
$voice=New-Object System.Speech.Synthesis.SpeechSynthesizer
$lines=@(
    @('Could I see the menu, please?', '메뉴 좀 볼 수 있을까요?'),
    @('What do you recommend?', '뭐가 맛있어요?'),
    @('Is there any milk in this?', '여기 우유가 들어가나요?'),
    @('I would like a small iced coffee.', '작은 아이스커피 한 잔 주세요.'),
    @('Could I get that to go?', '포장해 주시겠어요?'),
    @('That is all, thank you.', '이게 다예요. 고맙습니다.')
)
$fmt=New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(22050,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono)
function Stamp-CafeTime([int]$ms){[timespan]::FromMilliseconds($ms).ToString('hh\:mm\:ss\,fff')}
$pcm=New-Object IO.MemoryStream
$en='';$ko=''
try {
    $v=$voice.GetInstalledVoices()|Where-Object {$_.Enabled -and $_.VoiceInfo.Culture.Name -like 'en-*'}|Select-Object -First 1
    if(!$v){throw 'An English Windows desktop voice is required.'}
    $voice.SelectVoice($v.VoiceInfo.Name)
    $voice.Rate=-1
    $pcm.Write((New-Object byte[] 44100),0,44100)
    for($i=0;$i -lt $lines.Count;$i++){
        $chunk=New-Object IO.MemoryStream
        try {
            $voice.SetOutputToAudioStream($chunk,$fmt)
            $voice.Speak($lines[$i][0])
            $voice.SetOutputToNull()
            $bytes=$chunk.ToArray()
        } finally { $chunk.Dispose() }
        if($bytes.Length -lt 8000){throw 'No speech data.'}
        $start=Stamp-CafeTime ($pcm.Length/44.1)
        $pcm.Write($bytes,0,$bytes.Length)
        $end=Stamp-CafeTime ($pcm.Length/44.1)
        $cue="$($i+1)"+[Environment]::NewLine+"$start --> $end"+[Environment]::NewLine
        $en+=$cue+$lines[$i][0]+[Environment]::NewLine+[Environment]::NewLine
        $ko+=$cue+$lines[$i][1]+[Environment]::NewLine+[Environment]::NewLine
        $pcm.Write((New-Object byte[] 110250),0,110250)
    }
    $d=New-Item -ItemType Directory -Path $Destination
    $writer=New-Object IO.BinaryWriter([IO.File]::Open((Join-Path $d.FullName 'Cafe.wav'),'CreateNew'))
    try {
        $writer.Write([Text.Encoding]::ASCII.GetBytes('RIFF'))
        $writer.Write([int]($pcm.Length+36))
        $writer.Write([Text.Encoding]::ASCII.GetBytes('WAVEfmt '))
        $writer.Write([int]16)
        $writer.Write([int16]1)
        $writer.Write([int16]1)
        $writer.Write([int]22050)
        $writer.Write([int]44100)
        $writer.Write([int16]2)
        $writer.Write([int16]16)
        $writer.Write([Text.Encoding]::ASCII.GetBytes('data'))
        $writer.Write([int]$pcm.Length)
        $writer.Write($pcm.ToArray())
    } finally {$writer.Dispose()}
    [IO.File]::WriteAllText((Join-Path $d.FullName 'Cafe.srt'),$en,[Text.Encoding]::UTF8)
    [IO.File]::WriteAllText((Join-Path $d.FullName 'Cafe.ko.srt'),$ko,[Text.Encoding]::UTF8)
    'Ready. Open Cafe.wav, then Alt+D for Cafe.ko.srt.'
} finally {$voice.Dispose();$pcm.Dispose()}
