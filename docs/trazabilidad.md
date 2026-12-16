# Matriz de trazabilidad

Se actualiza al cerrar cada tarea (sección 11 de `Requerimientos/01-requerimientos-maestros.md`). Estados: `Pendiente`, `En curso`, `Cumplido`, `Pospuesto`, `Retirado`.

## Fase 0

| ID | Especificación SDD | Tareas o PR | Evidencia | Estado | Fecha |
| --- | --- | --- | --- | --- | --- |
| RM-PRE-01 | `specs/fase-0/tasks.md` T-08 | | `docs/excepciones.md` EX-01; lectura OK, escritura no rechazada | En curso (excepción EX-01) | 2026-12-15 |
| RM-PRE-02 | `specs/fase-0/tasks.md` T-09 | | `docs/evidencia/fase-0/resumen-verificaciones.md` | Cumplido | 2026-12-15 |
| RM-PRE-03 | `specs/fase-0/tasks.md` T-10 | | EX-02 cerrada (`docs/excepciones.md`); `verificar_openai.py` OK con la key del proyecto; límite de gasto configurado y retención cero solicitada (confirmado por Dario) | Cumplido | 2026-12-15 |
| RM-PRE-04 | `specs/fase-0/tasks.md` T-16 | | | Pendiente | |
| RM-PRE-05 | `specs/fase-0/tasks.md` T-13 a T-15 | | `tests/fixtures/sinteticos/` (20 tarjetas, 19 tickets), `tests/test_anonimizador.py`, `docs/ligas-variaciones.md` | Cumplido | 2026-12-15 |
| RM-PRE-06 | `specs/fase-0/tasks.md` T-01 a T-07 | | | En curso | |
| RM-PRE-07 | `specs/fase-0/tasks.md` T-17 | | | Pendiente | |
| RM-PRE-08 | `specs/fase-0/tasks.md` T-12 | | Resumen de verificaciones; SSH por llave y Easypanel confirmados por Dario; falta snapshot | En curso | 2026-12-15 |
| RM-PRE-09 | `specs/fase-0/tasks.md` T-11 | | Envío aceptado; falta confirmar llegada a bandeja | En curso | 2026-12-15 |
| RM-PRE-10 | n/a | | Pospuesto a PP (D17) | Pospuesto | 2026-12-15 |
| RM-PRE-11 | `specs/fase-0/tasks.md` T-17, T-18 | | | Pendiente | |
| RM-PRE-12 | `specs/fase-0/tasks.md` T-17, T-19 | | | Pendiente | |
| RM-PRE-13 | `specs/fase-0/tasks.md` T-17, T-19 | | | Pendiente | |

## Fase 1

| ID | Especificación SDD | Tareas o PR | Evidencia | Estado | Fecha |
| --- | --- | --- | --- | --- | --- |
| RM-INF-01 a RM-INF-03, RM-INF-05 | `specs/fase-1/` | | | Pendiente | |
| RM-INF-04 | n/a | | Pospuesto a PP (D17) | Pospuesto | 2026-12-15 |
| RM-DAT-01 a RM-DAT-04 | `specs/fase-1/` | | | Pendiente | |
| RM-ODO-01 a RM-ODO-04 | `specs/fase-1/` | | | Pendiente | |
| RM-AUT-01 a RM-AUT-05 | `specs/fase-1/` | | | Pendiente | |

Las fases 2 a 4 se agregan al iniciar su especificación.

## Acciones pendientes de Dario (fuera del repositorio)

- [ ] Aviso de privacidad actualizado (RM-PRE-12)
- [x] Solicitud de retención cero a OpenAI enviada 2026-12-15 (RM-PRE-03, RM-PRE-12)
- [ ] Respuesta de OpenAI a la retención cero: anotar resultado y fecha (aprobada o no elegible)
- [ ] Tipos de ticket en Odoo (RM-PRE-13)
- [ ] Snapshot del VPS (RM-PRE-08)
- [ ] Decisión sobre ChatGPT (RM-PRE-11)
