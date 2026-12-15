# Fase 0: Preparación. Requerimientos

| Campo | Valor |
| --- | --- |
| Flujo | SDD abreviado: requerimientos y tareas (sin diseño) |
| Documento maestro | `Requerimientos/01-requerimientos-maestros.md` v1.4 |
| Puerta | P0 |
| Estado | Borrador para revisión |

## 1. Alcance

Dejar listos los accesos, los datos de prueba y el repositorio para empezar la Fase 1. Las credenciales ya existen (confirmado por Dario). Esta fase no escribe código de la plataforma.

### 1.1 Decisión de estructura de carpetas (desvío de RM-PRE-06)

RM-PRE-06 pide los documentos maestros en `docs/`. Decisión de Dario (2026-12-15):

- `Requerimientos/`: documentos de requerimientos del usuario (maestro y plan técnico). Se quedan donde están.
- `docs/`: documentación final del proyecto (README operativo, guías, runbooks, `trazabilidad.md`).

Ajuste propuesto a RM-PRE-06 (se registra en la bitácora como v1.5 si se aprueba): la primera viñeta pasa a decir que los documentos viven en `Requerimientos/` y `docs/` contiene la documentación final.

### 1.2 Quién hace qué

| Responsable | Requerimientos |
| --- | --- |
| Agente (código y documentos en el repositorio) | RM-PRE-06, esqueleto de RM-PRE-04 y RM-PRE-05, guías de verificación de los demás |
| Dario (acciones en sistemas externos o decisiones) | RM-PRE-01, 02, 03, 07, 08, 09, 11, 12 y 13; preguntas y datos reales de RM-PRE-04 y RM-PRE-05 |
| Pospuesto | RM-PRE-10 (a PP, decisión D17) |

El agente no usa credenciales de producción de terceros ni las guarda en el repositorio (RNF-12). Las comprobaciones que requieren credenciales las ejecuta Dario con un script que el agente entrega (`deploy/verificacion/`), y Dario pega la salida como evidencia.

## 2. Requerimientos cubiertos

Cada uno conserva los criterios de aceptación del documento maestro. Aquí solo se agrega cómo se obtiene la evidencia.

| ID | Prioridad | Responsable | Evidencia propuesta |
| --- | --- | --- | --- |
| RM-PRE-01 Usuario técnico de Odoo | Debe | Dario | Script `verificar_odoo` (lectura OK, escritura rechazada); salida en `docs/evidencia/fase-0/` |
| RM-PRE-02 Acceso a Basecamp | Debe | Dario | Script `verificar_basecamp` (columnas y tarjetas del piloto) |
| RM-PRE-03 Cuenta de OpenAI | Debe | Dario | Script `verificar_openai` (una llamada por modelo de la sección 3.1, con `store=false`); captura del límite de gasto y de la solicitud de retención cero |
| RM-PRE-04 Conjunto de evaluación | Debe | Dario con el agente | `eval/piloto.yaml` con 30 o más preguntas; el agente entrega esquema y un validador de cuotas (5 de "cómo se resolvió", 5 de responsables, 5 de historial, 3 sin respuesta) |
| RM-PRE-05 Muestra de ligas | Debe | Dario con el agente | Fixtures en `tests/fixtures/` (10 tickets y 10 tarjetas, anonimizados) y `docs/ligas-variaciones.md` |
| RM-PRE-06 Repositorio y método | Debe | Agente | Estructura de carpetas, plantilla de PR, `docs/trazabilidad.md`, CI (pruebas, ruff, mypy, gitleaks) corriendo en GitHub |
| RM-PRE-07 Automatización existente | Debería | Dario | `docs/automatizacion-bc.md` con las reglas de formato del flujo n8n o Make |
| RM-PRE-08 VPS y DNS | Debe | Dario | Guía y script `verificar_vps` (SSH por llave, DNS, Docker); nota del snapshot |
| RM-PRE-09 Resend | Debe | Dario | Script `enviar_prueba_resend`; captura de llegada a bandeja |
| RM-PRE-11 Clientes MCP | Debe | Dario | Captura de `codex mcp` listo; decisión sobre ChatGPT; URLs de redirección en `docs/oauth-clientes.md` |
| RM-PRE-12 Privacidad | Debe | Dario | Aviso de privacidad revisado, solicitud a OpenAI, `docs/inventario-datos-personales.md` (el agente entrega la plantilla) |
| RM-PRE-13 Clasificación | Debe | Dario | Tipos creados en Odoo; `docs/clasificacion-tickets.md` con definiciones y severidad |
| RM-PRE-10 Respaldos externos | Pospuesto a PP | n/a | Registrado en la matriz como `Pospuesto` (D17) |

Requerimientos no funcionales que aplican ya: RNF-04, RNF-05, RNF-12 y RNF-14 (por la CI), y RNF-02 (verificado en RM-PRE-01).

## 3. Criterios de la fase

La fase cierra cuando se cumple la puerta P0 (sección 10 del maestro): RM-PRE-01 a 06, 08, 09 y 11 a 13 cumplidos, y las APIs de Odoo, Basecamp y OpenAI responden con las credenciales de la plataforma.

## 4. Riesgos y supuestos

- Los IDs de modelos de la sección 3.1 pueden haber cambiado. RM-PRE-03 los confirma y, si cambian, se actualiza el maestro (bitácora).
- Los fixtures contienen datos de un cliente real. Se anonimizan antes de entrar al repositorio, que es privado salvo que Dario indique lo contrario.
- La CI de GitHub solo es verificable al subir cambios al remoto. Se pide autorización a Dario antes de cada `push`.
- Los scripts de verificación de la Fase 0 son temporales. Se escriben en Python 3.12 para alinearse con D12, sin dependencias fuera de `httpx`.
