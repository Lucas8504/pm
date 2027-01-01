# Pasos generales del proyecto

Aplicación de Gestión de Proyectos MVP (Kanban Studio).
Frontend Next.js 16 + React 19, backend Python FastAPI, base de datos SQLite local, todo empaquetado en Docker. Gestor de paquetes Python: uv. Modelo de IA: `openai/gpt-oss-120b:free` vía OpenRouter.

## Requisito transversal de pruebas

- [x] Toda funcionalidad implementada debe cumplir un mínimo del **80% de cobertura en pruebas unitarias y de integración** (backend y frontend).
- [x] Ninguna parte se da por completada sin pruebas que respalden sus criterios de éxito.

---

## Parte 1: Planificación

Estado: **completado**.

- [x] Revisar el proyecto y el estado actual del código (frontend existente, directorios `backend/`, `docs/`, `scripts/`).
- [x] Crear `frontend/AGENTS.md` describiendo el código existente (componentes, lógica, pruebas).
- [x] Enriquece este documento (`docs/PLAN.md`) con subpasos enumerados en listas de verificación, pruebas y criterios de éxito por parte.
- [x] El usuario revisa y aprueba el plan.

**Criterios de éxito (Parte 1):**
- `frontend/AGENTS.md` describe la estructura, componentes, estado y pruebas del frontend actual.
- `docs/PLAN.md` contains, para cada parte, subpasos con checklist, pruebas y criterios de éxito verificables.
- El usuario dio su aprobación explícita al plan antes de continuar.

---

## Parte 2: Estructura

Configurar la infraestructura de Docker, el backend en `backend/` con FastAPI y los scripts de inicio y parada en `scripts/`. Debe servir un ejemplo de HTML estático para confirmar que un "hola mundo" funciona en local y realizar una llamada a la API.

### Infraestructura Docker
- [x] Crear `Dockerfile` (multistage) en la raíz que empaquete backend FastAPI.
- [x] Crear `docker-compose.yml` para levantar el servicio.
- [x] Configurar `uv` como gestor de paquetes Python en el contenedor.
- [x] Exponer el puerto del servicio y montar volúmenes locales.

### Backend FastAPI (`backend/`)
- [x] Crear la aplicación FastAPI (`main.py`) con un endpoint raíz que sirva HTML estático de ejemplo.
- [x] Añadir un endpoint mínimo de API (`/api/ping`) para confirmar conectividad backend.
- [x] Configurar el servidor con `uv` (dependencias en `pyproject.toml`).

### Scripts de inicio y parada (`scripts/`)
- [x] Crear `start.sh` y `stop.sh` (y equivalentes `.ps1` para Windows).
- [x] Soporte para Mac, PC y Linux.
- [x] Los scripts inician y detienen el contenedor/servicio correctamente.

### Pruebas
- [x] Prueba de humo: el backend responde en `/` con HTML "hola mundo".
- [x] Prueba de humo: la llamada a `/api/ping` responde `200` con contenido válido.
- [x] Prueba de integración: levantar el stack con Docker y validar que el servicio queda accesible.
- [x] Cobertura de pruebas unitarias del backend al 100% (superando el requisito de ≥ 80%).

**Criterios de éxito (Parte 2):**
- `docker compose up` deja el servicio accesible en local.
- `GET /` devuelve HTML estático de ejemplo (el "hola mundo").
- `GET /api/ping` responde `200`.
- `scripts/start` y `scripts/stop` funcionan en las plataformas objetivo.
- Cobertura de pruebas backend = 100% (≥ 80%).

---

## Parte 3: Integración del frontend

Actualizar el código para que el frontend se compile y sirva de forma estática, de modo que la aplicación muestre el tablero Kanban de demostración en `/`. Pruebas unitarias y de integración exhaustivas.

### Tareas
- [x] Compilar el frontend Next.js a estáticos (`next build`) y servirlos desde FastAPI en `/`.
- [x] Asegurar que `/` muestre el tablero Kanban de demostración (5 columnas, 8 tarjetas).
- [x] Mantener la funcionalidad actual (drag & drop, renombrado de columnas, alta/baja de tarjetas).
- [x] Adaptar rutas/asset paths para el servido estático (`STATIC_DIR` env var).

### Pruebas
- [x] Pruebas unitarias de la lógica del tablero (`src/lib/kanban.test.ts`).
- [x] Pruebas de componentes (Vitest) para el tablero, columnas y formularios.
- [x] Pruebas de integración: servir la app compilada y validar el render del tablero.
- [x] Pruebas E2E (Playwright): carga de `/`, agregar tarjeta, mover tarjeta.

**Criterios de éxito (Parte 3):**
- `/` sirve el tablero Kanban completo servido estáticamente por el backend.
- Todas las pruebas unitarias, de integración y E2E del frontend pasan.
- Cobertura combinada (unitaria + integración) ≥ 80%.
- Ninguna funcionalidad existente del frontend se rompe.
- Coverage frontend = 82.28% (superando el 80% requerido).

---

## Parte 4: Añadir una experiencia de inicio de sesión simulada

Actualizar la aplicación para que, al acceder a `/` por primera vez, se requiera iniciar sesión con credenciales ficticias ("usuario", "contraseña") para ver el tablero Kanban y poder cerrar sesión. Pruebas exhaustivas.

### Tareas
- [x] Implementar pantalla de login (`/login`) con los campos usuario y contraseña.
- [x] Validar las credenciales ficticias `usuario` / `contraseña`.
- [x] Al iniciar sesión correctamente, redirigir al tablero Kanban.
- [x] Añadir control de cierre de sesión (`/api/logout`) que vuelva al login.
- [x] Persistir la sesión mediante cookie httpOnly (`session_token`).
- [x] Middleware de autenticación que redirige a `/login` si no hay sesión válida.

### Pruebas
- [x] Prueba de integración: login con credenciales correctas funciona.
- [x] Prueba de integración: login con credenciales incorrectas devuelve 401.
- [x] Prueba de integración: logout elimina la cookie.
- [x] Prueba de integración: `/` sin sesión redirige a `/login`.
- [x] Prueba de unidad para `/api/ping`, `/api/login`, `/api/logout`, `/api/session`.

**Criterios de éxito (Parte 4):**
- No se puede ver el tablero sin autenticarse (redirect a `/login`).
- Solo las credenciales `usuario`/`contraseña` permiten el acceso.
- El cierre de sesión vuelve al login y elimina la cookie.
- Cobertura backend = 87% (superando el 80% requerido).

**Notas Implementadas:**
- Se agregó `python-multipart` como dependencia para el soporte de form data.
- Se añadió middleware de autenticación basado en cookies.
- Se creó endpoint `/api/session` para verificar estado de sesión.

---

## Parte 5: Modelado de la base de datos

Proponer un esquema de base de datos para el tablero Kanban y guardarlo en formato JSON. Documentar el enfoque en `docs/` y obtener la aprobación del usuario.

Estado: **completado** (esquema aprobado por el usuario).

### Tareas
- [x] Diseñar el esquema de BD para el tablero Kanban (tablas: `users`, `boards`, `board_columns`, `cards`).
- [x] Guardar el esquema en formato JSON (`docs/schema.json`).
- [x] Documentar el enfoque de la base de datos (SQLite local, creación si no existe, estructura) en `docs/DATABASE.md`.
- [x] Presentar el esquema al usuario para su aprobación.

### Pruebas
- [x] Prueba de esquema: el JSON es válido y refleja la estructura del tablero (`backend/test_schema.py`, 9 pruebas).
- [x] Prueba de integridad: el esquema soporta múltiples usuarios (aunque el MVP use uno).

**Criterios de éxito (Parte 5):**
- `docs/schema.json` existe y describe el esquema del tablero.
- El enfoque de BD está documentado en `docs/DATABASE.md`.
- El usuario aprobó el esquema antes de la implementación (Parte 6).

---

## Parte 6: Backend

Añadir rutas API para que el backend pueda leer y modificar el tablero Kanban de un usuario determinado. Pruebas exhaustivas con pruebas unitarias del backend. Si la base de datos no existe, se debe crear.

Estado: **completado**.

### Tareas
- [x] Implementar la capa de acceso a datos con SQLite (`backend/database.py`, crea BD y tablas automáticamente).
- [x] Rutas API para leer el tablero de un usuario (`GET /api/board`).
- [x] Rutas API para modificar el tablero (`POST /api/cards`, `PATCH /api/cards/{id}`, `DELETE /api/cards/{id}`, `POST /api/cards/{id}/move`, `PATCH /api/columns/{id}`).
- [x] Asociar el tablero al usuario autenticado.
- [x] Persistir los cambios en la BD SQLite.

### Pruebas
- [x] Pruebas unitarias de la capa de datos (CRUD sobre tablero/tarjetas, `backend/test_database.py`, 17 pruebas).
- [x] Pruebas unitarias de las rutas API (leer y modificar tablero, `backend/test_main.py`).
- [x] Prueba de integración: la BD se crea automáticamente si no existe.
- [x] Prueba de integración: los cambios persisten tras reiniciar.

**Criterios de éxito (Parte 6):**
- El backend lee y modifica el tablero del usuario autenticado.
- La BD se crea automáticamente si no existe.
- Los cambios persisten entre reinicios.
- Cobertura backend (database = 100%, main = 95%) superando ampliamente el 80% requerido.

---

## Parte 7: Frontend + Backend

Estado: **completado**.

### Tareas
- [x] Crear servicio de API en `frontend/src/lib/api.ts` con llamadas a `/api/board`, `/api/cards`, `/api/columns`, `/api/session`
- [x] Actualizar `KanbanBoard.tsx` para cargar estado desde backend vía `fetch` y sincronizar cambios (crear, editar, borrar, mover tarjetas, renombrar columnas)
- [x] Añadir loading state y redirección a `/login` si no hay sesión válida
- [x] Pruebas de integración con mocking de API (`KanbanBoard.test.tsx`: 4 tests)
- [x] Pruebas unitarias del servicio API (`api.test.ts`: 12 tests)
- [x] Cobertura frontend: 81.37% (superando el 80% requerido)

### Pruebas
- [x] Integración: carga del tablero desde API
- [x] Integración: crear y borrar tarjetas via API
- [x] Integración: loading state
- [x] Unitarias: servicio API (fetchBoard, createCard, updateCard, deleteCard, moveCard, renameColumn, checkSession)
- [x] Cobertura combinada frontend: 81.37% (superando el 80%)

**Criterios de éxito (Parte 7):**
- `/` sirve el tablero Kanban completo servido estáticamente por el backend y conectado a API
- Todas las pruebas unitarias, de integración y E2E del frontend pasan
- Cobertura combinada (unitaria + integración) ≥ 80%
- Ninguna funcionalidad existente del frontend se rompe

Hacer que el frontend utilice la API del backend para que la aplicación funcione como un tablero Kanban persistente. Pruebas exhaustivas.

### Tareas
- [ ] Reemplazar el estado local del frontend por llamadas a la API del backend.
- [ ] Cargar el tablero desde la API al iniciar sesión.
- [ ] Persistir cada cambio (mover, crear, editar, eliminar, renombrar) vía la API.
- [ ] Manejar estados de carga y error en las llamadas.

### Pruebas
- [ ] Pruebas de integración del frontend contra la API (mockeada o real).
- [ ] Pruebas E2E: el tablero persiste los cambios tras recargar.
- [ ] Pruebas unitarias de los hooks/servicios de API del frontend.

**Criterios de éxito (Parte 7):**
- El tablero carga y guarda desde/hacia el backend.
- Los cambios persisten tras recargar la página.
- Cobertura ≥ 80% en la integración frontend-backend.

---

## Parte 8: Conectividad con IA

Permitir que el backend realice una llamada a la IA mediante OpenRouter. Probar la conectividad con una prueba simple de "2+2" y asegurarse de que la llamada funcione correctamente.

Estado: **completado**.

### Tareas
- [x] Añadir el cliente de OpenRouter al backend (`backend/openrouter.py`).
- [x] Configurar `OPENROUTER_API_KEY` (en `.env` de la raíz) y el modelo `openai/gpt-oss-120b:free`.
- [x] Endpoint de prueba `/api/ai/test` que llama a la IA con "2+2".
- [x] Pruebas unitarias del cliente OpenRouter (`test_openrouter.py`: 9 pruebas).
- [x] Prueba de integración del endpoint de IA (`/api/ai/test`).

**Criterios de éxito (Parte 8):**
- El backend puede llamar a OpenRouter (endpoint `/api/ai/test` implementado).
- La prueba "2+2" devuelve una respuesta correcta (mockado en tests).
- Manejo adecuado de errores si la clave falta o la llamada falla.
- Cobertura del módulo openrouter: 80% (superando el 80% requerido).

---

## Parte 9: Ampliar la llamada al backend

Ampliar la llamada para que siempre llame a la IA con el JSON del tablero Kanban, además de la pregunta del usuario (y el historial de la conversación). La IA debe responder con Salidas Estructuradas que incluyan la respuesta al usuario y, opcionalmente, una actualización del Kanban. Pruebas exhaustivas.

Estado: **completado**.

### Tareas
- [x] Ampliar el contrato de llamada a la IA: tablero Kanban (JSON) + pregunta del usuario + historial de conversación.
- [x] Definir el formato de Salidas Estructuradas (respuesta al usuario + actualización opcional del Kanban con create/update/move/delete/rename).
- [x] Validar y deserializar la respuesta estructurada de la IA (con tolerancia a code fences).
- [x] Aplicar la actualización del Kanban al tablero si la IA la incluye.

### Pruebas
- [x] Pruebas unitarias del parseo/validación de Salidas Estructuradas (incluyendo coerción de int a str).
- [x] Pruebas unitarias de la construcción del prompt (tablero + pregunta + historial + normalización de roles).
- [x] Pruebas de integración del endpoint `/api/ai/chat` con IA mockeada (crear/borrar/mover/actualizar/renombrar).

**Criterios de éxito (Parte 9):**
- El backend envía tablero + pregunta + historial en cada llamada.
- La respuesta se parsea como Salidas Estructuradas válidas (95% coverage ai_service.py).
- Si la IA propone cambios al tablero, se aplican correctamente (con validación de pertenencia al tablero del usuario).
- Cobertura del flujo de IA: 95% (supera el 80% requerido).

---

## Parte 10: Widget lateral con IA

Añadir un atractivo widget lateral a la interfaz de usuario que admita el chat completo con la IA y permita que el LLM (según lo determine) actualice el Kanban en función de sus Salidas Estructuradas. Si la IA actualiza el Kanban, la interfaz de usuario se actualizará automáticamente.

Estado: **completado**.

### Tareas
- [x] Diseñar un widget lateral de chat con la IA (estética acorde al esquema de color del proyecto).
- [x] Enviar la pregunta del usuario + tablero + historial al backend (`/api/ai/chat`).
- [x] Mostrar la respuesta del usuario en el chat.
- [x] Si la IA actualiza el Kanban, reflejar los cambios en el tablero en tiempo real (actualización automática de la UI).
- [x] Mantener el historial de la conversación en el widget.

### Pruebas
- [x] Pruebas de integración del widget de chat (enviar mensaje, recibir respuesta).
- [x] Pruebas de integración: una actualización del Kanban de la IA se refleja en la UI.
- [x] Pruebas E2E del flujo completo chat → respuesta → actualización del tablero.

**Criterios de éxito (Parte 10):**
- El widget lateral permite un chat completo con la IA.
- La respuesta del usuario se muestra en el chat.
- Si la IA actualiza el Kanban, la UI se actualiza automáticamente.
- Cobertura ≥ 80% en el flujo del widget (alcanzado 97.22% en AiChatWidget, 82.9% total).
