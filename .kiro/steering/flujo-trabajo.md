---
inclusion: always
---

# Flujo de trabajo autorizado por Dario

Estas reglas evitan pedir confirmación por acciones que ya están autorizadas (2026-12-15). Todo lo que no aparece aquí sigue requiriendo confirmación.

## Se hace sin preguntar

- Crear y editar archivos dentro del repositorio, salvo `.env` (nunca se modifica).
- Ejecutar `ruff`, `mypy`, `pytest`, `uv sync` y los scripts de `deploy/verificacion/`.
- Crear ramas con prefijo `chore/`, `feat/`, `fix/`, `docs/` o `test/` y hacer commits en ellas, con mensajes Conventional Commits y `Cubre: RM-…` en el cuerpo.
- Hacer `push` de esas ramas a `origin` (sin `--force`). Después se entrega el enlace para abrir el PR.
- Actualizar `docs/trazabilidad.md` y marcar tareas de `specs/` al cerrarlas.

## Se pregunta siempre

- Cualquier `push` a `main`, `--force`, borrado de ramas, reescritura de historial o fusión de PR.
- Subir o copiar datos reales de clientes fuera de `tests/fixtures/real/` (ignorado por Git).
- Mostrar, copiar o registrar valores de `.env` o cualquier secreto.
- Ejecutar acciones que envíen mensajes a terceros, cambien datos en Odoo, Basecamp u otros sistemas, o gasten dinero fuera de las llamadas mínimas de verificación.
- Cambios al documento maestro que alteren alcance (se registran en su bitácora).

## Pausas del método SDD

- Antes de iniciar cada fase y cada etapa (requerimientos, diseño, tareas) se presenta el resultado y se espera la revisión de Dario.
- Dentro de una etapa ya aprobada se avanza sin pedir permiso por cada tarea.
