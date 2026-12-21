#requires -Version 7.2
# Historical Study 1 file list only. Use it at tag v1.6.0-study.1.
# For Study 4 see BUILD.md. This file list omits required modules.
param([Parameter(Mandatory)][string]$BaseZip,[Parameter(Mandatory)][string]$OutputZip)
$ErrorActionPreference='Stop'
$source=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$base=(Get-Item -LiteralPath $BaseZip).FullName
$target=[IO.Path]::GetFullPath($OutputZip,$PWD.Path)
if((Get-FileHash -LiteralPath $base -Algorithm SHA256).Hash -ne 'da1d40335b4e0d7bd26e43d90684e56802d44865a87483778c968ae8055ceb1a'){throw 'Unexpected base ZIP'}
if(Test-Path -LiteralPath $target){throw 'Use a new output file'}
$files=@('portable_config/scripts/hongrangi-study.lua','study/captions.py','study/terms.tsv','study/setup.py',
    'study/README.md','study/Practice.ps1','study/Build-Study.ps1','study/check.py')
foreach($file in $files){if(!(Test-Path -LiteralPath (Join-Path $source $file) -PathType Leaf)){throw "Missing $file"}}
[IO.File]::Copy($base,$target,$false)
$z=[IO.Compression.ZipFile]::Open($target,'Update')
try{
    foreach($file in $files){
        if($null -ne $z.GetEntry($file)){throw "Unexpected entry $file"}
        $e=[IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z,(Join-Path $source $file),$file)
        $e.LastWriteTime=[DateTimeOffset]::new(2026,12,20,0,0,0,[TimeSpan]::Zero)
    }
}finally{$z.Dispose()}
Get-FileHash -LiteralPath $target -Algorithm SHA256
