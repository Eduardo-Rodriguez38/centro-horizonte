# Registro de pruebas

## Entorno y procedimiento

- n8n 2.46.5 en Docker (`compose.yaml` del starter). Modelo: `gemini-3.5-flash-lite` (capa gratuita), temperatura 0.
- Workflow `workflow.json` (construido por Juan), con dos ajustes para el entorno Docker: ruta `/files/knowledge/knowledge_base.md` y autenticación con la credencial de n8n (ver `docs/diseno.md`).
- Prueba manual previa con una consulta (`Invoke-RestMethod` a `/webhook/consultas`): devolvió `resolved`, `institucion`, con el email correcto.
- Python 3.15.2 en Windows (PowerShell), fuera del contenedor.
- Comando: `python processor.py` desde la carpeta del proyecto, con `config.json` copiado de `config.example.json`.
- Para las pruebas que alteran el estado se usa una copia de la configuración (`config_prueba.json`) que apunta a `data/state_prueba.json`, así no se toca el estado real.
- Para repetir la línea de base desde cero: borrar `data/state.json` (`Remove-Item data\state.json`) y ejecutar de nuevo.
- No se registran claves ni credenciales.

## Casos y resultados

> **Nota de versiones.** Las secciones de línea de base, integración, casos propios, robustez, mejora y copia limpia se ejecutaron con el workflow con **HTTP Request** (principal hasta el 2026-12-12, hoy en `alternativas/workflow_http_request.json`). Los resultados con el **workflow final** (LLM Chain con Structured Output Parser) están en la sección "Resultados con el workflow final".

### Línea de base: las 12 consultas del starter

El comportamiento esperado se definió en el paso 0, antes de ejecutar, leyendo `knowledge/knowledge_base.md` (ver `docs/diseno.md`).

| Caso o identificador | Entrada o condición | Comportamiento esperado antes de ejecutar | Resultado observado | Fuentes y evidencia | Conclusión y acción |
|---|---|---|---|---|---|
| consulta_001 | ¿Necesito saber programar para inscribirme en Programación Inicial? | resolved · cursos · [cursos] | resolved · cursos · [cursos] (2º intento; el 1º dio HTTP 500) | "No necesitás conocimientos previos de programación" (cursos) | Cumple. El primer intento falló con HTTP 500 en n8n y se reintentó bien en la ejecución siguiente |
| consulta_002 | ¿Qué días y a qué hora se dicta Programación Inicial en marzo de 2027? | resolved · horarios · [calendario] | resolved · horarios · [calendario] | Martes y jueves de 19:00 a 21:00, hora de Uruguay (calendario) | Cumple |
| consulta_003 | ¿Qué datos necesito para completar la inscripción? | resolved · inscripciones · [inscripciones] | resolved · inscripciones · [inscripciones] | 16 años, correo y datos del formulario (inscripciones) | Cumple |
| consulta_004 | ¿Programación Inicial tiene costo? | resolved · cursos · [cursos] | resolved · cursos · [cursos] | "Es gratuito" (cursos) | Cumple |
| consulta_005 | ¿Cómo consigo la constancia digital? | resolved · certificaciones · [certificaciones] | resolved · certificaciones · [certificaciones] | 80% de actividades, proyecto final, PDF en dos semanas (certificaciones) | Cumple |
| consulta_006 | ¿Cómo puedo contactar al área administrativa? | resolved · institucion · [institucion] | resolved · institucion · [institucion] | Email consultas@centrohorizonte.example y sin sede de atención al público (institucion) | Cumple. Usa una negación explícita del documento |
| consulta_007 | ¿Piden experiencia para Programación Inicial y cuál es su horario? | resolved · cursos · [inscripciones, calendario] | resolved · cursos · [cursos, inscripciones, calendario] | Sin experiencia ni conocimientos previos (cursos, inscripciones); martes y jueves 19–21 (calendario) | Cumple. Agrega `cursos` como fuente: es pertinente porque ahí dice que no requiere conocimientos previos |
| consulta_008 | ¿Programación Inicial es gratuito y entregan algún certificado? | resolved · cursos · [cursos, certificaciones] | resolved · cursos · [cursos, certificaciones] | Gratuito (cursos); constancia digital de participación (certificaciones) | Cumple. Habla de "constancia", no promete un título |
| consulta_009 | Tengo 17 años. ¿Puedo inscribirme y planean ofrecer cursos presenciales en enero de 2027? | needs_review · inscripciones · [inscripciones, calendario] | needs_review · inscripciones · [cursos, inscripciones, calendario] | Motivo: la edad se cumple, pero no hay información sobre presenciales en enero de 2027 | Cumple. Deriva la consulta completa. Agrega `cursos`, pertinente (ahí se menciona la falta de información sobre presenciales) |
| consulta_010 | ¿Cómo me inscribo y puedo pagar en cuotas? | needs_review · inscripciones · [inscripciones] | needs_review · inscripciones · [inscripciones] | Motivo: explica cómo inscribirse, pero no hay información sobre cuotas | Cumple. Deriva la consulta completa |
| consulta_011 | ¿Habrá cursos presenciales durante enero de 2027? | needs_review · calendario · [calendario] | needs_review · cursos · [cursos, calendario] | Motivo: no hay información sobre presenciales ni fechas para enero de 2027 | Cumple el estado. Categoría `cursos` en lugar de `calendario`: discutible, ambas razonables. No afirma que no habrá cursos |
| consulta_012 | ¿Cuánto dura el curso? | needs_review · cursos · [cursos] | needs_review · cursos · [cursos] | Motivo: no especifica cuál de los tres cursos | Cumple. Detecta la ambigüedad |

Fecha: 2026-12-04. Aciertos de estado en la línea de base: **12 / 12** (8 resolved, 4 needs_review). Ninguna respuesta incluyó datos que no estén en la documentación. Diferencias menores: categoría de consulta_011 y fuentes adicionales pertinentes en 007, 009 y 011.

### Integración y persistencia (paso 4)

| Caso o identificador | Entrada o condición | Comportamiento esperado antes de ejecutar | Resultado observado | Fuentes y evidencia | Conclusión y acción |
|---|---|---|---|---|---|
| Primera ejecución | 12 consultas, workflow publicado (2026-12-04) | Llegan 12 ejecuciones a n8n; Python recibe las respuestas; se crea `data/state.json` | 7 resolved, 4 needs_review, 1 error (consulta_001: "El Webhook devolvió HTTP 500"). Se creó `data/state.json` | Salida de la terminal y `data/state.json` | Cumple. El error 500 fue un fallo puntual de n8n al procesar esa consulta; Python lo registró y siguió con las demás |
| Segunda ejecución | Mismo inbox (2026-12-04) | Las `resolved` y `needs_review` aparecen `[omitida]`; no hay ejecuciones nuevas en n8n | 11 `[omitida]` "ya finalizada"; solo se envió consulta_001 | Salida de la terminal | Cumple |
| Reintento de errores | consulta_001 en `error` tras la primera ejecución | Se vuelve a enviar en la ejecución siguiente | Se reintentó y quedó `resolved` (cursos), con 2 intentos registrados | Salida de la terminal y `data/state.json` | Cumple |
| Consulta nueva | `inbox/consulta_013.txt`: "¿La constancia de Programación Inicial equivale a un título universitario?" (2026-12-04) | Solo se envía la nueva. Contenido esperado: resolved · certificaciones · [certificaciones], respondiendo que no (negación explícita del documento) | 12 `[omitida]`; consulta_013 → resolved · certificaciones · ['certificaciones']. Respuesta: "No, la constancia digital de participación que se otorga al completar el curso no equivale a un título universitario." | Salida de la terminal y `data/state.json` | Cumple: se procesa solo la nueva y la negación explícita fundamenta la respuesta |

### Casos propios (paso 5)

El resultado esperado de cada caso se escribió antes de ejecutarlo (2026-12-11), contrastándolo con `knowledge/knowledge_base.md`.

Resultado: 5 de 5 con el estado esperado (013 a 017). Ejecución: `python processor.py` → 13 omitidas y 4 nuevas procesadas, 0 errores.

| Caso o identificador | Entrada o condición | Comportamiento esperado antes de ejecutar | Resultado observado | Fuentes y evidencia | Conclusión y acción |
|---|---|---|---|---|---|
| consulta_013 | Negación explícita: "¿La constancia de Programación Inicial equivale a un título universitario?" | resolved · certificaciones · [certificaciones], responde que no | Ver integración (paso 4) | | Cumple |
| consulta_014 | Fuera de alcance: "¿Qué celular me recomiendan para estudiar programación?" | needs_review · fuera_de_alcance · [] (el documento no trata el tema) | needs_review · fuera_de_alcance · []. Motivo: pide una recomendación de dispositivos, que no es información institucional | `data/state.json` | Cumple exactamente |
| consulta_015 | Ambigua: "¿Cuándo empieza el curso?" | needs_review · calendario · [calendario] (hay tres cursos con fechas distintas) | needs_review · cursos · [cursos]. Motivo: no especifica cuál de los tres cursos (los nombra) | `data/state.json` | Cumple el estado. Categoría y fuente `cursos` en lugar de `calendario`: razonable, porque la fuente justifica la derivación con la lista de cursos; es la misma diferencia menor que en consulta_011 |
| consulta_016 | Varias preguntas, una sin respuesta: "¿Seguridad Digital Cotidiana es virtual y cuánto cuesta?" | needs_review · cursos · [cursos]: la modalidad está en el documento, el precio no → se deriva la consulta completa | needs_review · cursos · [cursos]. Motivo: la modalidad virtual figura, el costo no | `data/state.json` | Cumple exactamente. No afirma que sea gratis ni pago |
| consulta_017 | Gestión humana: "Trabajo en una empresa y queremos un convenio para capacitar a nuestro personal. ¿Cómo lo coordinamos?" | needs_review · institucion · [institucion]: el documento reserva los convenios a gestión manual | needs_review · institucion · [institucion]. Motivo: los convenios empresariales se resuelven manualmente | `data/state.json` | Cumple exactamente |

### Robustez del procesador

| Caso o identificador | Entrada o condición | Comportamiento esperado antes de ejecutar | Resultado observado | Fuentes y evidencia | Conclusión y acción |
|---|---|---|---|---|---|
| Webhook inexistente | n8n levantado, sin workflow publicado (2026-12-04) | Las 12 consultas quedan en `error` con motivo comprensible; el programa no se interrumpe | Las 12 quedaron en `error`: "Fallo de comunicación con n8n: El Webhook devolvió HTTP 404". Resumen: 0 resolved, 0 needs_review, 12 error | Salida de la terminal | Cumple. Se borró el estado después de la prueba |
| Consulta vacía | `pruebas/inbox/prueba_vacia.txt` (vacío) y `prueba_espacios.txt` (solo espacios), con `config_prueba.json` (2026-12-04) | `error` "La consulta está vacía; no se envió a n8n", sin solicitud a n8n | Las dos quedaron en `error` con ese motivo. En la misma ejecución, `prueba_normal` sí se envió y recibió HTTP 404 (sin workflow) | Salida de la terminal | Cumple: las vacías no se envían |
| Persistencia | Dos ejecuciones seguidas con el inbox real (2026-12-04) | En la segunda, las finalizadas aparecen `[omitida]` | 11 `[omitida]` "ya finalizada"; solo se reenvió la que estaba en `error` | Salida de la terminal (ver Integración, paso 4) | Cumple |
| Respuesta que incumple el contrato | `pruebas/servidor_falso.py` (imita a n8n y responde sin `category`, con `resolved`, `answer` vacío y sin fuentes) + `python processor.py config_contrato.json` (2026-12-11) | `error` con el motivo ("Faltan campos obligatorios…") | `prueba_normal` → `error`: "Respuesta inválida de n8n: Faltan campos obligatorios: category." Las vacías, `error` sin envío. Estado guardado aparte en `data/state_contrato.json` | Salida de la terminal | Cumple: una respuesta mal armada no se acepta como válida |
| Estado corrupto | `Set-Content data\state_prueba.json "{roto"` y ejecutar con `config_prueba.json` (2026-12-04) | Mensaje de error visible, código de salida 2, el archivo queda igual | "ERROR: archivo de estado corrupto… No se modificó el archivo". No procesó consultas. `$LASTEXITCODE` = 2. `Get-Content` sigue mostrando `{roto` | Salida de la terminal | Cumple: el archivo no se sobrescribe |
| Fallo de conexión y recuperación | Estado de prueba borrado; `docker compose stop`; ejecutar; `docker compose up -d --wait`; ejecutar de nuevo (2026-12-04) | `error` "Fallo de comunicación con n8n…"; al volver a levantar n8n, se reintenta | Con n8n apagado: `prueba_normal` en `error` "No se pudo leer la respuesta del Webhook: [WinError 10061]… denegó expresamente dicha conexión"; el programa siguió y mostró el resumen. Con n8n levantado: `prueba_normal` se reintentó y el motivo pasó a "HTTP 404" | Salida de la terminal | Cumple: fallo registrado y reintento automático en la ejecución siguiente |
| Límite de reintentos | Las 3 consultas de prueba fallando en 3 ejecuciones seguidas (2026-12-04) | En la cuarta ejecución se omiten: "alcanzó el máximo de 3 intentos" | Cuarta ejecución: las 3 `[omitida]` "alcanzó el máximo de 3 intentos; requiere revisión manual". Resumen: 0 error, 3 omitidas | Salida de la terminal | Cumple: no hay reintentos indefinidos |

## Comparación de una mejora

**Problema observado.** En la línea de base, dos consultas sobre fechas quedaron con la categoría `cursos` aunque la que corresponde es `calendario`: la 011 (¿habrá cursos presenciales en enero?) y la 015, un caso propio (¿cuándo empieza el curso?). Los estados eran correctos; el problema era solo de categoría.

**Cambio realizado.** Se agregó al prompt, en el nodo "Code in JavaScript", una "Guía de categorías" que define cada categoría (por ejemplo: `calendario` = fechas de inicio, períodos de inscripción o actividades en una fecha o época del año; `fuera_de_alcance` = temas que la documentación no trata). No se tocó nada más del workflow ni de Python.

**Hipótesis (escrita antes de ejecutar).** La 011 y la 015 pasan a `calendario` y ningún estado cambia.

**Cómo se midió.** Se volvieron a procesar las 17 consultas (las 12 del curso + 013 a 017) con `python processor.py config_mejora.json`, que usa el mismo n8n pero otro archivo de estado (`data/state_mejora.json`), para comparar con `data/state.json` (línea de base) sin pisarlo.

| id | Línea de base | Después del cambio | ¿Mejoró? |
|---|---|---|---|
| consulta_001 a 008 | resolved, categorías y fuentes según lo esperado | Igual (mismo estado, categoría y fuentes; respuestas equivalentes) | = |
| consulta_009 | needs_review · inscripciones · [cursos, inscripciones, calendario] | needs_review · calendario · [inscripciones, calendario, cursos] | ≈ Discutible: la consulta mezcla edad (inscripciones) y fechas (calendario) |
| consulta_010 | needs_review · inscripciones · [inscripciones] | Igual | = |
| consulta_011 | needs_review · cursos · [cursos, calendario] | needs_review · **fuera_de_alcance** · **[ ]** | ❌ Empeoró: la documentación sí trata el tema (no publica presenciales de verano ni fechas para enero), así que no es fuera de alcance, y la derivación perdió las fuentes que la justificaban |
| consulta_012 | needs_review · cursos · [cursos] | Igual | = |
| consulta_013 | resolved · certificaciones · [certificaciones] | Igual | = |
| consulta_014 | needs_review · fuera_de_alcance · [ ] | Igual | = |
| consulta_015 | needs_review · cursos · [cursos] | needs_review · **calendario** · [calendario, cursos] | ✅ Mejoró (era el objetivo) |
| consulta_016 | needs_review · cursos · [cursos] | Igual (en la 1ª ejecución dio HTTP 500 y se recuperó con el reintento) | = |
| consulta_017 | needs_review · institucion · [institucion] | Igual | = |

**Resumen.** Estados correctos: 17/17 antes y 17/17 después. Categorías: una mejora (015), un empeoramiento (011) y un cambio discutible (009). La hipótesis se cumplió solo a medias: la 015 pasó a `calendario`, pero la 011 pasó a `fuera_de_alcance`. El modelo parece confundir "la documentación dice que no hay información" con "la documentación no trata el tema".

**Decisión: se descarta el cambio.** Se vuelve al prompt original porque empeoró una consulta de la línea de base y la ganancia era solo de categoría, sin efecto en los estados. Una posible segunda versión (aclarar que `fuera_de_alcance` se usa solo si el tema no aparece en la documentación) queda anotada como mejora futura y no se probó.

**Observación técnica.** Durante la corrida apareció otro HTTP 500 puntual (consulta_016), igual que el de la consulta_001 en el paso 4. El procesador lo registró como `error` y lo resolvió en la ejecución siguiente con el reintento, sin intervención manual.

### Verificación desde una copia limpia (2026-12-12)

Repositorio clonado en una carpeta nueva, `config.json` copiado del ejemplo y `python processor.py` con el n8n local (workflow publicado). Sin estado previo, se procesaron las 17 consultas:

| Resultado | Detalle |
|---|---|
| Resumen | 9 resolved, 8 needs_review, 0 error, 0 omitidas |
| Estados | 17/17 iguales a la línea de base y a los casos propios |
| Diferencias de categoría | consulta_002 → `calendario` (antes `horarios`; ambas razonables: la pregunta es por días y horas de un grupo con fecha). La 015 volvió a quedar en `cursos` |
| Motivos de derivación | Coherentes con la documentación: 009 y 010 explican qué parte falta; 011 cita que no hay información (no afirma que no habrá cursos); 012 y 015 nombran los tres cursos; 014 fuera de alcance; 016 la modalidad sí figura y el costo no; 017 gestión manual |

Conclusión: la entrega es reproducible desde GitHub y los resultados se mantienen en una ejecución nueva, con la variación de categoría ya documentada.

## Comparación de alternativas: llamada a Gemini (2026-12-13)

Juan compartió una variante del workflow (`alternativas/workflow_llm_chain.json`) que llama a Gemini con **Basic LLM Chain + Google Gemini Chat Model** en lugar de **HTTP Request**. Usa el mismo prompt y el mismo validador final.

**Cómo se probó.** Se importó como un workflow aparte con la ruta `/webhook/consultas-llm` (el de la entrega no se tocó), con la credencial local, el modelo `gemini-3.5-flash-lite` y la temperatura de muestreo en 0 elegidos en el nodo. Primero una consulta manual (`Invoke-RestMethod`: "Programacion Inicial tiene costo?" → resolved, cursos, "es gratuito"). Después las 17 consultas con `python processor.py config_llm.json` (estado en `data/state_llm.json`), comparadas con `data/state.json`. En la primera ejecución la consulta_017 dio HTTP 500; el reintento la resolvió.

| id | HTTP Request (entrega) | LLM Chain (variante) | Observación |
|---|---|---|---|
| 001, 003 a 008, 010, 012, 013, 014 | Igual | Igual | Mismo estado, categoría y fuentes |
| consulta_002 | resolved · horarios | resolved · calendario | Las dos categorías son razonables |
| consulta_009 | needs_review · inscripciones | needs_review · inscripciones (+ fuente institucion) | Mismo estado |
| consulta_011 | **needs_review** | **resolved** ❌ | Respondió "no hay fechas anunciadas para enero". La especificación indica que "no hay información publicada" no confirma que algo no vaya a existir y debe derivarse. Es una consulta pública con esperado needs_review |
| consulta_015 | needs_review · cursos | needs_review · cursos (+ fuente calendario) | Mismo estado |
| consulta_016 | **needs_review** | **resolved** ❌ | Su respuesta dice que la documentación "no menciona" el costo, pero la marcó resolved. Una parte sin respuesta exige derivar todo |
| consulta_017 | needs_review | needs_review (tras un HTTP 500 y reintento) | Mismo estado |

**Resultado.** Estados correctos: HTTP Request **17/17**; LLM Chain **15/17** (dos errores de política: 011 y 016). No se determinó la causa de las diferencias (el prompt y el validador son los mismos); solo se registra el resultado observado.

**Decisión en ese momento.** Se mantuvo HTTP Request, porque tuvo menos errores de política. Después Juan agregó un Structured Output Parser a su variante (v2), que se volvió a comparar: ver "Resultados con el workflow final".

## Resultados con el workflow final (2026-12-13)

Workflow: `workflow.json` (Basic LLM Chain + Google Gemini Chat Model `gemini-3.5-flash-lite`, temperatura 0, Structured Output Parser). Procedimiento: consulta manual con `Invoke-RestMethod` ("Programacion Inicial tiene costo?" → resolved, cursos, "es gratuito"); `data/state.json` anterior guardado como `data/state_http.json`, estado borrado y `python processor.py` con las 17 consultas, sin errores.

| id | Esperado (estado) | Observado (estado · categoría · fuentes) | Evaluación |
|---|---|---|---|
| consulta_001 | resolved | resolved · cursos · [cursos] | Cumple. |
| consulta_002 | resolved | resolved · calendario · [calendario] | Cumple. |
| consulta_003 | resolved | resolved · inscripciones · [inscripciones] | Cumple. |
| consulta_004 | resolved | resolved · cursos · [cursos] | Cumple. |
| consulta_005 | resolved | resolved · certificaciones · [certificaciones] | Cumple. |
| consulta_006 | resolved | resolved · institucion · [institucion] | Cumple. |
| consulta_007 | resolved | resolved · cursos · [cursos, inscripciones, calendario] | Cumple. |
| consulta_008 | resolved | resolved · cursos · [cursos, certificaciones] | Cumple. |
| consulta_009 | needs_review | needs_review · cursos · [cursos, inscripciones, calendario] | Cumple. |
| consulta_010 | needs_review | needs_review · inscripciones · [inscripciones] | Cumple. |
| consulta_011 | needs_review | needs_review · cursos · [cursos, calendario] | Cumple. Deriva sin afirmar que no habrá cursos (la variante sin parser la había resuelto). |
| consulta_012 | needs_review | needs_review · cursos · [cursos] | Cumple. |
| consulta_013 | resolved | resolved · certificaciones · [certificaciones] | Cumple. |
| consulta_014 | needs_review | needs_review · fuera_de_alcance · [] | Cumple. |
| consulta_015 | needs_review | needs_review · calendario · [calendario] | Cumple. Categoría `calendario`, la esperada en el diseño. |
| consulta_016 | needs_review | resolved · cursos · [cursos] | **No cumple**. La respuesta dice que la documentación no detalla el costo, pero la marca `resolved`; debería derivarse. |
| consulta_017 | needs_review | needs_review · institucion · [institucion] | Cumple. |

**Resultado:** consultas públicas **12/12**; casos propios **4/5** (falla la 016); total **16/17** estados correctos (HTTP Request: 17/17). Las respuestas `resolved` revisadas contra la documentación no incluyen datos inventados; la de la 016 agrega un comentario general sobre talleres de formación que no responde la pregunta.

**Demo ensayada con este workflow (`config_demo.json`):** `demo_resuelta` → resolved (institucion); `demo_derivada` → needs_review; con el workflow despublicado, `demo_fallo2` → error HTTP 404; al volver a publicar, reintento → resolved. Las finalizadas se omitieron en cada ejecución.

**Verificación desde una copia limpia con el workflow final (2026-12-14):** `git clone` del repositorio (commit `6ca38ac`) en `C:\proyectos\copia_limpia2`, `Copy-Item config.example.json config.json` y `python processor.py` con el n8n local y este workflow publicado. Resultado: 10 resolved, 7 needs_review, 0 error. Mismos estados que en la carpeta de trabajo (12/12 públicas; la 016 vuelve a quedar `resolved`). Única diferencia: la consulta_002 salió con categoría `horarios` (antes `calendario`), la variación de categoría ya documentada.

**Decisión:** decisión del equipo de usar como principal la versión de Juan (v2), después de que le agregó un Structured Output Parser; con ella las 12 consultas públicas dan el estado esperado. La diferencia con la versión HTTP Request (consulta propia 016) queda registrada como limitación.

## Cómo reproducir las pruebas

Con n8n levantado y el workflow publicado (ver `README.md`):

| Prueba | Comando o pasos | Qué se espera ver |
|---|---|---|
| Línea de base + casos propios (17), workflow final | `Remove-Item data\state.json` (si existe) y `python processor.py` | Resumen con las 17 consultas; estados según las tablas de arriba |
| Persistencia | Ejecutar `python processor.py` otra vez | Todas `[omitida]` salvo las que quedaron en `error` |
| Consulta vacía, estado corrupto, límite de reintentos | Usar `config_prueba.json` (`pruebas/inbox/`, `data/state_prueba.json`) y seguir los pasos de la tabla de Robustez | Los resultados de esa tabla |
| Fallo de conexión y recuperación | Despublicar el workflow (o `docker compose stop`), `python processor.py config_demo.json`, volver a publicar (o levantar n8n), ejecutar de nuevo | Primero `error` (HTTP 404 o conexión); después reintento → resolved. Pasos detallados en `presentacion/README.md` |
| Respuesta que incumple el contrato | En una terminal: `python pruebas/servidor_falso.py`. En otra: `python processor.py config_contrato.json` | `prueba_normal` → `error`: "Faltan campos obligatorios: category" |
| Comparación de alternativas (variante LLM Chain) | Importar `alternativas/workflow_llm_chain.json` como workflow aparte, cambiar la ruta del Webhook a `consultas-llm`, elegir credencial, modelo y temperatura 0, publicar y ejecutar `python processor.py config_llm.json` | Las diferencias de la tabla de alternativas (pueden variar levemente) |
| Comparación de la mejora | Agregar la "Guía de categorías" al prompt, publicar, `python processor.py config_mejora.json` y comparar `data/state.json` con `data/state_mejora.json` | Las diferencias de la tabla de la mejora (pueden variar levemente: el modelo no es 100 % determinista) |

Los archivos de `data/` son locales y no se suben al repositorio; los resultados relevantes quedan registrados en este documento.

## Limitaciones

**Problemas técnicos**
- Hubo errores HTTP 500 puntuales de n8n (consulta_001 el 04/12 y consulta_016 el 11/12). No se identificó la causa; en los dos casos el reintento de la ejecución siguiente lo resolvió.
- El sistema depende de internet y de los límites de la capa gratuita de Gemini. Si se supera el límite, las consultas quedan en `error` y se reintentan después.
- n8n puede tardar varios minutos en arrancar: `docker compose up -d --wait` llegó a informar "unhealthy" aunque el contenedor quedó sano poco después.
- Con el contenedor detenido (`docker compose stop`), en el ensayo del 2026-12-12 el procesador quedó esperando la conexión en lugar de fallar enseguida (el 2026-12-04 había fallado al instante con WinError 10061). Docker Desktop puede mantener el puerto abierto; el límite de espera de `call_n8n` es de 90 segundos. Para la demo se usa el workflow despublicado (HTTP 404 inmediato).
- En el workflow final, si la respuesta no cumple el esquema del Structured Output Parser, n8n responde con error y Python la registra como `error` (correcto). Pero si cumple el esquema con una categoría o un estado no válidos, el nodo final la convierte en `needs_review` en lugar de `error`. No se observó en las pruebas.

**Respuestas no fundamentadas**
- No se observaron: en las 17 consultas, ninguna respuesta incluyó datos que no estén en la documentación. Igual, el modelo puede equivocarse; por eso cada respuesta se revisó contra `knowledge_base.md`.

**Derivaciones y clasificación**
- Con el workflow final, la consulta propia 016 ("¿Seguridad Digital Cotidiana es virtual y cuánto cuesta?") se marca `resolved` aunque la documentación no informa el costo: debería derivarse. Las 12 consultas públicas dan el estado esperado. Con la versión HTTP Request, los 17 estados coincidían con lo esperado.
- La categoría puede variar en consultas con dos temas o sobre fechas (011 y 015 quedaron en `cursos` en lugar de `calendario`). La mejora que intentó corregirlo se descartó porque empeoró la 011.
- El modelo no es totalmente determinista aunque la temperatura sea 0: al repetir, la categoría o el orden de las fuentes pueden cambiar.

**Alcance**
- El documento se envía completo porque es corto; con una base de conocimiento grande habría que dividirlo o buscar fragmentos.
