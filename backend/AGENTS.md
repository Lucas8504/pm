# Documentación del Backend

## Descripción General
Backend desarrollado con Python y FastAPI, empaquetado en Docker con `uv` como gestor de paquetes. Sirve una página HTML "hola mundo" y un endpoint `/api/ping` para verificar la conectividad.

## Estructura de Archivos

### Backend Core (`backend/`)
- `main.py`: Aplicación FastAPI con endpoints `/` (HTML estático) y `/api/ping`.
- `pyproject.toml`: Configuración de proyecto con `uv` y dependencias.

### Pruebas (`backend/`)
- `test_main.py`: Pruebas unitarias para endpoints `/` y `/api/ping` usando `httpx`.

### Scripts (`scripts/`)
- `start.sh`, `start.ps2`: Scripts para iniciar el servicio con Docker Compose (Linux/macOS/Windows).
- `stop.sh`, `stop.ps2`: Scripts para detener el servicio con Docker Compose.

### Docker
- `Dockerfile`: Imagen multistage con Python 3.13 y `uv`, servidor FastAPI expuesto en el puerto 8000.
- `docker-compose.yml`: Orquestación para levantar el servicio en el puerto 8000.

## Tecnologías
- **FastAPI**: Framework web para endpoints REST.
- **uv**: Gestor de paquetes rápido para Python.
- **Docker**: Contenedorización del servicio.
- **httpx**: Cliente HTTP para pruebas.
- **pytest**: Framework de pruebas unitarias.
