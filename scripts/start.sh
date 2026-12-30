#!/bin/bash

# Iniciar el servicio PM Backend con Docker Compose
# Soporte para Mac, PC (Linux) y macOS

set -e

cd "$(dirname "$0")/.."

echo "Iniciando PM Backend con Docker Compose..."

docker compose up -d

echo "Esperando a que el servicio esté listo..."
sleep 3

echo "Verificando estado..."
docker compose ps

echo ""
echo "El backend está disponible en: http://localhost:8000"
echo "Para probar: curl http://localhost:8000/api/ping"
