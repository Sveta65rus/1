# GLIKA SUMMONERS — local Unity Personal workflow
# Run from any PowerShell directory:
#   powershell -ExecutionPolicy Bypass -File .\tools\Run-Glika-UnityLocal.ps1
#
# This deliberately launches the normal GUI Editor (not -batchmode).
# Unity Personal can be used in the interactive Editor; GitHub-hosted headless
# jobs in this repository currently fail because the license has no
# com.unity.editor.headless entitlement.

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $repoRoot

$source = Join-Path $repoRoot "НЕ ТРОГАТЬ\GLIKA-SUMMONERS-UNITY"
$project = Join-Path $repoRoot "GLIKA-SUMMONERS-UNITY"
$patchDir = Join-Path $repoRoot "GLIKA-SUMMONERS-PATCHES"

if (-not (Test-Path (Join-Path $source "ProjectSettings\ProjectVersion.txt"))) {
    throw "Source Unity project not found: $source"
}
if (Test-Path $project) {
    throw "Disposable project already exists: $project. Rename or remove that copy after confirming it contains no needed local changes, then run this script again."
}

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    throw "Python 3 was not found in PATH. Install Python 3 and enable Add Python to PATH."
}

$versionLine = Get-Content (Join-Path $source "ProjectSettings\ProjectVersion.txt") |
    Where-Object { $_ -match "^m_EditorVersion:" } |
    Select-Object -First 1
if (-not $versionLine) { throw "Could not read Unity Editor version from ProjectVersion.txt." }
$unityVersion = ($versionLine -split ":", 2)[1].Trim()

$editor = $env:UNITY_EDITOR_PATH
if (-not $editor) {
    $editor = "C:\Program Files\Unity\Hub\Editor\$unityVersion\Editor\Unity.exe"
}
if (-not (Test-Path $editor)) {
    throw "Unity Editor $unityVersion not found at '$editor'. Set UNITY_EDITOR_PATH to the full path of Unity.exe."
}

Write-Host "Creating disposable ASCII-path project copy..." -ForegroundColor Cyan
Copy-Item -Path (Join-Path $source "*") -Destination $project -Recurse -Force

$patches = @(
    "ApplyRuntimeFixes.py",
    "ApplyAndroidGraphicsFix.py",
    "ApplyReviewFixes.py",
    "ApplyCombatControls.py",
    "ApplySummoningSystem.py",
    "ApplySummonCinematics.py",
    "ApplyProceduralCreatureModels.py"
)
foreach ($patch in $patches) {
    $patchPath = Join-Path $patchDir $patch
    if (-not (Test-Path $patchPath)) { throw "Required patch script missing: $patchPath" }
    Write-Host "Applying $patch"
    & $python.Source $patchPath
    if ($LASTEXITCODE -ne 0) { throw "Patch failed: $patch (exit $LASTEXITCODE)" }
}

Write-Host ""
Write-Host "Opening Unity $unityVersion in normal GUI mode." -ForegroundColor Green
Write-Host "After the project finishes importing:"
Write-Host "  1. Window > General > Test Runner > PlayMode > Run All."
Write-Host "  2. If PlayMode passes: GLIKA > Build > Android APK (ARM64)."
Write-Host "  3. APK output: Builds\Android\GLIKA-SUMMONERS.apk"
Write-Host "  4. Check UnityLocal.log in the repository root if Unity reports errors."
Write-Host ""
Write-Warning "Do not use -batchmode here. This local workflow is intended for the interactive Unity Personal Editor."

$log = Join-Path $repoRoot "UnityLocal.log"
$arguments = '-projectPath "' + $project + '" -logFile "' + $log + '"'
Start-Process -FilePath $editor -ArgumentList $arguments -WorkingDirectory $repoRoot
