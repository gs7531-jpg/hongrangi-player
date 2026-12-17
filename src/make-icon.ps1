# 틀음 아이콘 생성: 옛 아이콘(검은 네모 바탕 + 왼쪽 위 상아 깃 + 재생 세모)에 오른쪽 아래 홍랑 상표(나전 기와 붉은 늑대)를 더한 꼴
#   256·64·48 칸: 승인된 원본 build\ico_player.png(1024, 상표 든 큰 그림)를 줄인다
#   32 칸      : 승인된 원본 build\ico_player_small.png(1024, 상표 없는 그림)를 줄인다 — 작은 크기에서 상표가 뭉개지지 않게
#   24·16 칸   : 줄이면 뭉개지므로 어두운 네모 바탕(RGB 25,16,15) + 상아색 재생 세모를 손으로 그린다(24 칸에만 왼쪽 위 상아 깃)
param([string]$OutIco, [string]$OutPng, [string]$Src = (Join-Path $PSScriptRoot 'ico_player.png'), [string]$SrcSmall = (Join-Path $PSScriptRoot 'ico_player_small.png'))
Add-Type -AssemblyName System.Drawing
$ErrorActionPreference = 'Stop'
$Dark = [System.Drawing.Color]::FromArgb(255, 25, 16, 15); $Ivory = [System.Drawing.Color]::FromArgb(255, 244, 231, 214)

function New-Canvas([int]$s) {
  $bmp = New-Object System.Drawing.Bitmap $s, $s, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.SmoothingMode = 'AntiAlias'; $g.InterpolationMode = 'HighQualityBicubic'; $g.PixelOffsetMode = 'HighQuality'; $g.CompositingQuality = 'HighQuality'
  return @($bmp, $g)
}

# 원본을 반씩 줄여 가며(상자 필터에 가깝게) 목표 크기까지: 한 번에 줄이는 것보다 선이 덜 깨진다
function Resize-Icon($src, [int]$s) {
  $cur = $src; $w = $src.Width
  while ($w / 2 -ge $s * 1.0 -and $w / 2 -ge $s) { $w = [int]($w / 2); $c = New-Canvas $w; $c[1].DrawImage($cur, (New-Object System.Drawing.Rectangle 0, 0, $w, $w)); $c[1].Dispose(); if ($cur -ne $src) { $cur.Dispose() }; $cur = $c[0] }
  $c = New-Canvas $s; $c[1].DrawImage($cur, (New-Object System.Drawing.Rectangle 0, 0, $s, $s)); $c[1].Dispose(); if ($cur -ne $src) { $cur.Dispose() }
  return $c[0]
}

# 작은 칸: 어두운 네모 바탕 + 상아 재생 세모(세로 변은 픽셀 경계에 맞춰 또렷하게). 24 칸은 왼쪽 위에 상아 깃 한 줄.
function Draw-Small([int]$s) {
  $c = New-Canvas $s; $g = $c[1]
  $g.Clear($Dark)
  $bi = New-Object System.Drawing.SolidBrush $Ivory
  try {
    if ($s -ge 24) {
      # 깃: 왼쪽 가장자리 아래쪽에서 위 가장자리 가운데로 비스듬히 지나는 상아 띠
      $t = $s * 0.12
      $band = [System.Drawing.PointF[]]@(
        (New-Object System.Drawing.PointF 0, ($s * 0.50)), (New-Object System.Drawing.PointF ($s * 0.50), 0),
        (New-Object System.Drawing.PointF ($s * 0.50 + $t * 1.41), 0), (New-Object System.Drawing.PointF 0, ($s * 0.50 + $t * 1.41)))
      $g.FillPolygon($bi, $band)
    }
    # 24 칸은 깃을 피해 옛 아이콘 자리(가운데에서 조금 오른쪽 아래), 16 칸은 깃 없이 가운데에 크게
    if ($s -ge 24) { $x0 = [Math]::Round($s * 0.38); $x1 = $s * 0.76; $cy = $s * 0.56; $hh = $s * 0.22 }
    else { $x0 = [Math]::Round($s * 0.32); $x1 = $s * 0.78; $cy = $s / 2.0; $hh = $s * 0.28 }
    $pts = [System.Drawing.PointF[]]@((New-Object System.Drawing.PointF $x0, ($cy - $hh)), (New-Object System.Drawing.PointF $x1, $cy), (New-Object System.Drawing.PointF $x0, ($cy + $hh)))
    $g.FillPolygon($bi, $pts)
  } finally { $bi.Dispose() }
  $g.Dispose(); return $c[0]
}

$sizes = 256, 64, 48, 32, 24, 16
$orig = [System.Drawing.Bitmap]::FromFile($Src)
$origS = [System.Drawing.Bitmap]::FromFile($SrcSmall)
try {
  $pngs = foreach ($s in $sizes) {
    $b = if ($s -le 24) { Draw-Small $s } elseif ($s -le 32) { Resize-Icon $origS $s } else { Resize-Icon $orig $s }
    $ms = New-Object IO.MemoryStream
    try { $b.Save($ms, [System.Drawing.Imaging.ImageFormat]::Png); if ($s -eq 256 -and $OutPng) { $b.Save($OutPng) }; , $ms.ToArray() }
    finally { $b.Dispose(); $ms.Dispose() }
  }
} finally { $orig.Dispose(); $origS.Dispose() }
$fs = [IO.File]::Create($OutIco); $w = New-Object IO.BinaryWriter $fs
$w.Write([uint16]0); $w.Write([uint16]1); $w.Write([uint16]$sizes.Count)
$offset = 6 + 16 * $sizes.Count
for ($i = 0; $i -lt $sizes.Count; $i++) {
  $s = $sizes[$i]; $len = $pngs[$i].Length
  $d = if ($s -ge 256) { 0 } else { $s }
  $w.Write([byte]$d); $w.Write([byte]$d)
  $w.Write([byte]0); $w.Write([byte]0); $w.Write([uint16]1); $w.Write([uint16]32); $w.Write([uint32]$len); $w.Write([uint32]$offset)
  $offset += $len
}
foreach ($p in $pngs) { $w.Write($p) }
$w.Close(); "icon: $OutIco ($((Get-Item $OutIco).Length) bytes)"
