#requires -Version 7.2
<#
Standalone regression cases for the local text subtitle reader.
Point AppDir at a trusted portable build, e.g. the portable folder made by Smoke.ps1.
Use a new directory for Destination. All sample text is generated here.
#>
param([Parameter(Mandatory)][string]$AppDir,
      [Parameter(Mandatory)][string]$Destination,
      [switch]$ProbeVoices)
$ErrorActionPreference='Stop'
if(!$IsWindows){throw 'Use Windows x64.'}
$dir=[IO.Path]::GetFullPath($Destination,$PWD.Path)
if(Test-Path -LiteralPath $dir){throw 'Choose a new directory for the sample files.'}
$exe=Get-Item -LiteralPath (Join-Path $AppDir 'HongrangiSubtitles.exe')
if($exe.VersionInfo.FileVersion -ne '1.6.1.0'){throw 'Check the version of HongrangiSubtitles.exe.'}
[Text.Encoding]::RegisterProvider([Text.CodePagesEncodingProvider]::Instance)
$utf=[Text.UTF8Encoding]::new($false)
[void][IO.Directory]::CreateDirectory($dir)
function Read-Fixture([string]$Name,[int]$Exit,[string]$Cue){
 $pi=[Diagnostics.ProcessStartInfo]::new()
 $pi.FileName=$exe.FullName
 $pi.WorkingDirectory=$dir
 $pi.UseShellExecute=$false
 $pi.CreateNoWindow=$true
 $pi.RedirectStandardOutput=$true
 $pi.RedirectStandardError=$true
 $pi.StandardOutputEncoding=[Text.UTF8Encoding]::new($false,$true)
 if($PSBoundParameters.ContainsKey('Cue')){
  $pi.Environment['TEUREUM_VOICE_CUE']=$Cue
  foreach($arg in '--probe-voice','70','0'){$pi.ArgumentList.Add($arg)}
 }else{$pi.ArgumentList.Add((Join-Path $dir $Name))}
 $p=[Diagnostics.Process]::Start($pi)
 try{
  $out=$p.StandardOutput.ReadToEndAsync()
  $err=$p.StandardError.ReadToEndAsync()
  if(!$p.WaitForExit(15000)){
    if(!$p.HasExited){$p.Kill($true);$p.WaitForExit()}
    throw "Timeout reading $Name"
  }
  if($PSBoundParameters.ContainsKey('Cue') -and $Exit -eq 0 -and $p.ExitCode -eq 11){return 'NO-VOICE'}
  if($p.ExitCode -ne $Exit -or $err.Result.Length -ne 0){throw "Unexpected exit $($p.ExitCode) for $Name"}
  return $out.GetAwaiter().GetResult().Replace("`r`n","`n").TrimEnd("`n")
 }finally{$p.Dispose()}
}
function Test-Fixture([string]$Name,[string]$Body,[string]$Expected,[int]$Exit=0,[Text.Encoding]$Encoding=$utf){
 [IO.File]::WriteAllText((Join-Path $dir $Name),$Body,$Encoding)
 $value=Read-Fixture $Name $Exit
 if($value -cne $Expected){throw "Incorrect output for $Name"}
 "PASS $Name"
}
$srt="1`n00:00:05,000 --> 00:00:07,010`n마지막 줄`n`n2`n00:00:00,4 --> 00:00:02,30`n<i>첫 대사</i>`nA &amp; B`n"
$want="400`t2300`t첫 대사 A & B`n5000`t7010`t마지막 줄"
Test-Fixture '01 한글.srt' $srt $want
Test-Fixture '02 cp949.srt' $srt $want 0 ([Text.Encoding]::GetEncoding(949))
Test-Fixture '03 bom.srt' $srt $want 0 ([Text.UTF8Encoding]::new($true))
Test-Fixture '04 little.srt' $srt $want 0 ([Text.Encoding]::Unicode)
Test-Fixture '05 big.srt' $srt $want 0 ([Text.Encoding]::BigEndianUnicode)
Test-Fixture '06 web.vtt' "WEBVTT`n`n처음`n00:02.300 --> 00:06.200 line:80%`n<v Speaker>기차 🚆</v>`n" "2300`t6200`t기차 🚆"
$events="[Script Info]`n[Events]`nFormat: Layer, End, Start, Text`nDialogue: 0,0:00:04.02,0:00:01.20,{\i1}둘, 셋\N출발!`n"
Test-Fixture '07 style.ass' $events "1200`t4020`t둘, 셋 출발!"
Test-Fixture '08 style.ssa' $events "1200`t4020`t둘, 셋 출발!"
Test-Fixture '09 unsupported.log' $srt '' 1
Test-Fixture '10 empty.srt' '' '' 2
Test-Fixture '11 earlier.srt' "00:08.0 --> 00:05.0`nend before start`n" '' 3
Test-Fixture '12 invalid.vtt' "00:99.0 --> 02:05.0`ninvalid`n" '' 3
Test-Fixture '13 long.srt' ("00:00.0 --> 00:01.0`n"+('가'*450)) ("0`t1000`t"+('가'*320))
$head="00:00.0 --> 00:01.0`nOK`n`n"
$name='14 limit.srt'
$path=Join-Path $dir $name
[IO.File]::WriteAllText($path,$head,$utf)
$f=[IO.File]::OpenWrite($path)
try{$f.SetLength(8MB)}finally{$f.Dispose()}
if((Read-Fixture $name 0) -cne "0`t1000`tOK"){throw '8 MiB boundary'}
'PASS 8 MiB accepted'
$f=[IO.File]::OpenWrite($path)
try{$f.SetLength(8MB+1)}finally{$f.Dispose()}
if((Read-Fixture $name 2) -ne ''){throw 'File size limit'}
'PASS 8 MiB plus one byte refused'
$name='15 many.srt'
[IO.File]::WriteAllText((Join-Path $dir $name),($head*20001),$utf)
$rows=(Read-Fixture $name 0).Split("`n")
if($rows.Count -ne 20000 -or ($rows -cne "0`t1000`tOK")){throw 'Cue count boundary'}
'PASS output limited to 20000 cues'

if($ProbeVoices){
 # Only synthesize and load a memory stream. The audible switch is never used.
 foreach($pair in @(@('ko','멀리 가는 기차'),@('en','Long distance train'))){
  $value=Read-Fixture $pair[0] 0 $pair[1]
  if($value -eq 'NO-VOICE'){"SKIP $($pair[0]) desktop voice is unavailable";continue}
  if($value -notmatch '^(ko|en) ([0-9]+) ([0-9]+)$' -or $Matches[1] -ne $pair[0] -or [int]$Matches[2] -le 512 -or [int]$Matches[3] -lt 1){
   throw "No valid output for $($pair[0])"
  }
  "PASS voice in memory $value"
 }
 if((Read-Fixture 'oversize' 10 ('x'*513)) -ne ''){throw 'Oversized voice input'}
 if((Read-Fixture 'space' 10 '   ') -ne ''){throw 'Empty voice input'}
 'PASS oversized and blank cues refused'
}
