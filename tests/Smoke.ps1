#requires -Version 7.2
<#
Headless release checks. Use a fresh directory and a trusted Teureum build.
All media is generated locally. The installed player and its settings are not used.
#>
param([Parameter(Mandatory)][string]$PortableZip,
      [Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference='Stop'
if(!$IsWindows){throw 'This check requires Windows x64.'}
$zip=(Get-Item -LiteralPath $PortableZip).FullName
$dest=[IO.Path]::GetFullPath($Destination,$PWD.Path)
if(Test-Path -LiteralPath $dest){throw 'Choose a new directory for the smoke test.'}
$app=Join-Path $dest 'portable'
$media=Join-Path $dest 'fixtures'
$null=[IO.Directory]::CreateDirectory($media)
[IO.Compression.ZipFile]::ExtractToDirectory($zip,$app)
if(Test-Path -LiteralPath "$app\installed.ini"){throw 'Expected a portable build.'}
foreach($name in 'HongrangiEngine.exe','HongrangiPlayer.exe','HongrangiPicker.exe','HongrangiSubtitles.exe','HongrangiCut.exe'){
 $info=(Get-Item -LiteralPath "$app\$name").VersionInfo
 if($info.FileVersion -cne '1.7.0.0' -or $info.ProductVersion -cne '1.7.0.0' -or
    $info.IsPreRelease -or $info.ProductName -cne '틀음' -or
    $info.OriginalFilename -cne $name -or $info.InternalName -cne $name){throw "Check file metadata: $name"}
}
if((Test-Path -LiteralPath "$app\src\HongrangiEngine.exe") -or (Test-Path -LiteralPath "$app\ResCopy.exe")){
 throw 'Temporary build tool in package.'
}
'PASS metadata for all five portable applications'
[Text.Encoding]::RegisterProvider([Text.CodePagesEncodingProvider]::Instance)
$utf8=[Text.UTF8Encoding]::new($false)
$korean=[Text.Encoding]::GetEncoding(949)
function Write-AsciiBytes([IO.Stream]$Stream,[string]$Text){
 $b=[Text.Encoding]::ASCII.GetBytes($Text)
 $Stream.Write($b,0,$b.Length)
}
# Write a tiny seekable grayscale YUV4MPEG video, 64 x 36, 10 fps for 10 seconds.
$source=Join-Path $media 'episode 1.y4m'
$f=[IO.File]::Open($source,[IO.FileMode]::CreateNew)
try{
 Write-AsciiBytes $f ("YUV4MPEG2 W64 H36 F10:1 Ip A1:1 C420jpeg"+[char]10)
 $pixels=[byte[]]::new(64*36*3/2)
 for($j=0;$j -lt $pixels.Length;$j++){$pixels[$j]=128}
 for($i=0;$i -lt 100;$i++){
   Write-AsciiBytes $f ('FRAME'+[char]10)
   for($j=0;$j -lt 64*36;$j++){$pixels[$j]=25+$i}
   $f.Write($pixels,0,$pixels.Length)
 }
}finally{$f.Dispose()}
foreach($n in 'utf16','caption','chapter 1','srt'){
 [IO.File]::Copy($source,"$media\$n.y4m")
}
$smi='<SAMI><BODY><SYNC Start=0><P Class=KRCC>안녕, 틀음<P Class=ENCC>Hello<SYNC Start=3000><P Class=KRCC>&nbsp;<P Class=ENCC>&nbsp;<SYNC Start=5000><P Class=KRCC>두 번째 줄<P Class=ENCC>Second<SYNC Start=8000><P Class=KRCC>&nbsp;<P Class=ENCC>&nbsp;</BODY></SAMI>'
[IO.File]::WriteAllText("$media\episode 1.smi",$smi,$korean)
[IO.File]::WriteAllText("$media\episode 10.smi",$smi.Replace('안녕','다른 회차'),$utf8)
[IO.File]::WriteAllText("$media\utf16.smi",$smi,[Text.Encoding]::Unicode)
$srt=[string]::Join([char]10,@('1','00:00:00,000 --> 00:00:03,000','첫 대사','','2','00:00:05,000 --> 00:00:08,000','다음 대사',''))
[IO.File]::WriteAllText("$media\chapter 10.srt",$srt,$utf8)
[IO.File]::WriteAllText("$media\caption.ko.srt",$srt,$utf8)
[IO.File]::WriteAllText("$media\srt.srt",$srt,$korean)
function Invoke-TestProcess([string]$Exe,[string[]]$Options){
 $pi=[Diagnostics.ProcessStartInfo]::new()
 $pi.FileName=Join-Path $app $Exe
 $pi.WorkingDirectory=$app
 $pi.UseShellExecute=$false
 $pi.CreateNoWindow=$true
 $pi.RedirectStandardOutput=$true
 $pi.RedirectStandardError=$true
 $pi.StandardOutputEncoding=$utf8
 $pi.Environment['TEMP']=$dest
 $pi.Environment['TMP']=$dest
 $pi.Environment['TEUREUM_QA']=$dest
 $pi.Environment['HONGRANGI_APPDIR']=$app
 $pi.Environment.Remove('HONGRANGI_ENGINE_ARGS')|Out-Null
 $pi.Environment.Remove('HONGRANGI_USERDIR')|Out-Null
 foreach($o in $Options){$pi.ArgumentList.Add($o)}
 $proc=[Diagnostics.Process]::Start($pi)
 try {
  $stdout=$proc.StandardOutput.ReadToEndAsync()
  $stderr=$proc.StandardError.ReadToEndAsync()
  if(!$proc.WaitForExit(60000)){
    if(!$proc.HasExited){$proc.Kill($true);$proc.WaitForExit()}
    throw "Time limit exceeded: $Exe"
  }
  if($proc.ExitCode -ne 0){throw "Exit $($proc.ExitCode) from $Exe. $($stderr.Result) Check the report in $dest"}
  return $stdout.Result
 }finally{$proc.Dispose()}
}
$lines=Invoke-TestProcess 'HongrangiSubtitles.exe' @("$media\srt.srt")
if(!($lines.Contains('첫 대사') -and $lines.Contains('다음 대사') -and $lines.Contains('5000'))){throw 'CP949 conversion failed'}
$log=Join-Path $dest 'player.log'
$script=Join-Path $PSScriptRoot 'smoke.lua'
$null=Invoke-TestProcess 'HongrangiEngine.exe' @('--no-terminal','--no-input-terminal','--no-input-gamepad',
  '--force-window=no','--vo=null','--ao=null','--mute=yes','--hwdec=no','--idle=yes','--pause=yes',
  '--no-save-position-on-quit','--no-resume-playback','--keep-open=yes','--video-sync=audio',
  '--script-opts=thumbfast-spawn_first=no',"--script=$script","--log-file=$log")
$result=Get-Content -LiteralPath "$dest\checks.txt" -Encoding UTF8
$result
if($result[-1] -ne 'DONE' -or ($result -match '^FAIL|^FATAL')){throw 'Playback checks failed'}
if(Select-String -LiteralPath $log -Pattern '\[(e|f)\]|stack traceback|Lua error|Unknown option|Unknown command' -Quiet){throw 'Review player.log'}
"Passed $(@($result|Where-Object {$_ -like 'PASS *'}).Count) playback checks plus CP949 decoding"
