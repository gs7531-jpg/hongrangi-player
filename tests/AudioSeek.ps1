#requires -Version 7.2
<#
Optional MP3 regression. Requires a trusted Windows FFmpeg with libmp3lame.
Use a fresh destination. Generates its own signal. All audio goes to files.
#>
param([Parameter(Mandatory)][string]$PortableZip,
      [Parameter(Mandatory)][string]$FfmpegPath,
      [Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference='Stop'
if(!$IsWindows){throw 'Use Windows x64.'}
$ff=(Get-Item -LiteralPath $FfmpegPath -ErrorAction Stop).FullName
if([IO.Path]::GetExtension($ff) -ne '.exe'){throw 'Use the full path to ffmpeg.exe.'}
$zip=(Get-Item -LiteralPath $PortableZip).FullName
$dest=[IO.Path]::GetFullPath($Destination,$PWD.Path)
if(Test-Path -LiteralPath $dest){throw 'Choose a new test folder.'}
$app=Join-Path $dest 'portable'
[IO.Compression.ZipFile]::ExtractToDirectory($zip,$app)
if(Test-Path -LiteralPath "$app\installed.ini"){throw 'A clean portable copy is required.'}
function Invoke-LocalTestTool([string]$Exe,[string[]]$Options){
 $pi=[Diagnostics.ProcessStartInfo]::new()
 $pi.FileName=$Exe
 $pi.WorkingDirectory=$app
 $pi.UseShellExecute=$false
 $pi.CreateNoWindow=$true
 $pi.RedirectStandardOutput=$true
 $pi.RedirectStandardError=$true
 $pi.Environment['TEMP']=$dest
 $pi.Environment['TMP']=$dest
 $pi.Environment['HONGRANGI_APPDIR']=$app
 $pi.Environment['TEUREUM_AUDIO_TEST']=$dest
 $null=$pi.Environment.Remove('HONGRANGI_USERDIR')
 $null=$pi.Environment.Remove('HONGRANGI_ENGINE_ARGS')
 foreach($o in $Options){$pi.ArgumentList.Add($o)}
 $p=[Diagnostics.Process]::Start($pi)
 try{
  $out=$p.StandardOutput.ReadToEndAsync()
  $err=$p.StandardError.ReadToEndAsync()
  if(!$p.WaitForExit(30000)){
   if(!$p.HasExited){$p.Kill($true);$p.WaitForExit()}
   throw 'Tool timeout'
  }
  if($p.ExitCode -ne 0){throw "Exit $($p.ExitCode) from $Exe. $($err.Result)"}
 }finally{$p.Dispose()}
}
$inputFile=Join-Path $dest 'signal.mp3'
$ref=Join-Path $dest 'decoded.s16le'
$after=Join-Path $dest 'seek.s16le'
Invoke-LocalTestTool $ff @('-v','error','-nostdin','-n','-f','lavfi','-i',
 'anoisesrc=color=white:amplitude=0.25:duration=4:sample_rate=48000:seed=739',
 '-c:a','libmp3lame','-b:a','128k','-ac','1',$inputFile)
Invoke-LocalTestTool $ff @('-v','error','-nostdin','-n','-i',$inputFile,'-ac','1','-ar','48000','-f','s16le',$ref)
Invoke-LocalTestTool "$app\HongrangiEngine.exe" @('--idle=yes','--pause=yes','--no-input-gamepad',
 '--no-terminal','--no-input-terminal','--no-save-position-on-quit','--no-resume-playback',
 '--force-window=no','--vo=null','--vid=no','--audio-display=no','--keep-open=no',
 '--ao=pcm','--ao-pcm-waveheader=no',"--ao-pcm-file=$after",'--audio-channels=mono',
 '--audio-format=s16','--audio-samplerate=48000','--mute=no','--volume=100',
 '--video-sync=audio','--script-opts=thumbfast-spawn_first=no',"--script=$PSScriptRoot\audio-seek.lua")
# Compare the first 40 ms separately. Looking only at the remainder can hide a
# silent start when the first frame references the preceding MP3 bit reservoir.
$a=[IO.File]::ReadAllBytes($ref)
$b=[IO.File]::ReadAllBytes($after)
$skip=60000 # 1.25 s * 48000 Hz
if($a.Length -ne 384000 -or $b.Length -lt 250000){throw 'Unexpected sample count'}
$failed=0
foreach($start in 0,1920,9600,48000,86400){
 [double]$ab=0
 [double]$aa=0
 [double]$bb=0
 for($i=$start;$i -lt $start+1920;$i++){
  [double]$x=[BitConverter]::ToInt16($a,2*($i+$skip))
  [double]$y=[BitConverter]::ToInt16($b,2*$i)
  $ab+=$x*$y
  $aa+=$x*$x
  $bb+=$y*$y
 }
 $corr=if($aa*$bb -gt 0){$ab/[Math]::Sqrt($aa*$bb)}else{0}
 if($corr -lt 0.995){$failed++;$status='FAIL'}else{$status='PASS'}
 "$status offset=$start correlation=$([Math]::Round($corr,7))"
}
if($failed){throw 'MP3 seek output does not match the uninterrupted decode.'}
