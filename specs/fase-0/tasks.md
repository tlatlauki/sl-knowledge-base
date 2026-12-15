# Fase 0: Preparación. Tareas

Cubre: RM-PRE-01 a RM-PRE-13 (según `requirements.md`). Estado: borrador para revisión.

Decisiones de esta etapa (Dario, 2026-12-15):
- Documentos de usuario en `Requerimientos/`; documentación final en `docs/`.
- Credenciales en un `.env` local fuera de Git; el agente ejecuta los scripts de verificación.
- El repositorio es público: los datos reales de Carnemart NO se suben (ver T-03). Pendiente de confirmación de Dario.
- Cada `push` se autoriza por separado.

## Bloque A. Repositorio y método (RM-PRE-06, RNF-04, RNF-05, RNF-12, RNF-14)

- [x] **T-01 Estructura base.** Crear `services/` (un directorio por servicio de la sección 2.3), `specs/`, `eval/`, `tests/fixtures/`, `deploy/`, `docs/`, con `.gitkeep` y un README breve por carpeta.
- [x] **T-02 Higiene del repositorio público.** `.gitignore` (`.env*`, `tests/fixtures/real/`, `docs/evidencia/**/salida-*.txt`, cachés de Python), `.env.example` sin valores, `SECURITY.md`, y regla gitleaks propia.
- [x] **T-03 Fixtures: real vs. sintético.** Carpeta `tests/fixtures/real/` ignorada por Git y `tests/fixtures/sinteticos/` versionada; README que explica la regla.
- [x] **T-04 Plantilla de PR.** `.github/pull_request_template.md` con `Cubre: RM-…` y lista de criterios cumplidos.
- [x] **T-05 Matriz de trazabilidad.** `docs/trazabilidad.md` con todos los RM de las fases 0 y 1 en estado `Pendiente` (RM-PRE-10 como `Pospuesto`).
- [x] **T-06 CI.** GitHub Actions: pytest, ruff, mypy y gitleaks. Configuración mínima en `pyproject.toml` (Python 3.12), con una prueba trivial para que la CI pase. Bloquea PR si falla.
- [x] **T-07 Bitácora.** Versión 1.5 del maestro: ajuste de RM-PRE-06 por la estructura de carpetas, y mención de la regla de fixtures.

**Revisión de Dario, luego `push` autorizado** para ver la CI en verde.

## Bloque B. Scripts de verificación con `.env` local (RM-PRE-01, 02, 03, 08, 09)

Python 3.12, solo `httpx`. Salidas en `docs/evidencia/fase-0/` sin secretos ni datos de clientes.

- [x] **T-08 Odoo.** `deploy/verificacion/verificar_odoo.py`: `search_read` de tickets del piloto y un intento de `write` que debe fallar (RNF-02).
- [x] **T-09 Basecamp.** `verificar_basecamp.py`: renueva el token, lee columnas y tarjetas de `Carnemart.com - 2026`.
- [x] **T-10 OpenAI.** `verificar_openai.py`: una llamada por cada modelo de la sección 3.1 con `store=false`; informa los IDs que fallan.
- [x] **T-11 Resend.** `enviar_prueba_resend.py`: envía el correo de prueba.
- [x] **T-12 VPS y DNS.** `verificar_vps.py`: resuelve `kb.` y `chat.dariomorales.com.mx`; revisa SSH y Docker si hay acceso.

**Ejecución:** la hago yo con tu `.env`; si falla algo que depende de ti (permisos, DNS), te lo reporto.

## Bloque C. Datos del piloto (RM-PRE-04, RM-PRE-05)

- [x] **T-13 Extractor de muestra.** Script que descarga 10 tickets y 10 tarjetas del piloto a `tests/fixtures/real/` (ignorado por Git).
- [ ] **T-14 Anonimizador.** Script que produce los sintéticos conservando la estructura; prueba de que no quedan correos, teléfonos ni nombres de la lista original.
- [ ] **T-15 Variaciones.** `docs/ligas-variaciones.md`: campos faltantes, formatos antiguos, tarjetas a mano, a partir de los datos reales.
- [ ] **T-16 Esquema de evaluación.** `eval/piloto.yaml` con esquema, validador de cuotas (5/5/5/3) y 5 preguntas de ejemplo; Dario completa las 30 con ayuda del agente.

## Bloque D. Documentos de decisión y privacidad (RM-PRE-07, 11, 12, 13)

- [ ] **T-17 Plantillas.** `docs/automatizacion-bc.md`, `docs/oauth-clientes.md`, `docs/inventario-datos-personales.md`, `docs/clasificacion-tickets.md`.
- [ ] **T-18 Guía de Codex.** Pasos para registrar el MCP con `[mcp_servers.kb]` y `codex mcp login kb`; la verificación real se hace en la Fase 2.
- [ ] **T-19 Seguimiento de acciones de Dario.** Lista en `docs/trazabilidad.md`: aviso de privacidad, solicitud de retención cero a OpenAI, tipos de ticket en Odoo, snapshot del VPS, decisión sobre ChatGPT.

## Bloque E. Cierre

- [ ] **T-20 Revisión de seguridad P0 (RNF-11).** Informe breve: secretos, repositorio público, fixtures.
- [ ] **T-21 Puerta P0.** Comprobar la lista de la sección 10 y actualizar la matriz.

## Orden y dependencias

A → B (necesita CI y estructura) → C (necesita B) → D (en paralelo con C) → E.
Pausas para tu revisión: tras el Bloque A, tras el B y al cerrar la fase.
