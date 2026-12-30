# Scripts de inicio y parada del servicio

## Descripción
Scripts multiplataforma para iniciar y detener el servicio PM Backend con Docker Compose.

## Archivos

- `start.sh` / `start.ps1` - Inicia el servicio con `docker compose up -d`
- `stop.sh` / `stop.ps1` - Detiene el servicio con `docker compose down`

## Uso

### Linux/macOS
```bash
# Iniciar
./scripts/start.sh

# Detener
./scripts/stop.sh
```

### Windows (PowerShell)
```powershell
# Iniciar
.\scripts\start.ps1

# Detener
.\scripts\stop.ps1
```

## Notas
- El servicio está disponible en `http://localhost:8000`
- El endpoint `/api/ping` verifica la salud del backend
- El frontend está disponible en `/` (requiere login)