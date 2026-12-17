#requires -Version 7.2
<#
Build the portable preview from the public v1.5.3 archive plus this checkout.
Use a NEW folder. No installer, network access, registry writes or automatic launch.
#>
param([Parameter(Mandatory)][string]$BaseZip,
      [Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference='Stop'
if(-not $IsWindows){throw 'Windows and .NET Framework 4.x are required.'}
$zip=(Get-Item -LiteralPath $BaseZip).FullName
$dest=[IO.Path]::GetFullPath($Destination,$PWD.Path)
if(Test-Path -LiteralPath $dest){throw 'Destination already exists. Choose a new directory.'}
if((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne 'C2335DD5735A93D05DFDC8F942D9F4A19FC125868D1E18C9210F78CD4D7006F4'){throw 'Expected the original v1.5.3 Portable ZIP.'}
$csc=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if(!(Test-Path -LiteralPath $csc)){throw '64-bit .NET Framework compiler missing.'}
$files=@(
  'src/EngineInfo.cs','src/HanStyle.cs','src/InstallCommon.cs','src/Launcher.cs',
  'src/Picker.cs','src/ResCopy.cs','src/Setup.cs','src/Uninstall.cs','src/launcher.manifest',
  'src/admin.manifest','src/make-icon.ps1','src/build.ps1',
  'portable_config/input.conf','portable_config/mpv.conf','portable_config/user.conf',
  'portable_config/script-opts/uosc.conf','portable_config/script-opts/autoload.conf',
  'portable_config/script-opts/thumbfast.conf','portable_config/scripts/uosc/intl/ko.json',
  'portable_config/scripts/hongrangi.lua','portable_config/scripts/hongrangi-open.lua',
  'portable_config/scripts/hongrangi-keys.lua','portable_config/scripts/hongrangi-playlist.lua',
  'portable_config/scripts/hongrangi-loop.lua','portable_config/scripts/hongrangi-bookmarks.lua',
  'portable_config/scripts/hongrangi-smi.lua','portable_config/scripts/hongrangi-sound.lua',
  'portable_config/scripts/hongrangi-quick.lua','사용설명서.txt','라이선스/NOTICE.txt',
  'Build-Portable.ps1','GUIDE.en.md','CHANGELOG.md','LICENSE'
)
foreach($rel in $files){if(!(Test-Path -LiteralPath (Join-Path $PSScriptRoot $rel) -PathType Leaf)){throw "Missing source: $rel"}}
function Invoke-ToolNoWindow([string]$exe,[string[]]$options){
  $pi=[Diagnostics.ProcessStartInfo]::new()
  $pi.FileName=$exe
  $pi.UseShellExecute=$false
  $pi.CreateNoWindow=$true
  $pi.WorkingDirectory=$dest
  $pi.RedirectStandardOutput=$true
  $pi.RedirectStandardError=$true
  foreach($opt in $options){$pi.ArgumentList.Add($opt)}
  $p=[Diagnostics.Process]::Start($pi)
  try {
    $stdout=$p.StandardOutput.ReadToEndAsync()
    $stderr=$p.StandardError.ReadToEndAsync()
    $p.WaitForExit()
    if($p.ExitCode -ne 0){throw "$exe exited $($p.ExitCode). $($stdout.Result) $($stderr.Result)"}
    if($stdout.Result){Write-Output $stdout.Result}
    if($stderr.Result){Write-Warning $stderr.Result}
  } finally {$p.Dispose()}
}
[IO.Compression.ZipFile]::ExtractToDirectory($zip,$dest)
foreach($rel in $files){[IO.File]::Copy((Join-Path $PSScriptRoot $rel),(Join-Path $dest $rel),$true)}
$gui=@('/nologo','/target:winexe','/win32icon:hongrangi.ico','/r:System.Windows.Forms.dll')
Invoke-ToolNoWindow $csc ($gui+@('/win32manifest:src\launcher.manifest','/out:HongrangiPlayer.exe','src\Launcher.cs'))
Invoke-ToolNoWindow $csc ($gui+@('/r:System.Drawing.dll','/out:HongrangiPicker.exe','src\Picker.cs','src\HanStyle.cs'))
Invoke-ToolNoWindow $csc @('/nologo','/target:library','/win32icon:hongrangi.ico','/out:EngineInfo.dll','src\EngineInfo.cs')
Invoke-ToolNoWindow $csc @('/nologo','/out:ResCopy.exe','src\ResCopy.cs')
Invoke-ToolNoWindow (Join-Path $dest 'ResCopy.exe') @('EngineInfo.dll','HongrangiEngine.exe')
foreach($tool in 'EngineInfo.dll','ResCopy.exe'){Remove-Item -LiteralPath (Join-Path $dest $tool)}
foreach($exe in 'HongrangiPlayer.exe','HongrangiPicker.exe','HongrangiEngine.exe'){
  if((Get-Item -LiteralPath (Join-Path $dest $exe)).VersionInfo.FileVersion -ne '1.6.0.0'){throw "Version mismatch: $exe"}
}
"Portable preview built in $dest"

