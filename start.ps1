$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$logs = Join-Path $PSScriptRoot 'artifacts'
New-Item -Path $logs -ItemType Directory -Force | Out-Null
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Run uv sync --locked from the project folder first.'
}

function Test-ResearchService([string]$Url) {
    try {
        $result = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 3
        return $result.StatusCode -eq 200
    } catch {
        return $false
    }
}

function Start-ResearchService([string]$Name, [string]$Url, [string]$Arguments) {
    if (Test-ResearchService $Url) { return }
    $log = Join-Path $logs "$Name-$([guid]::NewGuid())"
    $process = Start-Process -FilePath $python -ArgumentList $Arguments -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput "$log.out" -RedirectStandardError "$log.log"
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        if ($process.HasExited) { break }
        if (Test-ResearchService $Url) { return }
        Start-Sleep -Milliseconds 500
    }
    throw "$Name did not start. See $log.log"
}

Start-ResearchService 'api' 'http://127.0.0.1:8117/jobs' '-m uvicorn app.api:app --port 8117 --no-access-log'
Start-ResearchService 'ui' 'http://127.0.0.1:8507/_stcore/health' '-m streamlit run app/ui.py --server.port=8507 --server.address=127.0.0.1 --server.headless=true'
Write-Output 'Open http://127.0.0.1:8507'
