$ErrorActionPreference = "Stop"

$repositoryRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repositoryRoot ".venv\Scripts\python.exe"
$buildScript = Join-Path $PSScriptRoot "build-addon.py"

if (-not (Test-Path $python)) {
    throw "Virtual environment Python not found: $python"
}

& $python $buildScript

if ($LASTEXITCODE -ne 0) {
    throw "Add-on build failed with exit code $LASTEXITCODE"
}