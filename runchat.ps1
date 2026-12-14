param([int]$Port = 7070)

Write-Host "==> Stopping anything on port $Port ..."
$process = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess
if ($process) {
    Stop-Process -Id $process -Force -ErrorAction SilentlyContinue
    Write-Host "Stopped PID $process"
}

Write-Host "==> Loading .env ..."
Get-Content .env | ForEach-Object {
    if ($_ -match '^\s*([^#=]+)=(.*)\s*$') {
        $key = $matches[1].Trim()
        $val = $matches[2].Trim().Trim('"', "'")
        [Environment]::SetEnvironmentVariable($key, $val, "Process")
    }
}

Write-Host "==> Starting app.py on port $Port ..."
$venvPython = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    $venvPython = "python"
    Write-Host "No venv found, using system python."
}
$app = Join-Path $PSScriptRoot "app.py"
& $venvPython $app