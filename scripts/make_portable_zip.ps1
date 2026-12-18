param(
  [string]$OutDir = "dist"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$dist = Join-Path $root $OutDir
New-Item -ItemType Directory -Force -Path $dist | Out-Null
$ts = Get-Date -Format "yyyyMMdd-HHmm"
$zip = Join-Path $dist ("roman-portable-" + $ts + ".zip")
$stage = Join-Path $env:TEMP ("roman-pack-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $stage | Out-Null
try {
  $excludeDirs = @(".git", ".venv", "__pycache__", "logs", "dist", "data", "videos")
  $excludeFiles = @("Roman.lnk")
  Get-ChildItem -LiteralPath $root -Force | ForEach-Object {
    if ($excludeDirs -contains $_.Name) { return }
    if ($excludeFiles -contains $_.Name) { return }
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $stage $_.Name) -Recurse -Force
  }

  # clean caches / local-only files from staged copy
  Get-ChildItem -LiteralPath $stage -Recurse -Directory -Force -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -eq "__pycache__" } |
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
  Get-ChildItem -LiteralPath $stage -Recurse -File -Force -ErrorAction SilentlyContinue |
    Where-Object { $_.Extension -in ".pyc",".pyo" } |
    Remove-Item -Force -ErrorAction SilentlyContinue

  New-Item -ItemType Directory -Force -Path (Join-Path $stage "data") | Out-Null
  Set-Content -LiteralPath (Join-Path $stage "data\.gitkeep") -Value "" -Encoding ASCII
  foreach ($p in @("videos\raw", "videos\ready", "videos\final", "logs")) {
    $d = Join-Path $stage $p
    New-Item -ItemType Directory -Force -Path $d | Out-Null
    Set-Content -LiteralPath (Join-Path $d ".gitkeep") -Value "" -Encoding ASCII
  }

  Remove-Item -LiteralPath (Join-Path $stage "config\config.json") -Force -ErrorAction SilentlyContinue
  Remove-Item -LiteralPath (Join-Path $stage "config\manual_urls.txt") -Force -ErrorAction SilentlyContinue
  Remove-Item -LiteralPath (Join-Path $stage "config\token.json") -Force -ErrorAction SilentlyContinue
  Get-ChildItem -LiteralPath (Join-Path $stage "config") -Filter "*client_secret*.json" -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue

  if (Test-Path $zip) { Remove-Item -LiteralPath $zip -Force }
  Compress-Archive -Path (Join-Path $stage "*") -DestinationPath $zip -Force
  Write-Output $zip
}
finally {
  Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue
}
