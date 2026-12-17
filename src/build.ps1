# 틀음 배포물 만들기
#   dist\틀음-<버전>-설치.exe   정식 설치 프로그램 (C:\Program Files, 모든 사용자, 관리자 승인 1번)
#   dist\틀음-<버전>-휴대용.zip 설치 없이 압축만 풀어서 쓰는 판 (소스 src 포함)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$ver  = '1.6.0'
$b    = $PSScriptRoot
$app  = Join-Path $root 'app'
$dist = Join-Path $root 'dist'
$work = Join-Path $dist "work-$ver"
$stage = Join-Path $work 'stage'
$csc  = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$ico  = Join-Path $app 'hongrangi.ico'
Add-Type -AssemblyName System.IO.Compression.FileSystem
function Csc([string[]]$a) { & $csc /nologo @a; if ($LASTEXITCODE) { throw "csc 실패: $($a -join ' ')" } }
function Zip($dir, $zip) { if (Test-Path $zip) { Remove-Item -LiteralPath $zip -Force }; [IO.Compression.ZipFile]::CreateFromDirectory($dir, $zip, [IO.Compression.CompressionLevel]::Optimal, $false) }

if (Test-Path $work) { Remove-Item -LiteralPath $work -Recurse -Force }
New-Item -ItemType Directory -Force $work, $stage | Out-Null

# 1) 실행 파일
Csc '/target:winexe', "/win32icon:$ico", "/win32manifest:$b\launcher.manifest", '/r:System.Windows.Forms.dll', "/out:$app\HongrangiPlayer.exe", "$b\Launcher.cs"
Csc '/target:winexe', "/win32icon:$ico", '/r:System.Windows.Forms.dll', '/r:System.Drawing.dll', "/out:$app\HongrangiPicker.exe", "$b\Picker.cs", "$b\HanStyle.cs"
Csc '/target:winexe', "/win32icon:$ico", "/win32manifest:$b\admin.manifest", '/r:System.Windows.Forms.dll', '/r:System.Drawing.dll', "/out:$work\HongrangiUninstall.exe", "$b\Uninstall.cs", "$b\InstallCommon.cs", "$b\HanStyle.cs"
Csc "/out:$work\ResCopy.exe", "$b\ResCopy.cs"
Csc '/target:library', "/win32icon:$ico", "/out:$work\EngineInfo.dll", "$b\EngineInfo.cs"

# 2) 설치될 파일 모으기 (사용자 기록·캐시·개인 설정 파일은 빼고)
robocopy $app $stage /E /NFL /NDL /NJH /NJS /NP /XD (Join-Path $app 'portable_config\watch_later') (Join-Path $app 'portable_config\cache') /XF (Join-Path $app 'portable_config\recent.json') (Join-Path $app 'portable_config\launcher.ini') 'bookmarks.json' 'bookmarks.json.bak' 'bookmarks.json.broken' 'bookmarks.json.tmp' 'input.user.conf' 'input.user.conf.bak' 'input.user.conf.pre-1.3.0' 'input.user.conf.tmp' | Out-Null
if ($LASTEXITCODE -ge 8) { throw "복사 실패 $LASTEXITCODE" }
# 엔진(mpv) 실행 파일의 아이콘·버전 정보만 우리 것으로: 작업 관리자·볼륨 믹서·탐색기에 '틀음'으로 표시
& "$work\ResCopy.exe" "$work\EngineInfo.dll" "$stage\HongrangiEngine.exe"; if ($LASTEXITCODE) { throw '엔진 리소스 변경 실패' }
Copy-Item (Join-Path $root 'dist-src\사용설명서.txt') $stage -Force
robocopy (Join-Path $root 'dist-src\라이선스') (Join-Path $stage '라이선스') /E /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "라이선스 복사 실패 $LASTEXITCODE" }
Copy-Item "$work\HongrangiUninstall.exe" $stage -Force

# 3) 1.1 이하 설치 정리용 목록: 예전 배포본(1.0.0·1.1.0)이 설치했던 파일의 상대 경로와 SHA-256.
#    설치 프로그램은 이 목록과 내용까지 같은 파일만 지우고, 사용자가 바꾸거나 만든 파일은 남긴다.
#    목록은 1.0·1.1 에만 걸려 판마다 같다. 예전 배포본 폴더를 정리한 뒤로는 1.2.5 설치 파일 안의 같은 목록을 꺼내 둔 build\legacy-1.0-1.1.lst 를 쓴다(11-01).
$legacy = New-Object System.Collections.Generic.List[string]
function Add-Legacy($rel, $file) { $legacy.Add($rel.ToLowerInvariant() + "`t" + (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()) }
$savedLegacy = Join-Path $b 'legacy-1.0-1.1.lst'
$olds = if ((Test-Path -LiteralPath $savedLegacy) -and -not (Test-Path -LiteralPath (Join-Path $dist '홍랑이플레이어-1.0.0'))) { @() } else { @('1.0.0', '1.1.0') }
if ($olds.Count -eq 0) { Get-Content -LiteralPath $savedLegacy -Encoding UTF8 | Where-Object { $_ } | ForEach-Object { $legacy.Add($_) } }
foreach ($old in $olds) {
  $pkg = Join-Path $dist "홍랑이플레이어-$old"
  if (-not (Test-Path -LiteralPath $pkg)) { throw "예전 배포본이 없어요: $pkg" }
  $app0 = Join-Path $pkg 'app'
  Get-ChildItem -LiteralPath $app0 -Recurse -File | ForEach-Object { Add-Legacy $_.FullName.Substring($app0.Length + 1) $_.FullName }   # install.ps1 이 app\* 를 설치 폴더로 복사
  foreach ($f in 'uninstall.ps1', '사용설명서.txt') { $p = Join-Path $pkg $f; if (Test-Path -LiteralPath $p) { Add-Legacy $f $p } }
  $lic = Join-Path $pkg '라이선스'
  if (Test-Path -LiteralPath $lic) { Get-ChildItem -LiteralPath $lic -Recurse -File | ForEach-Object { Add-Legacy ('라이선스\' + $_.FullName.Substring($lic.Length + 1)) $_.FullName } }
}
[IO.File]::WriteAllLines("$work\legacy.lst", [string[]]($legacy | Sort-Object -Unique), [Text.UTF8Encoding]::new($false))

# 4) 설치 프로그램: 위 파일 전체를 압축해 설치.exe 안에 넣는다
Zip $stage "$work\payload.zip"
$setup = Join-Path $dist "틀음-$ver-설치.exe"
Csc '/target:winexe', "/win32icon:$ico", "/win32manifest:$b\admin.manifest", '/r:System.Windows.Forms.dll', '/r:System.Drawing.dll', '/r:System.IO.Compression.dll', '/r:System.IO.Compression.FileSystem.dll',
    "/resource:$work\payload.zip,payload.zip", "/resource:$work\legacy.lst,legacy.lst", "/resource:$ico,app.ico", "/out:$setup", "$b\Setup.cs", "$b\InstallCommon.cs", "$b\HanStyle.cs"

# 5) 휴대용: 제거 프로그램 대신 소스(src)를 넣는다. installed.ini 가 없으므로 portable_config 를 그대로 쓴다
$portable = Join-Path $work "틀음-$ver"
robocopy $stage $portable /E /NFL /NDL /NJH /NJS /NP /XF 'HongrangiUninstall.exe' | Out-Null
New-Item -ItemType Directory -Force (Join-Path $portable 'src') | Out-Null
# 프로그램 소스만 넣는다: 내부 검증·관리 스크립트(verify-*.ps1 등, 개발 PC 경로가 적힘)는 빼고 build.ps1·make-icon.ps1 만(10-31 재포장과 같은 범위)
Get-ChildItem $b -File | Where-Object { $_.Extension -in '.cs', '.manifest' -or $_.Name -in 'build.ps1', 'make-icon.ps1' } | Copy-Item -Destination (Join-Path $portable 'src') -Force
$pzip = Join-Path $dist "틀음-$ver-휴대용.zip"
Zip $portable $pzip

# 6) 체크섬 ("해시  파일이름", UTF-8)
foreach ($f in $setup, $pzip) {
  $h = (Get-FileHash $f -Algorithm SHA256).Hash
  [IO.File]::WriteAllText("$f.sha256.txt", "$h  $(Split-Path $f -Leaf)`n", [Text.UTF8Encoding]::new($false))
  "{0}  {1:N1} MB  sha256 {2}" -f (Split-Path $f -Leaf), ((Get-Item $f).Length / 1MB), $h
}
exit 0
