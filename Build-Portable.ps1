#requires -Version 7.2
<#
Build the portable version from the public v1.5.3 archive plus this checkout.
Use a NEW folder. No installer, network access, registry writes or automatic launch.
#>
param([Parameter(Mandatory)][string]$BaseZip,
      [Parameter(Mandatory)][string]$CutTools,
      [Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference='Stop'
if(-not $IsWindows){throw 'Windows and .NET Framework 4.x are required.'}
$zip=(Get-Item -LiteralPath $BaseZip).FullName
$dest=[IO.Path]::GetFullPath($Destination,$PWD.Path)
if(Test-Path -LiteralPath $dest){throw 'Destination already exists. Choose a new directory.'}
if((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne 'C2335DD5735A93D05DFDC8F942D9F4A19FC125868D1E18C9210F78CD4D7006F4'){throw 'Expected the original v1.5.3 Portable ZIP.'}
$tools=(Get-Item -LiteralPath $CutTools).FullName
if((Get-FileHash -LiteralPath $tools -Algorithm SHA256).Hash -ne '391AF1651D1D590F727BBDFDD6EEC5619E1F0EA57B2BB6567E0D9BEC1B1136EA'){throw 'Expected the original cut-tools-1-win-x64.zip.'}
$csc=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if(!(Test-Path -LiteralPath $csc)){throw '64-bit .NET Framework compiler missing.'}
$speech=Join-Path $env:WINDIR 'Microsoft.NET\assembly\GAC_MSIL\System.Speech\v4.0_4.0.0.0__31bf3856ad364e35\System.Speech.dll'
if(!(Test-Path -LiteralPath $speech)){throw 'Desktop .NET Framework System.Speech.dll is required to build the subtitle helper.'}
$files=@(
  'src/EngineInfo.cs','src/HanStyle.cs','src/InstallCommon.cs','src/Launcher.cs',
  'src/Picker.cs','src/CueReader.cs','src/ResCopy.cs','src/Setup.cs','src/Uninstall.cs','src/launcher.manifest',
  'src/admin.manifest','src/make-icon.ps1','src/build.ps1',
  'portable_config/input.conf','portable_config/mpv.conf','portable_config/user.conf',
  'portable_config/script-opts/uosc.conf','portable_config/script-opts/autoload.conf',
  'portable_config/script-opts/thumbfast.conf','portable_config/scripts/uosc/intl/ko.json',
  'portable_config/scripts/hongrangi.lua','portable_config/scripts/hongrangi-open.lua',
  'portable_config/scripts/hongrangi-keys.lua','portable_config/scripts/hongrangi-playlist.lua',
  'portable_config/scripts/hongrangi-loop.lua','portable_config/scripts/hongrangi-bookmarks.lua',
  'portable_config/scripts/hongrangi-smi.lua','portable_config/scripts/hongrangi-sound.lua',
  'src/Build-Tools.ps1','src/legacy-1.0-1.1.lst','Build-Release.ps1',
  'portable_config/scripts/hongrangi-tools.lua','portable_config/scripts/hongrangi-transport.lua',
  'portable_config/teureum-panorama.glsl','portable_config/scripts/hongrangi-quick.lua','사용설명서.txt','라이선스/NOTICE.txt',
  'portable_config/scripts/hongrangi-cut.lua','cut/asr.py','cut/ai.py','라이선스/Real-ESRGAN.txt',
  'src/cut/Ai.cs','src/cut/Analyze.cs','src/cut/Cli.cs','src/cut/Core.cs','src/cut/Fx.cs','src/cut/Look.cs','src/cut/Mp4.cs','src/cut/Player.cs','src/cut/Render.cs','src/cut/Share.cs','src/cut/Stub.cs','src/cut/Subs.cs','src/cut/Timeline.cs','src/cut/Ui.cs','src/cut/UiTest.cs','src/cut/build.ps1','src/cut/ui.xaml',
  'Build-Portable.ps1','GUIDE.en.md','CHANGELOG.md','LICENSE'
)
foreach($rel in $files){if(!(Test-Path -LiteralPath (Join-Path $PSScriptRoot $rel) -PathType Leaf)){throw "Missing source: $rel"}}
. (Join-Path $PSScriptRoot 'src/Build-Tools.ps1')
[IO.Compression.ZipFile]::ExtractToDirectory($zip,$dest)
[IO.Compression.ZipFile]::ExtractToDirectory($tools,$dest)
$null=[IO.Directory]::CreateDirectory((Join-Path $dest 'src/cut'))
foreach($rel in $files){[IO.File]::Copy((Join-Path $PSScriptRoot $rel),(Join-Path $dest $rel),$true)}
$gui=@('/nologo','/target:winexe','/win32icon:hongrangi.ico','/r:System.Windows.Forms.dll')
Invoke-TeureumCompiler $csc $dest ($gui+@('/win32manifest:src\launcher.manifest','/out:HongrangiPlayer.exe','src\Launcher.cs'))
Invoke-TeureumCompiler $csc $dest ($gui+@('/r:System.Drawing.dll','/out:HongrangiPicker.exe','src\Picker.cs','src\HanStyle.cs'))
Invoke-TeureumCompiler $csc $dest ($gui+@('/win32manifest:src\launcher.manifest',"/r:$speech",'/out:HongrangiSubtitles.exe','src\CueReader.cs'))
$wpf=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\WPF'
Invoke-TeureumCompiler $csc $dest ($gui+@('/optimize+','/platform:x64','/out:HongrangiCut.exe','/resource:src\cut\ui.xaml,ui.xaml',"/lib:$wpf",'/r:PresentationCore.dll','/r:PresentationFramework.dll',
  '/r:WindowsBase.dll','/r:System.Xaml.dll','/r:System.Web.Extensions.dll','/r:System.Web.dll','/r:System.Drawing.dll','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll')+
  @(Get-ChildItem -LiteralPath (Join-Path $dest 'src/cut') -Filter *.cs | Where-Object Name -notin 'UiTest.cs','Stub.cs' | Sort-Object Name | ForEach-Object {"src\cut\$($_.Name)"}))
# The compiler derives InternalName, OriginalFilename and file type from the output.
# Keep the temporary EXE in a separate directory from the real engine. Never run it.
$stamp='src\HongrangiEngine.exe'
foreach($tool in $stamp,'ResCopy.exe'){
  if(Test-Path -LiteralPath (Join-Path $dest $tool)){throw "Reserved build path exists: $tool"}
}
try {
  Invoke-TeureumCompiler $csc $dest @('/nologo','/target:winexe','/win32icon:hongrangi.ico',"/out:$stamp",'src\EngineInfo.cs')
  Invoke-TeureumCompiler $csc $dest @('/nologo','/out:ResCopy.exe','src\ResCopy.cs')
  Invoke-TeureumCompiler (Join-Path $dest 'ResCopy.exe') $dest @($stamp,'HongrangiEngine.exe')
} finally {
  foreach($tool in $stamp,'ResCopy.exe'){
    $temporary=Join-Path $dest $tool
    if(Test-Path -LiteralPath $temporary -PathType Leaf){Remove-Item -LiteralPath $temporary}
  }
}
foreach($exe in 'HongrangiPlayer.exe','HongrangiPicker.exe','HongrangiSubtitles.exe','HongrangiEngine.exe','HongrangiCut.exe'){
  Assert-TeureumApplication (Join-Path $dest $exe)
}
"Portable version built in $dest"
