param(
  [Parameter(Mandatory = $true)][string]$Version,
  [Parameter(Mandatory = $true)][string]$Iscc,
  [string]$Ref = "HEAD"
)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.IO.Compression.FileSystem
$pythonVersion = "3.13.17"
$pythonHash = "DCE409744B088F94C6E37BA41F8100C384C27E029E843237364C602D30D475E5"
$appFiles = "README.md", "requirements.txt", "setup.bat", "roman.bat", "roman.vbs", "setup-mac.command", "Roman-Mac.command", "assets", "config", "docs", "gui", "scripts", "data/.gitkeep", "videos"

$root = Split-Path -Parent $PSScriptRoot
$written = (& git -C $root show "${Ref}:scripts/version.py") -join ""
if ($written -notmatch ('"' + [regex]::Escape($Version) + '"')) { throw "scripts/version.py in $Ref does not say $Version" }
$dist = Join-Path $root "dist"
$stage = Join-Path ([IO.Path]::GetTempPath()) ("roman-release-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $dist, $stage | Out-Null
try {
  $zip = Join-Path $dist "Roman-$Version.zip"
  & git -C $root archive --format=zip --prefix=Roman/ -o $zip $Ref -- $appFiles
  if ($LASTEXITCODE) { throw "git archive failed" }
  [IO.Compression.ZipFile]::ExtractToDirectory($zip, "$stage\zip")
  Move-Item "$stage\zip\Roman" "$stage\app"
  Get-ChildItem "$stage\app" -Recurse -Force -Filter ".gitkeep" | Remove-Item -Force

  $csc = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
  $code = (& git -C $root show "${Ref}:installer/launcher.cs") -join "`r`n"
  [IO.File]::WriteAllText("$stage\launcher.cs", $code.Replace("0.0.0.0", "$Version.0"), [Text.Encoding]::UTF8)
  & $csc /nologo /target:winexe /platform:x64 /optimize+ "/win32icon:$stage\app\assets\roman.ico" /reference:System.Windows.Forms.dll /reference:System.Drawing.dll "/out:$stage\app\Roman.exe" "$stage\launcher.cs"
  if ($LASTEXITCODE) { throw "Roman.exe could not be compiled" }
  "roman.bat", "roman.vbs", "setup-mac.command", "Roman-Mac.command", "scripts\run_gui.bat", "scripts\run_gui_silent.vbs" | ForEach-Object { Remove-Item "$stage\app\$_" }

  $package = "$stage\python.nupkg"
  [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
  (New-Object Net.WebClient).DownloadFile("https://api.nuget.org/v3-flatcontainer/python/$pythonVersion/python.$pythonVersion.nupkg", $package)
  if ((Get-FileHash $package -Algorithm SHA256).Hash -ne $pythonHash) { throw "The Python download does not match its checksum" }
  [IO.Compression.ZipFile]::ExtractToDirectory($package, "$stage\nuget")
  Move-Item "$stage\nuget\tools" "$stage\python"
  Remove-Item "$stage\python\include", "$stage\python\libs" -Recurse -Force

  & $Iscc /Qp "/DAppVersion=$Version" "/DStage=$stage" "/DOutDir=$dist" "$PSScriptRoot\roman.iss"
  if ($LASTEXITCODE) { throw "Inno Setup failed" }
  Get-ChildItem $dist -Filter "Roman*$Version*" | Get-FileHash -Algorithm SHA256 | ForEach-Object { "$($_.Hash.ToLower())  $(Split-Path $_.Path -Leaf)" }
}
finally {
  Remove-Item $stage -Recurse -Force -ErrorAction SilentlyContinue
}
