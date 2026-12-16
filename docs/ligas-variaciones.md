# Variaciones en las ligas entre tickets y tarjetas (piloto)

Cubre: RM-PRE-05, RM-PRE-07. Fuente: análisis del 2026-12-15 sobre el proyecto piloto (`deploy/verificacion/analizar_piloto.py`). Solo se publican conteos; los datos reales están fuera del repositorio.

## Alcance del análisis

- 116 tarjetas del proyecto piloto; 69 creadas en los últimos 3 meses (la automatización se generalizó en noviembre de 2026: 39 tarjetas ese mes y 23 en diciembre, contra 2 a 13 por mes antes).
- 53 tickets de Odoo enlazados desde esas 69 tarjetas.
- Fixtures: 20 tarjetas y 19 tickets anonimizados en `tests/fixtures/sinteticos/`.

## Marcas de liga en las 69 tarjetas recientes

| Regla (RM-LIG-02) | Tarjetas | Notas |
| --- | --- | --- |
| 1. URL `helpdesk.ticket/<id>` en las notas | 15 | Id interno. |
| 2. Línea `Migrado desde Odoo Helpdesk ticket #<id> (ref visible #<ref>)` | 8 | Confirma id y referencia. |
| 3. Nota `[bc-reply]` en el ticket con la URL de la tarjeta | 25 | Liga inversa. Un ticket llega a tener 40 notas `[bc-reply]`. |
| 4. `(#<ref>)` al final del título | 51 | La regla dominante; es la única marca en 21 tarjetas. |
| Sin ninguna marca | 17 | Creadas a mano; quedan para RM-LIG-07 (fase 3). |

- Cuando la regla 4 coincide con otra regla (30 tarjetas), ambas apuntan al mismo ticket. No hubo conflictos entre reglas.
- Las 51 referencias de título existen en Odoo.
- Un ticket aparece en las notas `[bc-reply]` de dos tarjetas distintas: un ticket puede tener más de una tarjeta.

## Notas de la tarjeta

| Campo | Tarjetas (de 69) |
| --- | --- |
| `Migrado desde…` | 8 (11 %) |
| `Cliente` y `Prioridad` | 12 (17 %) |
| `Responsable` | 11 |
| `Fecha límite` | 11 |
| `Descripción` | 9 |
| `Enlace` | 8 |
| Criterios Análisis, Ejecución y Seguimiento | 8 a 9 |
| `Detalle` | 2 |
| `Antecedentes en Odoo` | 1 |

Consecuencia para el parser (RM-LIG-01): las notas etiquetadas son minoría y aparecen incompletas. El contenido útil está sobre todo en comentarios (63 tarjetas) y subtareas (62 tarjetas).

## Subtareas

- Las subtareas Análisis, Ejecución y Seguimiento aparecen juntas en 10 tarjetas (14 %). En el resto hay otras subtareas o ninguna (RM-LIG-05).

## Tickets de Odoo enlazados (53)

- Referencia visible = id interno + 1 en los 53. En una tarjeta antigua (fuera de la ventana) se vio un ticket con referencia igual al id: el código nunca debe derivar uno del otro (RM-DAT-02).
- 44 cerrados (etapa `Resuelto`); el resto en `En espera`, `On Hold` o `Canceled`.
- Todos del equipo `Customer Care`.
- Ninguno tiene tipo de ticket (`ticket_type_id` vacío): confirma RM-PRE-13 y la clasificación inferida de RM-DAT-04.
- 52 tienen etiquetas, pero casi todas son nombres de personas. El catálogo de etiquetas tiene también etiquetas temáticas (`BUG`, `Incidencias`, `Issue`, `Cambio de contenido`) que pueden servir de señal para RM-DAT-04.
- Mensajes por ticket: mínimo 2, mediana 10, máximo 82.

## Pendiente (RM-PRE-07)

Ubicar el flujo de n8n o Make que crea las tarjetas y las notas `[bc-reply]`, y documentar sus reglas de formato para confirmar estas observaciones.
