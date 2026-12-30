# Iniciar el servicio PM Backend con Docker Compose
# Soporte para Mac, PC (Windows) y macOS

$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot\..

Write-Host "Iniciando PM Backend con Docker Compose..." -ForegroundColor Cyan

docker compose up -d

Write-Host "Esperando a que el servicio esté listo..." -ForegroundColor Cyan
Start-Sleep -Seconds 3

Write-Host "Verificando estado:" -ForegroundColor Cyan
docker compose ps

Write-Host ""
Write-Host "El backend está disponible en: http://localhost:8000" -ForegroundColor Green
Write-Host "Para probar: curl http://localhost:8000/api/ping" -ForegroundColor Gray
