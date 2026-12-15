# Excepciones temporales

Desv√≠os aceptados por el responsable respecto al documento maestro. Cada una tiene condiciones y fecha l√≠mite; no cierra el requerimiento afectado.

## EX-01. Clave de Odoo con permiso de escritura en desarrollo

| Campo | Valor |
| --- | --- |
| Fecha | 2026-12-15 |
| Autoriza | Dario Morales |
| Requerimientos afectados | RM-PRE-01, RNF-02, puerta P0 |
| Estado | Vigente |

**Situaci√≥n.** La clave de Odoo disponible puede escribir en `helpdesk.ticket` (`has_access(write)` devolvi√≥ `true` el 2026-12-15). RNF-02 exige un usuario t√©cnico de solo lectura.

**Condiciones.**
1. RM-PRE-01 permanece `En curso`; no se marca `Cumplido` mientras dure la excepci√≥n.
2. El cliente de Odoo de la Fase 1 solo permite los m√©todos `search_read`, `read`, `search_count`, `fields_get` y `has_access`, y rechaza cualquier otro antes de enviar la petici√≥n. Una prueba autom√°tica lo verifica.
3. Ning√∫n m√≥dulo llama a `create`, `write`, `unlink` ni a otros m√©todos de escritura (revisi√≥n de c√≥digo).
4. La clave solo se usa en staging y no se comparte.
5. Antes de cerrar P0 se crea el usuario de integraci√≥n de solo lectura, se reemplaza la clave y `verificar_odoo.py` termina en `[OK]`.

**Cierre.** Se cierra cuando la verificaci√≥n de RM-PRE-01 pasa con la clave de solo lectura. La excepci√≥n se retira entonces de este documento marc√°ndola `Cerrada`.

## EX-02. Key de OpenAI de desarrollo sin lÌmite de gasto ni retenciÛn cero

| Campo | Valor |
| --- | --- |
| Fecha | 2026-12-15 |
| Autoriza | Dario Morales |
| Requerimientos afectados | RM-PRE-03, RNF-13, RM-PRE-12, puerta P0 |
| Estado | Vigente |

**SituaciÛn.** La key de OpenAI configurada es de desarrollo: sin proyecto propio de la plataforma, sin lÌmite de gasto mensual y sin solicitud de retenciÛn cero.

**Condiciones.**
1. RM-PRE-03 y RM-PRE-12 permanecen `En curso`.
2. Todas las llamadas usan `store=false`.
3. Con esta key solo se hacen verificaciones de conectividad y pruebas con datos sintÈticos. No se envÌan a OpenAI datos reales de clientes (por ejemplo, la clasificaciÛn `llm.classify` de tickets reales de RM-DAT-04 espera a la key definitiva).
4. Antes de cerrar P0 se crea el proyecto de OpenAI de la plataforma con su lÌmite mensual, se solicita la retenciÛn cero (o se documenta por quÈ no aplica) y se reemplaza la key.

**Cierre.** Se cierra al completar RM-PRE-03 con la key definitiva.
