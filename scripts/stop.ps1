# Detener el servicio PM Backend con Docker Compose
# Soporte para Mac, PC (Windows) y macOS

$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot\..

Write-Host "Deteniendo PM Backend con Docker Compose..." -ForegroundColor Cyan

docker compose down

Write-Host "Servicio detenido." -ForegroundColor Green
