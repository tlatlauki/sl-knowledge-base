# Fixtures

- `real/`: muestras reales del piloto. Ignorado por Git. Solo existe en la máquina de desarrollo; las pruebas que lo usan se omiten si está vacío (por ejemplo en CI).
- `sinteticos/`: versiones anonimizadas con la misma estructura (títulos con `(#ref)`, notas con campos etiquetados, `[bc-reply]`, subtareas, antecedentes). Es lo único versionado y lo que usa la CI.

La anonimización cambia nombres, correos, teléfonos y URLs de clientes; conserva la estructura, los números de referencia sintéticos y el orden de los campos.
