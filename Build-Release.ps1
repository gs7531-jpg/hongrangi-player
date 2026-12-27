#requires -Version 7.2
<#
Build both Windows x64 distributions in a new directory. Only this checkout,
the unmodified public v1.5.3 ZIP, cut-tools-1-win-x64.zip and the system .NET Framework compiler are used.
The new folder contains a local staging directory and the three release assets.
#>
param([Parameter(Mandatory)][string]$BaseZip,
      [Parameter(Mandatory)][string]$CutTools,
      [Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference='Stop'
if(-not $IsWindows){throw 'Windows and .NET Framework 4.x are required.'}
$dest=[IO.Path]::GetFullPath($Destination,$PWD.Path)
if(Test-Path -LiteralPath $dest){throw 'Use a new destination.'}
$csc=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
. (Join-Path $PSScriptRoot 'src/Build-Tools.ps1')
$work=Join-Path $dest 'staging'
$app=Join-Path $work 'portable'
& (Join-Path $PSScriptRoot 'Build-Portable.ps1') -BaseZip $BaseZip -CutTools $CutTools -Destination $app
$portable='HongrangiPlayer-1.7.0-Portable.zip'
$installer='HongrangiPlayer-1.7.0-Setup.exe'
$gui=@('/nologo','/target:winexe','/win32icon:hongrangi.ico','/win32manifest:src\admin.manifest',
       '/r:System.Windows.Forms.dll','/r:System.Drawing.dll')
$uninst='HongrangiUninstall.exe'
Invoke-TeureumCompiler $csc $app ($gui+@("/out:..\$uninst",'src\Uninstall.cs','src\InstallCommon.cs','src\HanStyle.cs'))
Assert-TeureumApplication (Join-Path $work $uninst)
$legacy=[IO.File]::ReadAllLines((Join-Path $app 'src/legacy-1.0-1.1.lst'))
if(!$legacy -or @($legacy|Where-Object {$_ -notmatch '^[^:\t]+\t[0-9a-f]{64}$' -or $_ -match '\.\.|^[/\\]'}).Count){throw 'Invalid legacy manifest'}
[IO.File]::WriteAllLines((Join-Path $work 'legacy.lst'),[string[]]($legacy | Sort-Object -Unique),[Text.UTF8Encoding]::new($false))
# Each file is added exactly once. Never harvest an installed copy or a live user profile.
$payload=Join-Path $work 'payload.zip'
$portablePath=Join-Path $dest $portable
$all=Get-ChildItem -LiteralPath $app -Recurse -Force -File | Sort-Object FullName
foreach($file in $all){
  $rel=[IO.Path]::GetRelativePath($app,$file.FullName).Replace('\','/')
  if($file.Attributes -band [IO.FileAttributes]::ReparsePoint -or
     $rel -match '(^|/)(cache|watch_later|\.git)/|(\.bak|\.log|\.tmp|\.db|recent\.json|bookmarks\.json|subtitle-sync\.json|equalizer\.json|input\.user\.conf|launcher\.ini|installed\.ini)$'){
    throw "Unexpected local file in package: $rel"
  }
}
foreach($out in $portablePath,$payload){
  $zip=[IO.Compression.ZipFile]::Open($out,[IO.Compression.ZipArchiveMode]::Create)
  try {
    foreach($file in $all){
      $rel=[IO.Path]::GetRelativePath($app,$file.FullName).Replace('\','/')
      if($out -eq $payload -and $rel -match '^(src/|Build-.+\.ps1$)'){continue}
      $null=[IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,$file.FullName,$rel,[IO.Compression.CompressionLevel]::Optimal)
    }
    if($out -eq $payload){
      $null=[IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,(Join-Path $work $uninst),$uninst,[IO.Compression.CompressionLevel]::Optimal)
    }
  } finally { $zip.Dispose() }
}
[IO.File]::WriteAllText((Join-Path $work 'payload.sha256'),(Get-FileHash -LiteralPath $payload -Algorithm SHA256).Hash,[Text.Encoding]::ASCII)
Invoke-TeureumCompiler $csc $app ($gui+@('/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll',
     '/resource:..\payload.zip,payload.zip','/resource:..\payload.sha256,payload.sha256',
     '/resource:..\legacy.lst,legacy.lst','/resource:hongrangi.ico,app.ico',"/out:..\..\$installer",
     'src\Setup.cs','src\InstallCommon.cs','src\HanStyle.cs'))
Assert-TeureumApplication (Join-Path $dest $installer)
$checks=foreach($name in $installer,$portable){
  (Get-FileHash -LiteralPath (Join-Path $dest $name) -Algorithm SHA256).Hash.ToLowerInvariant()+'  '+$name
}
[IO.File]::WriteAllLines((Join-Path $dest 'SHA256SUMS.txt'),[string[]]$checks,[Text.Encoding]::ASCII)
$checks
