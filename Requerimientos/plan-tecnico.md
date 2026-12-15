# Plan técnico: Base de conocimiento de proyectos con RAG y MCP

Versión exportada el 2026-12-15 desde el [plan técnico en Claude Docs](https://claude.ai/artifact/UWcsSE11DNjYR64ot1r4Nn). Autor: Dario Morales. Esta copia es la referencia para el método SDD; si cambia el original, se vuelve a exportar.

## Resumen y supuestos

La propuesta es una base de conocimiento autohospedada en un VPS, que junta tres fuentes en un solo índice: tickets de Odoo, tarjetas de Basecamp con sus comentarios, y una wiki curada por el equipo. Encima corre un agente RAG que responde siempre con citas a la fuente, expuesto a clientes de IA por un servidor MCP con OAuth. Un MVP sobre un solo proyecto piloto (ingesta de Odoo y Basecamp, búsqueda con citas, MCP de solo lectura y chat web) cabe en unas 4 semanas y media de una persona que trabaja con asistentes de IA, y el plan completo en unas 8.

La pieza que da valor no es el chatbot sino la **trazabilidad**: poder ir de un requerimiento a su ticket, a la tarjeta donde se resolvió, a los commits y a los incidentes posteriores. Por eso el modelo de datos guarda entidades y relaciones explícitas, no solo fragmentos de texto con vectores.

**Supuestos y decisiones** (confirmados por Dario el 13 de diciembre de 2026; se citan como \[S#\] en el resto del documento):

| # | Tema | Estado | Detalle |
| --- | --- | --- | --- |
| S1 | Sistema de tickets | Confirmado | Odoo, solo el módulo de Asistencia (Helpdesk). |
| S2 | Versión y API de Odoo | Confirmado | Odoo 19 en Odoo Online, con API web completa. API JSON-2 verificada el 13 de diciembre: una llamada real a helpdesk.ticket/search\_read devolvió 5 tickets. Odoo 19 ya incluye la API JSON-2, que es la que se usará porque XML-RPC y JSON-RPC están en desuso. |
| S3 | Basecamp | Confirmado | Versión más reciente, con tabla de tarjetas por proyecto. |
| S4 | Liga ticket-tarjeta | Confirmado | Ya existe: referencia visible en el título de la tarjeta, enlace al ticket en sus notas y nota \[bc-reply\] en Odoo con la URL de la tarjeta (ver Liga entre ticket y tarjeta). |
| S5 | Git | Confirmado | El código está en Git, pero hoy PR y commits no mencionan el ticket. Se propone una convención desde ahora y una liga histórica aproximada (ver Otras fuentes). |
| S6 | VPS | Confirmado | Contabo Cloud VPS 10 NVMe: 4 núcleos, 8 GB de RAM y 75 GB NVMe. |
| S7 | LLM externo | Confirmado | Sí, con modelos de OpenAI. |
| S8 | Identidad | Decidido | Autenticación propia de la plataforma, sin proveedor corporativo. |
| S9 | Volumen | Confirmado | Menos de 50 proyectos, 20 000 tickets y 10 000 tarjetas. |
| S10 | Equipo y alcance | Confirmado | Una persona con IA en todo el ciclo; MVP con un proyecto piloto, ya elegido. |
| S11 | Embeddings | Decidido | Modelo local en el VPS para el MVP. |
| S12 | Dominio | Confirmado | dariomorales.com.mx; la infraestructura actual es de staging. |

**Decisiones del 15 de diciembre de 2026:**

- **Proyecto piloto:** `Carnemart.com - 2026` en Basecamp (cliente Carnemart / Grupo Bafar). Sus tickets de Odoo son los ligados desde sus tarjetas, más sus antecedentes.
- **Repositorio:** `sl-knowledge-base`, en GitHub, con CI en GitHub Actions.
- **Correo saliente:** Resend, para restablecer contraseñas y avisos.
- **Ambiente:** el VPS actual es de staging; los respaldos externos se implementan al pasar a producción.
- **Proveedor de IA:** la plataforma usa solo OpenAI, con API de pago por uso.
- **Clientes del MCP:** Codex con la API key; ChatGPT solo si alguien tiene un plan que permita conectores MCP personalizados. Para quien no programa, el chat web, que se adelanta al MVP como interfaz propia servida por kb-api.
- **Clasificación de tickets:** hoy no hay tipos ni etiquetas de incidente, mantenimiento o cambio. Se propone crear esos tipos en Odoo para tickets nuevos y clasificar el histórico con un modelo pequeño de OpenAI, marcando el resultado como inferido.
- **Privacidad:** ningún cliente prohíbe por contrato el uso de IA en la nube.

## Arquitectura general

La arquitectura tiene cinco capas en un solo VPS: fuentes, ingesta, un Postgres que guarda todo, un servicio RAG, y dos puertas de acceso (MCP para clientes de IA y un chat web). Todas las personas entran con cuentas propias de la plataforma \[S8\].

```mermaid
flowchart TB
  subgraph Fuentes
    O[Odoo Asistencia<br/>tickets y mensajes]
    B[Basecamp<br/>tarjetas y comentarios]
    W[Wiki Outline<br/>fase 3]
    G[Git<br/>fase 3]
  end
  O & B & W & G --> I[Ingesta incremental cada 15 min<br/>crudo, limpieza, ligas, fragmentos, embeddings]
  E[Embeddings bge-m3<br/>local en CPU] <--> I
  I --> P[(Postgres 17 + pgvector<br/>crudos, entidades y relaciones, fragmentos)]
  P --> R[Servicio RAG kb-api<br/>búsqueda híbrida, grafo, citas y permisos]
  E <--> R
  R <--> L[API de OpenAI<br/>solo fragmentos por pregunta]
  A[Autenticación propia<br/>usuarios, 2FA, OAuth 2.1] --> M
  R --> M[Servidor MCP<br/>solo lectura en el MVP]
  R --> C[Chat web<br/>MVP, en kb-api]
  X[Codex, ChatGPT y otros clientes MCP] --> M
  N[Navegador] --> C
```

La ingesta nunca escribe en Odoo ni en Basecamp; solo lee. El servicio RAG es el único que habla con el LLM, y el MCP y el chat son clientes delgados de ese servicio, así que las reglas de permisos y citas viven en un solo lugar.

## Ingesta desde Odoo y Basecamp

La ingesta es incremental: cada conector guarda un cursor (última fecha `write_date` o `updated_at` procesada) y cada 15 minutos trae solo lo que cambió. Una vez al día corre una reconciliación completa para detectar borrados y archivados. Todo lo que llega se guarda primero crudo (JSON original) y después se normaliza, para poder reprocesar sin volver a llamar a las APIs.

### Odoo

- **API** \[S2\]: Odoo 19 incluye la API JSON-2 (`POST /json/2/<modelo>/<método>`, autenticación `Authorization: bearer <API key>`). Es la que se usará: XML-RPC y JSON-RPC siguen funcionando en la 19, pero están en desuso y se retiran en Odoo 22 (instalación propia) o 21.1 (Odoo Online). La instancia es Odoo Online. La API JSON-2 está verificada con una llamada real a helpdesk.ticket/search\_read (13 de diciembre). Además hay claves API activas para n8n y Make, y lo más probable es que la automatización que crea tarjetas y notas \[bc-reply\] corra en una de esas dos herramientas. Esas claves están en un usuario personal y sin vencimiento; la base de conocimiento usará su propia clave, en un usuario técnico de solo lectura.
- **Usuario técnico**: crear un usuario de integración de solo lectura con API key propia, con acceso a Asistencia y a contactos. Nunca usar la cuenta de una persona.
- **Modelos a leer** \[S1\]: `helpdesk.ticket`, `mail.message` filtrado por `model='helpdesk.ticket'` y `res_id` para el hilo de conversación, `ir.attachment` para adjuntos, `res.partner` (cliente), `res.users` (responsables), `helpdesk.team`, `helpdesk.stage` y `helpdesk.ticket.type`.
- **Campos clave**: id interno, referencia visible del ticket (son números distintos), título, descripción, cliente, equipo, etapa, prioridad, tipo (soporte, cambio, incidente), responsable, fechas de creación, asignación y cierre, etiquetas.
- **Incremental**: `search_read` con dominio `[('write_date', '>', cursor)]`, ordenado por `write_date`, en lotes de 200. En el MVP solo se ingieren los tickets ligados desde las tarjetas del proyecto piloto (Carnemart.com - 2026) y sus antecedentes.
- **Filtrado**: los mensajes internos (notas) y los mensajes al cliente se marcan distinto. Las notas internas suelen tener lo técnico, pero pueden tener datos sensibles.

### Basecamp

- **API**: Basecamp 4 usa la API "bc3" con OAuth 2 (ya no acepta Basic auth). Registrar una app de integración en Launchpad y autorizarla con una cuenta técnica que esté invitada a todos los proyectos que se van a indexar \[S3\].
- **Límites**: alrededor de 50 peticiones cada 10 segundos por IP. Respetar `Retry-After` en respuestas 429 y usar backoff exponencial en 5xx.
- **Paginación**: seguir siempre la cabecera `Link` con `rel="next"`; no construir URLs de página a mano.
- **Qué leer por proyecto**: tabla de tarjetas (columnas y tarjetas, con pasos), comentarios de cada tarjeta, y también mensajes, documentos y to-dos si el equipo documenta ahí. Los adjuntos se descargan y se extrae texto (PDF, DOCX).
- **Incremental**: listar grabaciones por tipo (`/projects/recordings.json?type=Kanban::Card`, y `Comment`) ordenando por actualización, y cortar al llegar al cursor.
- **Casi en tiempo real (opcional, fase 3)**: webhooks de Basecamp por proyecto hacia un endpoint del VPS, que solo encola el id para que el worker lo traiga. El polling se mantiene como red de seguridad.

### Liga entre ticket y tarjeta

Esta liga es la columna vertebral de la trazabilidad \[S4\], y ya existe: una automatización crea la tarjeta desde el ticket y deja rastro en ambos lados. El ingestor no tiene que adivinar nada; solo leer esas marcas.

**Lo que ya trae cada tarjeta de Basecamp:**

- Título con la referencia visible al final: `Re: Reporte de hallazgo – Perfil Progresivo | Bafar (#12756)`.
- Notas con campos etiquetados, uno por línea: `Migrado desde Odoo Helpdesk ticket #12755 (ref visible #12756)`, `Cliente`, `Prioridad`, `Responsable`, `Fecha límite`, `Descripción`, `Detalle`, `Antecedentes en Odoo` (otros tickets, como `#11863` y `#12226`), `Enlace` (URL a `helpdesk.ticket/12755`) y tres criterios: Análisis, Ejecución y Seguimiento.
- Subtareas Análisis, Ejecución y Seguimiento, cada una con responsable y fecha, y horas registradas en la tarjeta.

**Lo que ya trae cada ticket de Odoo:** notas internas `[bc-reply]` en el chatter con la URL de la tarjeta (`.../buckets/<proyecto>/card_tables/cards/<tarjeta>`), el id del mensaje del cliente que se atendió y la subtarea de seguimiento creada.

**Regla clave:** el id interno de Odoo (12755) y la referencia visible (12756) son números distintos. El modelo guarda los dos en el ticket, el título de la tarjeta se resuelve por la referencia visible, y la URL de las notas por el id interno. Nunca se asume que son iguales ni que difieren en uno.

**Cómo se detecta la liga**, de más a menos confiable:

1. URL `helpdesk.ticket/<id>` en el campo `Enlace` de las notas de la tarjeta (id interno, confianza 1.0).
2. Línea `Migrado desde Odoo Helpdesk ticket #<id> (ref visible #<ref>)`, que confirma ambos números.
3. Nota `[bc-reply]` en el ticket con la URL de la tarjeta (liga en sentido inverso; además registra cada respuesta del cliente atendida en Basecamp).
4. `(#<ref>)` al final del título, buscando el ticket por su referencia visible.
5. Si nada aplica (tarjetas antiguas o creadas a mano), liga sugerida por similitud que alguien confirma.

Si dos marcas apuntan a tickets distintos, la tarjeta se marca para revisión en lugar de elegir una.

**Qué más se aprovecha de esta convención:**

- `Antecedentes en Odoo` se convierte en relaciones `antecedente` entre tickets, que alimentan la herramienta `trazabilidad` y la búsqueda de incidentes similares.
- Los criterios y las subtareas Análisis, Ejecución y Seguimiento, con sus fechas de cierre, son el registro de cómo se resolvió el ticket; el comentario o la subtarea de Seguimiento cerrada se indexa como `tipo_contenido=resolucion`.
- Las horas de Basecamp y las hojas de horas de Odoo se guardan como esfuerzo del ticket.
- Los proyectos de Basecamp tienen nombre de cliente y año (por ejemplo `Carnemart.com - 2026`), así que cada proyecto se liga a un cliente y las consultas por cliente juntan varios años.

**Duplicados:** la automatización copia la descripción del ticket en las notas de la tarjeta, y las notas `[bc-reply]` repiten lo que ya está en Basecamp. Para no indexar dos veces lo mismo, de la tarjeta se indexan `Detalle`, criterios y comentarios (la `Descripción` copiada se omite), y las notas `[bc-reply]` se guardan como eventos de liga, no como texto para la búsqueda. Los títulos se normalizan quitando prefijos como `Re:`.

**Fuente de verdad:** los campos del ticket (etapa, prioridad, responsable, cliente) se toman de Odoo; los de las notas de la tarjeta son una foto del momento de la migración y solo se usan si Odoo no los tiene.

### Otras fuentes

- **Wiki curada** (Outline, fase 3): decisiones de arquitectura (ADR), fichas de proyecto, runbooks y postmortems. Se lee por su API igual que las demás fuentes.
- **Git** \[S5\] (fase 3): títulos y descripciones de PR, mensajes de commit y lista de archivos tocados, para cerrar la cadena requerimiento, solución y código. No se indexa el código fuente completo.

**Convención para Git desde ahora.** Hoy PR y commits no mencionan el ticket, así que se propone una convención ligera, que no cambia la forma de trabajar:

1. Rama con la referencia visible del ticket: `ticket-12756-colonia-lp`.
2. Plantilla de PR con una línea fija `Ticket: #12756` y, opcional, `Tarjeta: <URL de Basecamp>`.
3. Mensajes de commit con el prefijo `#12756` cuando el cambio es de un ticket.
4. Un chequeo automático en el repositorio (GitHub Action o equivalente) que avisa, sin bloquear, si un PR no trae `Ticket:`.

El ingestor toma la liga de la línea `Ticket:`, luego del nombre de la rama y luego de los commits, con confianza 1.0.

**Liga histórica aproximada (fuera del MVP).** Para PR anteriores a la convención se sugieren ligas cruzando repositorio del proyecto, fechas (PR fusionado mientras la subtarea Ejecución estaba abierta o hasta 3 días después), autor igual al responsable de la tarjeta y similitud de texto entre el PR y el `Detalle` de la tarjeta. Se guardan como `relacionado_con` con confianza de 0.3 a 0.7, se muestran en las respuestas como "posible" y nunca como hecho, y alguien las confirma o descarta.

## Modelo de datos y trazabilidad

El modelo tiene tres capas en un mismo Postgres: documentos crudos tal como llegan, entidades normalizadas con relaciones explícitas (un grafo ligero en tablas), y fragmentos con embeddings para la búsqueda. La capa de entidades es la que permite preguntar "¿qué incidentes tuvo el requerimiento X y cómo se resolvieron?" sin depender de que el LLM adivine.

### Entidades

| Entidad | Origen | Campos principales |
| --- | --- | --- |
| Proyecto | Basecamp + ficha en la wiki | código, nombre, cliente, estado, stack, repositorios, ambientes, líder técnico, gerente |
| Persona | OIDC + Odoo + Basecamp | nombre, correo, rol, equipo, ids en cada sistema |
| Cliente | Odoo `res.partner` | nombre, contactos, contrato o SLA |
| Requerimiento | Wiki o ticket tipo "cambio" | código, título, descripción, criterios de aceptación, prioridad, estado, solicitante |
| Ticket | Odoo | número, tipo, etapa, prioridad, cliente, responsable, fechas, hilo de mensajes |
| Tarjeta | Basecamp | id, título, columna, asignados, pasos, comentarios, fechas |
| Incidente | Ticket tipo "incidente" o postmortem en la wiki | severidad, inicio, detección, mitigación, resolución, causa raíz, acciones |
| Mantenimiento | Ticket o tarjeta etiquetada | tipo (correctivo, preventivo, evolutivo), ventana, resultado |
| Solución | Comentario de cierre, PR o commit | resumen, enlace, autor, fecha |
| Decisión (ADR) | Wiki | contexto, decisión, consecuencias, fecha, estado |

### Relaciones

Una tabla `relacion(origen_tipo, origen_id, tipo, destino_tipo, destino_id, confianza, fuente, confirmada_por, creada_en)` guarda todas las ligas. Tipos iniciales:

- `pertenece_a` (ticket, tarjeta o requerimiento hacia proyecto)
- `origina` (ticket hacia requerimiento)
- `se_trabaja_en` (ticket hacia tarjeta)
- `resuelto_por` (ticket o tarjeta hacia solución)
- `implementa` (PR o commit hacia requerimiento)
- `causado_por` (incidente hacia cambio o solución previa)
- `responsable` (persona hacia proyecto, con rol y vigencia)
- `relacionado_con` (sugerencias por similitud, con `confianza` < 1)

La columna `confianza` distingue ligas explícitas (1.0) de inferidas, y `confirmada_por` registra quién validó una sugerencia. Con esto una consulta recursiva en SQL arma la matriz de trazabilidad de un proyecto: requerimiento, tickets, tarjetas, soluciones e incidentes posteriores.

### Metadatos de cada fragmento

Cada fragmento indexado lleva metadatos que sirven para filtrar, para permisos y para citar:

- `fuente` (odoo, basecamp, wiki, git) y `url_origen` para la cita
- `entidad_tipo`, `entidad_id`, `proyecto_id`, `cliente_id`
- `autor`, `fecha_creacion`, `fecha_actualizacion`
- `tipo_contenido` (descripción, comentario, nota interna, resolución, adjunto)
- `estado` de la entidad al indexar (abierto, cerrado)
- `acl` (lista de grupos o proyectos que pueden verlo)
- `hash` del texto, para no re-embeber lo que no cambió

### Ficha de proyecto curada

Cada proyecto tiene una página en la wiki con una plantilla fija: resumen, cliente, responsables por rol con fechas, arquitectura y stack, ambientes y accesos (enlaces, nunca contraseñas), dependencias externas, decisiones, runbooks y contactos de escalamiento. El agente puede proponer actualizaciones a la ficha, pero una persona las aprueba.

## Chunking y embeddings

El chunking sigue la estructura de cada fuente en lugar de cortar por número fijo de caracteres, porque un ticket o una tarjeta ya es una unidad con sentido. La búsqueda es híbrida: texto completo de Postgres más vectores con pgvector, fusionados y reordenados.

### Reglas de chunking por tipo

| Tipo de contenido | Unidad de fragmento | Tamaño objetivo |
| --- | --- | --- |
| Ticket de Odoo | Encabezado (título, cliente, tipo, etapa) + descripción; luego cada mensaje del hilo | 300 a 800 tokens |
| Tarjeta de Basecamp | Título + descripción + pasos; luego grupos de comentarios consecutivos | 300 a 800 tokens |
| Resolución | Mensaje o comentario de cierre, siempre como fragmento propio y marcado `tipo_contenido=resolucion` | sin partir |
| Página de wiki | Por sección (encabezados H2 o H3) | 400 a 1 000 tokens, 10 % de solapamiento |
| Adjuntos PDF o DOCX | Por sección o página, tras extraer texto | 500 a 1 000 tokens |
| Commit o PR | Título + descripción + lista de archivos tocados | sin partir |

A cada fragmento se le antepone un encabezado de contexto corto que no se muestra al usuario, por ejemplo: `Proyecto ACME Portal · Ticket HD-1234 · Incidente · Cerrado · 2026-10-03`. Esto mejora mucho la recuperación de fragmentos que, solos, dirían "ya quedó, era el certificado".

Antes de embeber se limpia el texto: firmas de correo, citas repetidas de respuestas anteriores, HTML, y se enmascaran secretos detectados (tokens, contraseñas, cadenas de conexión) con un escáner tipo gitleaks.

### Modelo de embeddings

Decisión para el MVP \[S11\]: `BAAI/bge-m3` local en el VPS. Es multilingüe, rinde bien en español, genera vectores de 1 024 dimensiones y corre en CPU con Ollama o Text Embeddings Inference usando entre 1.5 y 2.5 GB de RAM. Para el proyecto piloto (unos miles de fragmentos) la carga inicial toma minutos; para todos los proyectos (hasta unos 100 000 fragmentos) puede tomar varias horas con 4 núcleos, así que se corre de noche y por lotes. Si más adelante la latencia o la memoria no alcanzan, la alternativa es la API de embeddings de OpenAI, que ya se usará para generar respuestas.

El nombre y versión del modelo se guardan con cada vector, para poder migrar re-embebiendo por lotes sin mezclar espacios vectoriales.

### Índices y recuperación

1. **Vectorial:** pgvector con índice HNSW (coseno) sobre la columna de embedding.
2. **Léxico:** `tsvector` con configuración `spanish` más un índice trigram (`pg_trgm`) para códigos como `HD-1234`, nombres de servidores o mensajes de error exactos.
3. **Filtros previos** por permisos (`acl`), proyecto, fuente y fechas, aplicados en la misma consulta SQL.
4. **Fusión** de ambas listas con Reciprocal Rank Fusion (top 30).
5. **Reordenamiento:** en el MVP no se carga un reranker local, para no pasar de los 8 GB de RAM \[S6\]. Si la evaluación muestra que hace falta, se reordena con un modelo pequeño de OpenAI que califica los 30 candidatos y se queda con los 8 a 12 mejores.
6. **Expansión por grafo:** si un fragmento pertenece a un ticket, se agregan la resolución y la tarjeta ligada aunque no hayan salido en la búsqueda.

## Agente RAG con citas

El agente responde solo con lo que recupera, y cada afirmación lleva una cita a su fuente original (ticket, tarjeta, página o commit) con enlace. Si no encuentra evidencia, lo dice en lugar de inventar. Es un agente con herramientas, no una sola búsqueda: puede buscar, seguir ligas de trazabilidad y volver a buscar antes de contestar.

### Flujo de una pregunta

1. **Entender la pregunta:** un modelo pequeño y barato de OpenAI \[S7\] clasifica la intención (dato puntual, historial de un proyecto, "cómo se resolvió", quién es responsable) y extrae filtros: proyecto, cliente, fechas, códigos de ticket.
2. **Recuperar:** búsqueda híbrida con los filtros y los permisos del usuario, más expansión por grafo (sección anterior).
3. **Razonar con herramientas:** el modelo principal de OpenAI recibe los fragmentos y, por llamadas a funciones, puede usar `buscar`, `obtener_entidad` y `trazabilidad` hasta 4 o 5 veces si le falta contexto.
4. **Responder con citas:** cada fragmento se entrega con un id corto. El modelo responde con salida estructurada (esquema JSON) donde cada afirmación trae la lista de ids que la respaldan. El servidor convierte esos ids en enlaces a Odoo, Basecamp o la wiki.
5. **Verificar:** un paso final comprueba que cada id citado exista, que estuviera entre los fragmentos entregados y que la persona tenga permiso de verlo; si una afirmación queda sin cita, se marca como "sin evidencia" o se quita.

Los nombres exactos de los modelos de OpenAI se eligen al implementar y quedan en configuración, para cambiarlos sin tocar código.

### Reglas del prompt de sistema

- Responder en español, breve, con la conclusión primero.
- No afirmar nada que no esté en los fragmentos; separar "lo que dicen las fuentes" de "sugerencia".
- Indicar fecha y estado de la fuente (por ejemplo, "según el ticket HD-1234, cerrado el 3 de octubre"), porque el conocimiento envejece.
- Si las fuentes se contradicen, mostrar ambas con sus fechas.
- Nunca revelar secretos aunque aparezcan en un fragmento.

### Calidad y evaluación

- **Conjunto de prueba:** 30 preguntas reales sobre el proyecto piloto, con su respuesta y fuentes esperadas, armadas en la fase 0; se amplía a 50 a 100 al sumar proyectos.
- **Métricas:** recall@10 de la recuperación, porcentaje de respuestas con todas las citas válidas, y calificación manual (útil, parcial, incorrecta).
- **Retroalimentación:** botón de pulgar arriba o abajo y "esta fuente está mal" en la interfaz web; se registra la pregunta, los fragmentos usados y la respuesta.
- Correr la evaluación cada vez que cambie el chunking, el modelo de embeddings o el prompt.

### Interfaz

Además del MCP, una interfaz web mínima (propia, servida por kb-api, desde el MVP) para quien no use un cliente de IA. Ambas llaman al mismo servicio de RAG.

## Servidor MCP: herramientas y autenticación

El servidor MCP expone la base de conocimiento a Codex, a ChatGPT (con un plan que lo permita) u otros clientes compatibles con MCP por transporte HTTP (Streamable HTTP) en `https://kb.dariomorales.com.mx/mcp`, protegido con OAuth 2.1 según la especificación de autorización de MCP vigente (2026-07-28). En el MVP todas las herramientas son de solo lectura.

### Herramientas

| Herramienta | Qué hace | Parámetros principales |
| --- | --- | --- |
| `buscar` | Búsqueda híbrida con filtros; devuelve fragmentos con id, título, URL, fecha y fuente | `consulta`, `proyecto?`, `fuente?`, `desde?`, `hasta?`, `limite` |
| `preguntar` | Ejecuta el agente RAG completo y devuelve respuesta con citas | `pregunta`, `proyecto?` |
| `obtener_entidad` | Ficha completa de un ticket, tarjeta, requerimiento, incidente o proyecto | `tipo`, `id` o `codigo` |
| `trazabilidad` | Cadena de un requerimiento o ticket: tickets, tarjetas, soluciones, commits, incidentes | `tipo`, `id`, `profundidad` |
| `responsables` | Quién es responsable de qué en un proyecto, con vigencia | `proyecto`, `rol?` |
| `incidentes_similares` | Incidentes parecidos a una descripción, con su causa raíz y resolución | `descripcion`, `proyecto?` |
| `listar_proyectos` | Proyectos visibles para el usuario, con estado | `estado?` |
| `proponer_nota` (fase 3) | Crea un borrador en la wiki para revisión humana; nunca publica directo | `proyecto`, `titulo`, `contenido` |

También se exponen como **recursos** MCP las fichas de proyecto (`kb://proyecto/<codigo>`) y como **prompts** plantillas como "resumen de proyecto para onboarding" o "postmortem a partir de un incidente".

Diseño: `buscar` y `obtener_entidad` dejan que el modelo del cliente razone por su cuenta; `preguntar` es para clientes simples. Las respuestas se limitan en tamaño (por ejemplo 20 fragmentos o 25 000 caracteres) y paginan con cursor.

### Autenticación

La plataforma tiene su propio servidor de autorización \[S8\], dentro del servicio `kb-api`, en lugar de un producto aparte como Keycloak. Así se ahorra casi 1 GB de RAM en un VPS de 8 GB y no se depende de ningún proveedor externo de identidad.

- **Usuarios:** tabla propia en Postgres, alta solo por un administrador (sin registro abierto), contraseñas con Argon2id, segundo factor TOTP obligatorio, bloqueo temporal tras 5 intentos fallidos y restablecimiento por enlace de un solo uso enviado con Resend.
- **OAuth 2.1:** flujo de código de autorización con PKCE (S256), publicación de metadatos en `/.well-known/oauth-authorization-server`, registro de clientes por Client ID Metadata Documents y, por compatibilidad con clientes que aún lo usan, registro dinámico (RFC 7591) limitado a URLs de redirección de clientes conocidos.
- **Tokens:** JWT firmados (ES256) de 15 minutos con audiencia igual a la URI del MCP (RFC 8707), y refresh tokens rotativos de 30 días que se pueden revocar desde la administración.
- **El servidor MCP como servidor de recursos:** publica Protected Resource Metadata (RFC 9728) en `/.well-known/oauth-protected-resource`, responde 401 con `WWW-Authenticate` apuntando a esos metadatos y rechaza tokens con otra audiencia.
- **Scopes:** `kb:read` (buscar y leer), `kb:trace` (trazabilidad), `kb:write` (proponer notas, fase 3). Si falta un scope, 403 con `insufficient_scope`.
- **Identidad hacia abajo:** el token trae el usuario; el servidor resuelve sus roles y aplica la ACL a cada consulta. El MCP nunca reenvía el token del usuario a Odoo ni a Basecamp: la ingesta usa sus propias credenciales técnicas.
- **Tokens personales** para scripts y pruebas locales, con vencimiento y revocables.
- **Librerías:** no se escribe criptografía a mano. Se usa Authlib (o el soporte de autorización del SDK de MCP) para OAuth, `argon2-cffi` para contraseñas y `pyotp` para TOTP, y se prueba el flujo completo con los clientes reales (Codex y, si aplica, ChatGPT) antes de abrirlo.

### Implementación

Python con el SDK oficial de MCP (FastMCP) o TypeScript con el SDK oficial. Recomiendo Python porque comparte código con la ingesta y el RAG. Se registra cada llamada (usuario, herramienta, parámetros, ids devueltos, latencia) para auditoría.

## Seguridad y permisos

La regla base: nadie puede ver por la IA algo que no podría ver en la fuente original. Los permisos se aplican en la base de datos al recuperar, no en el prompt, para que un modelo nunca reciba fragmentos que el usuario no debe ver.

### Modelo de permisos

- **Por proyecto:** cada fragmento hereda la ACL del proyecto. Los miembros de un proyecto en Basecamp forman el grupo de ese proyecto; se sincroniza en cada ingesta.
- **Por tipo de contenido:** las notas internas de Odoo y los comentarios marcados como privados solo los ven roles internos (no clientes ni externos).
- **Roles:** `lector` (su proyecto), `tecnico` (sus proyectos + notas internas), `lider` (todos los proyectos de su área), `admin` (todo, más administración). Los roles se asignan en la administración de usuarios de la plataforma \[S8\].
- **Aplicación:** Row Level Security de Postgres sobre la tabla de fragmentos con el usuario de la sesión, como segunda barrera además del filtro en la consulta.

### Datos sensibles

- Detección y enmascarado de secretos antes de indexar (tokens, contraseñas, llaves privadas, cadenas de conexión), con lista de exclusiones revisable.
- Datos personales de clientes finales: indexar solo lo necesario; correos y teléfonos se enmascaran salvo en la ficha de contacto.
- Envío a OpenAI \[S7\]: solo viajan los fragmentos recuperados para cada pregunta, nunca la base completa (los embeddings se generan en el VPS). Usar la API de OpenAI y no cuentas personales de ChatGPT, revisar los términos de retención de datos de la API, fijar límites de gasto, y confirmar que ningún contrato con clientes prohíba enviar su información a un proveedor externo.

### Inyección de instrucciones

Tickets y comentarios los escriben clientes, así que pueden contener texto que intente dar órdenes al modelo. Mitigaciones: el contenido recuperado va delimitado como datos, el MVP no tiene herramientas de escritura, y `proponer_nota` siempre pasa por revisión humana.

### Infraestructura

- Solo los puertos 22 (con llave, sin contraseña), 80 y 443 abiertos; todo lo demás en la red interna de Docker. SSH idealmente solo por VPN (WireGuard o Tailscale).
- TLS con Let's Encrypt en el proxy; HSTS.
- Secretos (API keys de Odoo y Basecamp, llave del LLM) en archivos de Docker secrets o un `.env` con permisos 600, nunca en el repositorio.
- Actualizaciones automáticas de seguridad del sistema, fail2ban y firewall (ufw).
- Registro de auditoría: quién preguntó qué y qué fuentes se le mostraron, retenido 12 meses.
- Respaldos cifrados diarios fuera del VPS (sección de despliegue).

## Despliegue en VPS con Docker

Todo corre con Docker Compose en el VPS de Contabo ya contratado: Cloud VPS 10 NVMe con 4 núcleos, 8 GB de RAM y 75 GB de disco \[S6\]. Alcanza para el MVP y para todos los proyectos si se cuida la memoria: por eso no hay Keycloak (la autenticación vive en `kb-api`) ni reranker local, Outline entra hasta la fase 3, y el chat web del MVP es una interfaz ligera dentro de kb-api, sin servicio aparte.

**Presupuesto de memoria estimado:**

| Componente | RAM (GB) | Fase |
| --- | --- | --- |
| Sistema, Docker, Caddy y Redis | 1.0 | MVP |
| Postgres con pgvector (`shared_buffers` de 1 GB) | 1.5 | MVP |
| Embeddings `bge-m3` en CPU | 2.0 | MVP |
| `kb-api`, `mcp` e `ingest-worker` (Python) | 1.5 | MVP |
| Outline | 1.0 | Fase 3 |
| **Total** | **7.0** |  |

Se configura 4 GB de swap como colchón y una alerta si la RAM pasa de 85 %. Si con todos los proyectos no alcanza, el primer paso es mover los embeddings a la API de OpenAI (libera 2 GB) y el segundo, subir de plan en Contabo. En disco, imágenes, modelo y base ocupan menos de 25 GB; los respaldos se guardan fuera del VPS.

### Servicios

| Servicio | Imagen o base | Función | Fase |
| --- | --- | --- | --- |
| `proxy` | Caddy | TLS automático y enrutamiento; único expuesto (80 y 443) | MVP |
| `postgres` | Postgres 17 + pgvector | Datos, vectores, texto completo, usuarios | MVP |
| `redis` | Redis o Valkey | Cola de trabajos y caché | MVP |
| `embeddings` | Ollama o Text Embeddings Inference | `bge-m3` local \[S11\] | MVP |
| `ingest-worker` | Python propio | Conectores de Odoo y Basecamp; chunking y embeddings | MVP |
| `scheduler` | Python propio (APScheduler) | Ingestas cada 15 min y reconciliación diaria | MVP |
| `kb-api` | Python propio (FastAPI) | Servicio RAG, trazabilidad, autenticación propia y OAuth 2.1 | MVP |
| `mcp` | Python propio (SDK de MCP) | Servidor MCP en `kb.dariomorales.com.mx/mcp` | MVP |
| `wiki` | Outline | Wiki curada en `wiki.dariomorales.com.mx`, con login contra `kb-api` | Fase 3 |
| `web` | Propia, dentro de kb-api | Chat para quien no use un cliente MCP | MVP |
| `monitoring` | Uptime Kuma | Salud y alertas | Fase 4 |

### Repositorio y entrega

- Un repositorio `sl-knowledge-base` con `docker-compose.yml`, servicios propios en `services/`, migraciones de base con Alembic y un `Makefile` para tareas comunes.
- CI que corre pruebas y la evaluación de RAG, construye imágenes y las publica en un registro (GHCR o el de Gitea).
- Despliegue por `git pull` + `docker compose pull && docker compose up -d` desde el VPS, o con un runner propio. Ambiente de pruebas en el mismo VPS con otro proyecto de Compose si alcanza la memoria.

### Respaldos y operación

En el ambiente actual de staging no se implementan respaldos externos. Todo lo de esta sección es obligatorio antes de pasar a producción.

- `pg_dump` diario cifrado (restic o borg) a almacenamiento externo (S3 compatible), retención de 7 diarios, 4 semanales y 6 mensuales.
- Prueba de restauración mensual en una máquina aparte.
- Los vectores se pueden regenerar desde el texto, pero respaldarlos evita horas de re-embebido.
- Alertas: ingesta sin éxito en 2 horas, disco por encima de 80 %, errores 5xx en el MCP, certificado por vencer.

### Dominio

El dominio raíz es dariomorales.com.mx \[S12\] y el ambiente actual es de staging. Subdominios sugeridos: `kb.` para la API, el MCP y el inicio de sesión, `chat.` para el chat web desde el MVP, y en la fase 3 `wiki.`. El MCP debe ser accesible desde internet para que ChatGPT lo alcance desde la nube; SSH queda solo por llave y, de preferencia, por VPN.

## Fases y estimación

Con una sola persona que usa asistentes de IA en todo el ciclo y un MVP limitado al proyecto piloto \[S10\], el MVP queda listo en unas 4 semanas y media y el plan completo en unas 8. La autenticación propia \[S8\] es la pieza que más tiempo suma: unos 4 a 5 días para usuarios, 2FA, OAuth 2.1 y pruebas con Codex. La IA acorta sobre todo el código (conectores, esquema, servidor MCP, Docker y pruebas), pero no tanto lo que depende de otras personas o de criterio: accesos a las APIs, revisar los datos del piloto, armar las preguntas de evaluación y revisar seguridad, así que esas tareas conservan su tiempo.

```mermaid
flowchart TB
  F0["Fase 0 · Preparación (días 1 y 2)<br/>accesos a Odoo, Basecamp y OpenAI; 30 preguntas del piloto"]
  P1{{"Puerta: APIs accesibles con usuarios técnicos"}}
  F1["Fase 1 · Cimientos (semanas 1 y 2)<br/>Compose, Postgres, bge-m3, esquema, conector de Odoo, autenticación propia"]
  F2["Fase 2 · MVP piloto (semanas 3 a 4 y media)<br/>Basecamp, ligas, búsqueda híbrida, RAG con citas, MCP, chat web"]
  P2{{"Puerta: 80 % de respuestas útiles con citas válidas"}}
  F3["Fase 3 · Ampliación (semanas 5 a 7)<br/>todos los proyectos, permisos, wiki, trazabilidad, Git"]
  F4["Fase 4 · Operación (semana 8 y continuo)<br/>borradores con revisión, métricas, restauraciones, auditoría"]
  F0 --> P1 --> F1 --> F2 --> P2 --> F3 --> F4
```

El chat web entra en el MVP como interfaz propia y ligera dentro de kb-api, lo que suma unos 2 a 3 días a esa fase y los quita de la fase 3. La wiki Outline, la ingesta de Git y los webhooks entran hasta la fase 3. Las semanas incluyen un margen de 20 % para imprevistos y suponen lo confirmado en la tabla de supuestos. No incluyen el tiempo del equipo para documentar resoluciones ni curar fichas, de 1 a 2 horas por proyecto al sumarlo.

Costos mensuales: el VPS de Contabo ya está contratado; respaldos externos, menos de 5 USD; la API de OpenAI según uso, del orden de decenas de dólares al mes para un equipo de 10 a 30 personas (estimación sin verificar con precios actuales).

## Riesgos y próximos pasos

El mayor riesgo no es técnico: si tickets y tarjetas no están ligados y las resoluciones no se escriben, el RAG solo podrá devolver conversaciones sueltas. Por eso los primeros pasos son de proceso y de acceso, antes de escribir código.

| Riesgo | Impacto | Mitigación |
| --- | --- | --- |
| Fallas en la autenticación propia \[S8\] | Acceso indebido a datos de clientes | Librerías probadas, 2FA obligatorio, tokens cortos con audiencia, pruebas automáticas del flujo y revisión de seguridad antes de abrir al equipo |
| Memoria del VPS de 8 GB \[S6\] | Servicios lentos o reiniciados | Presupuesto de memoria, swap de 4 GB, alerta a 85 %; embeddings a OpenAI o subir de plan si no alcanza |
| Resoluciones no documentadas | Respuestas pobres a "cómo se resolvió" | Campo o comentario de cierre obligatorio en Asistencia; plantilla de postmortem en la wiki |
| Odoo Online sin plan Custom \[S2\] | Bloquea la ingesta de tickets | Resuelto: la API JSON-2 respondió en una prueba real. Usar un usuario técnico propio para no depender de claves personales |
| Datos de clientes enviados a OpenAI \[S7\] | Incumplimiento de contratos | Solo viajan fragmentos por pregunta; revisar contratos y términos de retención de la API |
| Fuga de permisos por la IA | Exposición de datos entre clientes | ACL en SQL + Row Level Security + pruebas automáticas de permisos |
| Inyección de instrucciones en tickets | Respuestas manipuladas | Solo lectura en el MVP; contenido delimitado como datos; revisión humana para escritura |
| Cambios en APIs (límites de Basecamp, versiones de Odoo) | Ingesta caída | Conectores aislados tras interfaz; alertas de ingesta |
| Conocimiento desactualizado | Respuestas obsoletas | Fecha y estado en cada cita; revisión trimestral de fichas de proyecto |

### Próximos pasos (antes de la fase 1)

- [x] Confirmar el sistema de tickets, su versión y el módulo (Odoo 19, Asistencia).
- [x] Confirmar la convención que liga ticket y tarjeta.
- [x] Decidir el LLM (OpenAI), los embeddings (locales) y la autenticación (propia).
- [x] Contratar el VPS y elegir el dominio y el proyecto piloto.
- [ ] Crear el usuario técnico y su API key, y leer 5 tickets del piloto con \`POST /json/2/helpdesk.ticket/search\_read\`. La llamada ya funcionó con una clave personal; falta repetirla con el usuario técnico para validar sus permisos. Ubicar el flujo de n8n o Make que hoy crea tarjetas y notas \[bc-reply\], para reutilizar sus reglas de formato. Activar el segundo factor en las cuentas de Odoo que tienen claves API y valorar mover n8n y Make a un usuario técnico.
- [ ] Registrar la app OAuth de Basecamp y autorizarla con una cuenta técnica invitada al proyecto piloto.
- [ ] Crear la cuenta de la API de OpenAI con límite de gasto.
- [ ] Antes de la fase 3: adoptar la convención de ramas, plantilla de PR y commits con referencia al ticket \[S5\].
- [ ] Revisar 10 tickets y 10 tarjetas del piloto para validar la liga y la calidad de las resoluciones.
- [ ] Juntar 30 preguntas reales sobre el proyecto piloto, con su respuesta esperada.

## Fuentes

- [Especificación de autorización de MCP, versión 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)
- [Documentación de la API de Basecamp (bc3-api)](https://www.github.com/basecamp/bc3-api)
- [API externa de Odoo 20: JSON-2 y desuso de XML-RPC (Cybrosys)](https://www.cybrosys.com/blog/how-to-use-the-odoo-20-external-api-with-json-2-xml-rpc-deprecation-and-api-keys)
