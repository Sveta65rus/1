param(
    [string]$UnityPath = "",
    [string]$ProjectPath = $PSScriptRoot
)

$ErrorActionPreference = "Stop"
$ProjectPath = (Resolve-Path $ProjectPath).Path
if (-not $UnityPath) {
    $candidates = @(
        "C:\Program Files\Unity\Hub\Editor\6000.3.0f1\Editor\Unity.exe",
        "C:\Program Files\Unity\Hub\Editor\6000.3.0\Editor\Unity.exe"
    )
    $UnityPath = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $UnityPath -or -not (Test-Path $UnityPath)) {
    throw "Unity 6.3 Editor not found. Pass -UnityPath with the full path to Unity.exe."
}

$buildDir = Join-Path $ProjectPath "..\Builds\Android"
New-Item -ItemType Directory -Force -Path $buildDir | Out-Null
$buildDir = (Resolve-Path $buildDir).Path
$logPath = Join-Path $buildDir "build.log"
Write-Host "Building GLIKA: SUMMONERS for Android ARM64..."
Write-Host "Project: $ProjectPath"
Write-Host "Unity:   $UnityPath"
& $UnityPath -batchmode -quit -projectPath $ProjectPath -executeMethod "Glika.Summoners.Editor.GlikaAndroidBuild.BuildAndroidApk" -logFile $logPath
if ($LASTEXITCODE -ne 0) {
    Write-Error "Unity build failed. Inspect $logPath"
    exit $LASTEXITCODE
}
$apkPath = Join-Path $buildDir "GLIKA-SUMMONERS.apk"
if (-not (Test-Path $apkPath)) {
    throw "Unity exited without producing the expected APK. Inspect $logPath"
}
Write-Host "Build successful: $apkPath"
