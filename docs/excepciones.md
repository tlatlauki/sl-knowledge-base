# Excepciones temporales

Desvíos aceptados por el responsable respecto al documento maestro. Cada una tiene condiciones y fecha límite; no cierra el requerimiento afectado.

## EX-01. Clave de Odoo con permiso de escritura en desarrollo

| Campo | Valor |
| --- | --- |
| Fecha | 2026-12-15 |
| Autoriza | Dario Morales |
| Requerimientos afectados | RM-PRE-01, RNF-02, puerta P0 |
| Estado | Vigente |

**Situación.** La clave de Odoo disponible puede escribir en `helpdesk.ticket` (`has_access(write)` devolvió `true` el 2026-12-15). RNF-02 exige un usuario técnico de solo lectura.

**Condiciones.**
1. RM-PRE-01 permanece `En curso`; no se marca `Cumplido` mientras dure la excepción.
2. El cliente de Odoo de la Fase 1 solo permite los métodos `search_read`, `read`, `search_count`, `fields_get` y `has_access`, y rechaza cualquier otro antes de enviar la petición. Una prueba automática lo verifica.
3. Ningún módulo llama a `create`, `write`, `unlink` ni a otros métodos de escritura (revisión de código).
4. La clave solo se usa en staging y no se comparte.
5. Antes de cerrar P0 se crea el usuario de integración de solo lectura, se reemplaza la clave y `verificar_odoo.py` termina en `[OK]`.

**Cierre.** Se cierra cuando la verificación de RM-PRE-01 pasa con la clave de solo lectura. La excepción se marca entonces `Cerrada`.

## EX-02. Key de OpenAI de desarrollo sin límite de gasto ni retención cero

| Campo | Valor |
| --- | --- |
| Fecha | 2026-12-15 |
| Autoriza | Dario Morales |
| Requerimientos afectados | RM-PRE-03, RNF-13, RM-PRE-12, puerta P0 |
| Estado | Cerrada (2026-12-15) |

**Situación.** La key de OpenAI configurada era de desarrollo: sin proyecto propio de la plataforma, sin límite de gasto mensual y sin solicitud de retención cero.

**Condiciones (mientras estuvo vigente).**
1. RM-PRE-03 y RM-PRE-12 permanecían `En curso`.
2. Todas las llamadas usaban `store=false`.
3. Con esa key solo se hacían verificaciones de conectividad y pruebas con datos sintéticos, sin datos reales de clientes.

**Cierre.** Dario confirmó el 2026-12-15 que la key pertenece ya al proyecto de OpenAI de la plataforma, con límite de gasto mensual configurado y solicitud de retención cero enviada. Verificada con `verificar_openai.py` (4 modelos, `store=false`). Queda pendiente solo la respuesta de OpenAI a la solicitud de retención cero (RM-PRE-12).
