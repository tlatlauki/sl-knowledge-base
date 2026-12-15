# Resumen de verificaciones de la Fase 0

Resultado de ejecutar `deploy/verificacion/*.py` el 2026-12-15. Las salidas completas están en archivos `salida-*.txt` locales (ignorados por Git). Este resumen no incluye secretos ni datos de clientes.

| Requerimiento | Script | Resultado |
| --- | --- | --- |
| RM-PRE-01 | `verificar_odoo.py` | Lectura de `helpdesk.ticket` OK. Escritura NO rechazada: excepción EX-01 (`docs/excepciones.md`). |
| RM-PRE-02 | `verificar_basecamp.py` | OK. Token renovado; proyecto piloto con 9 columnas y 116 tarjetas. |
| RM-PRE-03 | `verificar_openai.py` | OK. Responden `gpt-6-luna`, `gpt-6.1-terra`, `gpt-6.2-sol` y `gpt-6.2-astra` con `store=false`. Key del proyecto de la plataforma, con límite de gasto mensual y retención cero solicitada (confirmado por Dario, 2026-12-15); EX-02 cerrada. Falta la respuesta de OpenAI a la solicitud. |
| RM-PRE-08 | `verificar_vps.py` | Parcial. `kb.` y `chat.` resuelven a la misma IP; puertos 22, 80 y 443 abiertos. Dario confirmó Ubuntu, SSH solo con llave y Easypanel; falta el snapshot (manual). |
| RM-PRE-09 | `enviar_prueba_resend.py` | Envío aceptado por Resend (HTTP 200). Falta confirmar que llegó a la bandeja de entrada y no a spam (manual). |
