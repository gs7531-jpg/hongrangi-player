#requires -Version 7.2
<#
Run after Build-Release.ps1 on a trusted checkout, as a normal Windows user.
All files are isolated below a NEW test directory. Never execute the real setup
or its embedded uninstaller. Test runners use the non-elevating launcher manifest.
Registration, shortcuts, launch-on-exit, data removal and reboot actions stay off.
#>
param([Parameter(Mandatory)][string]$BuildDir,
      [Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference='Stop'
if(!$IsWindows){throw 'Windows x64 is required.'}
$stage=(Get-Item -LiteralPath (Join-Path $BuildDir 'staging')).FullName
$app=Join-Path $stage 'portable'
$work=[IO.Path]::GetFullPath($Destination,$PWD.Path)
if(Test-Path -LiteralPath $work){throw 'Use a new destination.'}
if(![IO.File]::ReadAllText("$app\src\launcher.manifest").Contains('level="asInvoker"')){throw 'Check launcher manifest.'}
if((Get-FileHash -LiteralPath "$stage\payload.zip" -Algorithm SHA256).Hash -ne [IO.File]::ReadAllText("$stage\payload.sha256").Trim()){
  throw 'Staging payload hash mismatch.'
}
$target=Join-Path $work '시험 폴더\HongrangiPlayer'
$other=Join-Path $work 'other\HongrangiPlayer'
$profileDir=Join-Path $work 'profile'
$null=[IO.Directory]::CreateDirectory($profileDir)
$null=[IO.Directory]::CreateDirectory($other)
[IO.File]::WriteAllText("$profileDir\user.conf",'volume=37')
[IO.File]::WriteAllText("$other\install.lst",'personal.txt')
[IO.File]::WriteAllText("$other\personal.txt",'keep me')
$csc=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
. "$app\src\Build-Tools.ps1"
$opts=@('/nologo','/target:winexe','/win32icon:hongrangi.ico','/win32manifest:src\launcher.manifest',
        '/r:System.Windows.Forms.dll','/r:System.Drawing.dll')
$setup="$work\TestSetup.exe"
$remove="$work\TestRemove.exe"
Invoke-TeureumCompiler $csc $app ($opts+@("/out:$setup",'/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll',
 '/resource:..\payload.zip,payload.zip','/resource:..\payload.sha256,payload.sha256','/resource:..\legacy.lst,legacy.lst',
 '/resource:hongrangi.ico,app.ico','src\Setup.cs','src\InstallCommon.cs','src\HanStyle.cs'))
Invoke-TeureumCompiler $csc $app ($opts+@("/out:$remove",'src\Uninstall.cs','src\InstallCommon.cs','src\HanStyle.cs'))
function Invoke-SetupCheck([string]$Exe,[string]$Folder,[int]$Expect){
 $pi=[Diagnostics.ProcessStartInfo]::new()
 $pi.FileName=$Exe
 $pi.WorkingDirectory=$work
 $pi.UseShellExecute=$false
 $pi.CreateNoWindow=$true
 $pi.Environment['HONGRANGI_TEST_OLDDIR']="$work\absent-old-install"
 $pi.Environment['HONGRANGI_TEST_USERDATA']=$profileDir
 $pi.Environment['TEMP']=$work
 $pi.Environment['TMP']=$work
 foreach($opt in '/S','/NOREG','/NOLAUNCH','/NODESKTOP'){ $pi.ArgumentList.Add($opt) }
 if($Folder){$pi.ArgumentList.Add("/D=$Folder")}
 $p=[Diagnostics.Process]::Start($pi)
 try{
   if(!$p.WaitForExit(60000)){
     if(!$p.HasExited){$p.Kill($true);$p.WaitForExit()}
     throw 'Test runner timed out'
   }
   if($p.ExitCode -ne $Expect){throw "Expected exit $Expect, received $($p.ExitCode). Inspect the test folder."}
 }finally{$p.Dispose()}
}
function Get-FileSnapshot {
 foreach($file in Get-ChildItem -LiteralPath $target -Recurse -Force -File | Sort-Object FullName){
  $key=[IO.Path]::GetRelativePath($target,$file.FullName)
  "$key "+(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
 }
}

Invoke-SetupCheck $setup $other 1
if([IO.File]::ReadAllText("$other\personal.txt") -ne 'keep me' -or (Test-Path -LiteralPath "$other\installed.ini")){
 throw 'Foreign manifest changed.'
}
'PASS foreign manifest refused'
Invoke-SetupCheck $setup $target 0
$list=[IO.File]::ReadAllLines("$target\install.lst")
if($list -notcontains 'HongrangiSubtitles.exe' -or $list -notcontains 'HongrangiUninstall.exe' -or
   $list -contains 'src\Setup.cs' -or $list.Count -ne ($list|Sort-Object -Unique).Count){throw 'Unexpected file list'}
'PASS clean installation manifest'

# Simulate a prior version and a file held open by a different application.
$scriptPath="$target\portable_config\scripts\hongrangi-tools.lua"
[IO.File]::WriteAllText($scriptPath,'old content')
[IO.File]::WriteAllText("$target\unlisted.txt",'not part of this installation')
$before=Get-FileSnapshot
$lock=[IO.File]::Open("$target\portable_config\scripts\hongrangi.lua",[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::None)
try{ Invoke-SetupCheck $setup $target 1 }finally{ $lock.Dispose() }
$after=Get-FileSnapshot
if(Compare-Object $before $after){throw 'Files changed on rollback'}
"PASS file swap rollback, $($after.Count) hashes unchanged"
Invoke-SetupCheck $setup $target 0
$zip=[IO.Compression.ZipFile]::OpenRead("$stage\payload.zip")
try{
 foreach($e in $zip.Entries){
  $item=Join-Path $target $e.FullName
  $inputStream=$e.Open()
  try{$digest=(Get-FileHash -InputStream $inputStream -Algorithm SHA256).Hash}finally{$inputStream.Dispose()}
  if((Get-FileHash -LiteralPath $item -Algorithm SHA256).Hash -ne $digest){throw "Mismatch for $($e.FullName)"}
 }
 "PASS repair, $($zip.Entries.Count) payload entries verified"
}finally{$zip.Dispose()}
if((Get-ChildItem -LiteralPath $target -Force -Directory -Filter '.teureum-*')){throw 'Incomplete cleanup'}
[IO.File]::Copy($remove,"$target\TestRemove.exe")
Invoke-SetupCheck "$target\TestRemove.exe" '' 0
$remaining=@(Get-ChildItem -LiteralPath $target -Recurse -Force -File)
if($remaining.Count -ne 2 -or [IO.File]::ReadAllText("$target\unlisted.txt") -ne 'not part of this installation' -or
   [IO.File]::ReadAllText("$profileDir\user.conf") -ne 'volume=37'){throw 'Removal check failed'}
'PASS only the test runner and the unlisted file remain, profile preserved'
