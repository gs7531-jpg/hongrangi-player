#requires -Version 7.2
param([Parameter(Mandatory)][string]$BaseZip,
      [Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference='Stop'
& (Join-Path (Split-Path -Parent $PSScriptRoot) 'Build-Release.ps1') -BaseZip $BaseZip -Destination $Destination
