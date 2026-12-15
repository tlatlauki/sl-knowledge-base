# Seguridad

Este repositorio es público. Reglas:

- No se suben secretos, `.env`, tokens ni llaves. La CI ejecuta gitleaks y falla si encuentra alguno.
- No se suben datos reales de clientes ni de su personal. Los datos reales viven en `tests/fixtures/real/` (ignorado por Git); lo versionado en `tests/fixtures/sinteticos/` está anonimizado.
- La salida de los scripts de verificación con datos de clientes no se versiona (`docs/evidencia/**/salida-*.txt`).

Para reportar una vulnerabilidad, escribe al responsable del proyecto (Dario Morales) sin abrir un issue público.
