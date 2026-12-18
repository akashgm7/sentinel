$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
docker compose version
if ($LASTEXITCODE) { throw 'Install Docker Desktop with Compose v2' }
if (!(Test-Path .env)) {
  $secret = [guid]::NewGuid().ToString('N')
  (Get-Content .env.example) -replace '^DB_PASSWORD$',"DB_PASSWORD=$secret" -replace '^DB_PASSWORD=$',"DB_PASSWORD=$secret" | Set-Content .env -Encoding ascii
}
docker compose up --build --wait
if ($LASTEXITCODE) { throw 'Compose startup failed. Inspect docker compose logs' }
Invoke-RestMethod http://127.0.0.1:8000/health
Write-Host 'Open http://127.0.0.1:8000'
