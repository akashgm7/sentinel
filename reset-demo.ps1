Set-Location $PSScriptRoot
$ErrorActionPreference = 'Stop'
$base = 'http://127.0.0.1:8000/api/v1'
$headers = @{'x-sentinel'='1'}
Invoke-RestMethod "$base/login" -Method Post -Headers $headers -ContentType 'application/json' -Body '{"role":"Administrator"}' -SessionVariable demo
Invoke-RestMethod "$base/reset" -Method Post -Headers $headers -WebSession $demo
Invoke-RestMethod "$base/logout" -Method Post -Headers $headers -WebSession $demo
