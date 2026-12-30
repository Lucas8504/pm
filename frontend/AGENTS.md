# Documentación del Frontend (Kanban Studio)

## Descripción General
El frontend es una SPA desarrollada con Next.js 16 (App Router) y React 19, con TailwindCSS v4 para estilos y `@dnd-kit` para arrastrar y soltar (drag & drop).

## Estructura de Componentes y Archivos

### Core & Estado (`src/lib/kanban.ts`)
- **Tipos de datos**: `Card`, `Column`, `BoardData`.
- **Datos iniciales (`initialData`)**: 5 columnas fijas (`col-backlog`, `col-discovery`, `col-progress`, `col-review`, `col-done`) y 8 tarjetas de ejemplo.
- **Utilidades**: `moveCard(columns, activeId, overId)` para reordenar dentro de la misma columna o mover entre columnas, y `createId(prefix)`.

### Componentes de UI (`src/components/`)
- `KanbanBoard.tsx`: Componente contenedor principal. Maneja el estado `board` y `activeCardId`. Configura los sensores y el contexto de `@dnd-kit`.
- `KanbanColumn.tsx`: Representa cada columna droppable. Permite renombrar el título de la columna en vivo y agregar/eliminar tarjetas.
- `KanbanCard.tsx`: Tarjeta drag-and-drop sortable individual. Incluye botón de eliminación.
- `KanbanCardPreview.tsx`: Renderizado overlay mientras se arrastra una tarjeta.
- `NewCardForm.tsx`: Formulario inline para agregar una nueva tarjeta a una columna.

### Pruebas Existentes
- **Pruebas unitarias/componentes (`vitest`)**:
  - `src/lib/kanban.test.ts`: Prueba la lógica pura de movimiento de tarjetas.
  - `src/components/KanbanBoard.test.tsx`: Prueba el renderizado de columnas, renombrado y creación/eliminación de tarjetas.
- **Pruebas End-to-End (`playwright`)**:
  - `tests/kanban.spec.ts`: Verifica la carga del tablero, agregado de tarjeta y movimiento drag & drop real mediante mouse.
