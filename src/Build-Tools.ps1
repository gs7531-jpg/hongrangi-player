#requires -Version 7.2
function Invoke-TeureumCompiler([string]$exe,[string]$cwd,[string[]]$options){
  $pi=[Diagnostics.ProcessStartInfo]::new()
  $pi.FileName=$exe
  $pi.UseShellExecute=$false
  $pi.CreateNoWindow=$true
  $pi.WorkingDirectory=$cwd
  $pi.RedirectStandardOutput=$true
  $pi.RedirectStandardError=$true
  if([IO.Path]::GetFileName($exe) -eq 'csc.exe'){
    $pi.StandardOutputEncoding=[Text.Encoding]::UTF8
    $pi.StandardErrorEncoding=[Text.Encoding]::UTF8
    $pi.ArgumentList.Add('/utf8output')
  }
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

function Assert-TeureumApplication([string]$File){
  $item=Get-Item -LiteralPath $File -ErrorAction Stop
  $info=$item.VersionInfo
  if($info.FileVersion -cne '1.6.0.0' -or $info.ProductVersion -cne '1.6.0.0' -or
     $info.IsPreRelease -or $info.ProductName -cne '틀음' -or
     $info.InternalName -cne $item.Name -or $info.OriginalFilename -cne $item.Name){
    throw "Unexpected application metadata for $($item.Name): $($info.FileVersion) / $($info.OriginalFilename)"
  }
}
