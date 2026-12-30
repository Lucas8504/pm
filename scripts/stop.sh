#!/bin/bash

# Detener el servicio PM Backend con Docker Compose
# Soporte para Mac, PC (Linux) y macOS

set -e

cd "$(dirname "$0")/.."

echo "Deteniendo PM Backend con Docker Compose..."

docker compose down

echo "Servicio detenido."
