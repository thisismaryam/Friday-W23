param(
    [switch]$SlowLaptop
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $RepoRoot

function Invoke-Checked {
    param(
        [string]$Executable,
        [string[]]$Arguments
    )

    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Executable failed with exit code $LASTEXITCODE."
    }
}

try {
    $PythonVersionText = & python -c "import sys; print('%d.%d' % sys.version_info[:2])"
    if ($LASTEXITCODE -ne 0) {
        throw "Python was not found. Install Python 3.12 or newer and reopen PowerShell."
    }
    if ([version]$PythonVersionText -lt [version]"3.12") {
        throw "Python 3.12 or newer is required; found $PythonVersionText."
    }

    $WhisperModel = if ($SlowLaptop) { "tiny.en" } else { "base.en" }
    $WhisperSizeMb = if ($SlowLaptop) { 75 } else { 145 }
    $PythonPackagesMb = 500
    $VadSizeMb = 2
    $PiperSizeMb = 63
    $TotalSizeMb = $PythonPackagesMb + $WhisperSizeMb + $VadSizeMb + $PiperSizeMb

    Write-Host ""
    Write-Host "Approximate first-time downloads (existing caches reduce this):"
    @(
        [pscustomobject]@{ Component = "Python packages, including CPU PyTorch"; ApproxMB = $PythonPackagesMb }
        [pscustomobject]@{ Component = "Faster-Whisper $WhisperModel model"; ApproxMB = $WhisperSizeMb }
        [pscustomobject]@{ Component = "Silero VAD model"; ApproxMB = $VadSizeMb }
        [pscustomobject]@{ Component = "Piper en_US-lessac-medium voice + config"; ApproxMB = $PiperSizeMb }
    ) | Format-Table -AutoSize | Out-Host
    Write-Host "Estimated total: about $TotalSizeMb MB (under the 1 GB target)."
    Write-Host "Package and model hosting sizes vary; this is an estimate, not a transfer-size guarantee."
    $Confirm = Read-Host "Continue with setup? [y/N]"
    if ($Confirm -notin @("y", "Y", "yes", "YES")) {
        Write-Host "Setup cancelled before creating the environment or downloading files."
        return
    }

    if (-not (Test-Path ".venv\Scripts\python.exe")) {
        Invoke-Checked "python" @("-m", "venv", ".venv")
    }
    $VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
    Invoke-Checked $VenvPython @("-m", "pip", "install", "--upgrade", "pip")
    Invoke-Checked $VenvPython @("-m", "pip", "install", "-r", "requirements.txt")
    Invoke-Checked $VenvPython @("-m", "pip", "install", "-r", "requirements-voice.txt")

    New-Item -ItemType Directory -Force -Path "models\whisper", "models\piper" | Out-Null
    Invoke-Checked $VenvPython @(
        "-c",
        "from faster_whisper import WhisperModel; WhisperModel('$WhisperModel', device='cpu', compute_type='int8', download_root='models/whisper')"
    )

    Push-Location (Join-Path $RepoRoot "models\piper")
    try {
        Invoke-Checked $VenvPython @("-m", "piper.download_voices", "en_US-lessac-medium")
    }
    finally {
        Pop-Location
    }
    if (-not (Test-Path "models\piper\en_US-lessac-medium.onnx") -or
        -not (Test-Path "models\piper\en_US-lessac-medium.onnx.json")) {
        throw "Piper did not produce both the voice .onnx and .onnx.json files."
    }

    Invoke-Checked $VenvPython @(
        "-c",
        "from silero_vad import load_silero_vad; load_silero_vad()"
    )
    if (-not (Test-Path ".env")) {
        Copy-Item ".env.example" ".env"
    }
    $EnvLines = @(Get-Content ".env")
    $ModelSettingFound = $false
    $EnvLines = @(
        foreach ($Line in $EnvLines) {
            if ($Line -match "^\s*FRIDAY_STT_MODEL\s*=") {
                $ModelSettingFound = $true
                "FRIDAY_STT_MODEL=$WhisperModel"
            }
            else {
                $Line
            }
        }
    )
    if (-not $ModelSettingFound) {
        $EnvLines += "FRIDAY_STT_MODEL=$WhisperModel"
    }
    [System.IO.File]::WriteAllLines(
        (Join-Path $RepoRoot ".env"),
        $EnvLines,
        (New-Object System.Text.UTF8Encoding($false))
    )
    Write-Host "Setup complete. Add GROQ_API_KEY to .env, then run .venv\Scripts\python.exe check_audio.py."
}
finally {
    Pop-Location
}
