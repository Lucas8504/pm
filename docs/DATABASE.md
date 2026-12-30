# Enfoque de base de datos

Documento de diseño para la Parte 5 del plan. El esquema completo (tablas, columnas, índices y semillas) está en `docs/schema.json`.

## Motor y almacenamiento

- Motor: **SQLite** (archivo único, sin servidor), según las decisiones técnicas del proyecto.
- Ubicación local (desarrollo): `backend/data/app.db`.
- Ubicación en Docker: `/app/data/app.db`, persistida con un volumen en `docker-compose.yml` para que los datos sobrevivan a reinicios del contenedor.
- **Creación automática**: si la BD no existe, el backend la crea al arrancar, aplica el esquema con `CREATE TABLE IF NOT EXISTS` y ejecuta las semillas. No se requiere ningún paso manual.

## Modelo de datos

```
users (1) ──── (0..1) boards (1) ──── (*) board_columns (1) ──── (*) cards
```

| Tabla | Propósito |
|---|---|
| `users` | Usuarios de la aplicación. El MVP usa uno (credenciales fijas), pero el esquema soporta muchos (UNIQUE en `username`). |
| `boards` | El tablero Kanban. Uno por usuario en el MVP, garantizado con UNIQUE en `user_id`. |
| `board_columns` | Las 5 columnas fijas del tablero, renombrables. Su orden lo define `position`. |
| `cards` | Tarjetas del tablero. Su orden dentro de la columna lo define `position`. |

### Reglas de integridad

- Borrados en cascada: al eliminar un usuario se borran su tablero, columnas y tarjetas.
- `(board_id, position)` único en `board_columns` y `(column_id, position)` único en `cards`: el orden siempre queda bien definido y sin duplicados.
- Toda clave foránea usa `ON DELETE CASCADE` y `NOT NULL` donde corresponde.

## Inicialización y semillas

1. Crear tablas si no existen (ver `docs/schema.json`, migración versión 1).
2. Sembrar el usuario MVP: `usuario` / `contraseña` (coincide con las credenciales implementadas en la Parte 4). La contraseña queda en texto plano solo para el MVP; el hash queda pendiente para una versión futura.
3. Al primer inicio de sesión de un usuario sin tablero, se crea su tablero y se siembran las 5 columnas fijas: Backlog, Discovery, In Progress, Review, Done.

## Restricciones del MVP (y cómo relajarlas)

| Restricción MVP | Cómo se garantiza | Cómo se relaja a futuro |
|---|---|---|
| Un solo usuario | Solo se siembra un usuario | Agregar más filas en `users` (el esquema ya lo soporta) |
| 1 tablero por usuario | UNIQUE en `boards.user_id` | Quitar la restricción UNIQUE y permitir N tableros |
| 5 columnas fijas | Semillas por tablero; la API no expone alta/baja de columnas | Exponer endpoints de columnas y quitar la semilla fija |
| Contraseña en texto plano | Credenciales fijas del MVP | Aplicar hash (bcrypt/argon2) en `users.password` |

## Mapeo con el frontend

El frontend consume un `BoardData` con esta forma:

```json
{
  "columns": [{ "id": "...", "title": "...", "cardIds": ["..."] }],
  "cards": { "<id>": { "id": "...", "title": "...", "details": "..." } }
}
```

- `GET /api/board` (Parte 6) devolverá ese shape: consulta `board_columns` ordenado por `position` y `cards` ordenado por `position`, y arma `cardIds` en ese orden.
- Mover una tarjeta = reasignar `column_id` y recomputar `position` (y las posiciones de la columna afectada).
- Renombrar columna = `UPDATE board_columns SET title`.

## IA (Partes 8 a 10)

- El backend enviará el tablero completo como JSON (el mismo shape del frontend) a OpenRouter junto con la pregunta del usuario y el historial.
- Las Salidas Estructuradas de la IA incluirán, opcionalmente, operaciones sobre el tablero (crear/editar/mover tarjetas), que el backend traducirá a INSERT/UPDATE sobre `cards` (y `position` de las columnas afectadas).

## Versionado y migraciones

- `docs/schema.json` lleva el campo `version` y la lista de `migrations`; la versión 1 es el esquema inicial.
- Cambios futuros de esquema se agregan como migraciones numeradas (nuevas entradas en `migrations`) y se aplican con `ALTER TABLE` / `CREATE TABLE` idempotentes.

## Cómo probar el esquema

```bash
cd backend
python -m pytest test_schema.py -v
```

Las pruebas validan que `docs/schema.json` sea JSON válido, refleje la estructura del tablero (tablas, claves foráneas, orden por posición, columnas fijas) y soporte múltiples usuarios aunque el MVP use uno.
