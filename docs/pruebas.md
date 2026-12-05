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

| Caso o identificador | Entrada o condición | Comportamiento esperado antes de ejecutar | Resultado observado | Fuentes y evidencia | Conclusión y acción |
|---|---|---|---|---|---|
| propia_01 | (consulta ambigua) | needs_review | | | |
| propia_02 | (varias preguntas, una sin respuesta) | needs_review de la consulta completa | | | |
| propia_03 | (fuera de alcance) | needs_review · fuera_de_alcance · [] | | | |

### Robustez del procesador

| Caso o identificador | Entrada o condición | Comportamiento esperado antes de ejecutar | Resultado observado | Fuentes y evidencia | Conclusión y acción |
|---|---|---|---|---|---|
| Webhook inexistente | n8n levantado, sin workflow publicado (2026-12-04) | Las 12 consultas quedan en `error` con motivo comprensible; el programa no se interrumpe | Las 12 quedaron en `error`: "Fallo de comunicación con n8n: El Webhook devolvió HTTP 404". Resumen: 0 resolved, 0 needs_review, 12 error | Salida de la terminal | Cumple. Se borró el estado después de la prueba |
| Consulta vacía | `pruebas/inbox/prueba_vacia.txt` (vacío) y `prueba_espacios.txt` (solo espacios), con `config_prueba.json` (2026-12-04) | `error` "La consulta está vacía; no se envió a n8n", sin solicitud a n8n | Las dos quedaron en `error` con ese motivo. En la misma ejecución, `prueba_normal` sí se envió y recibió HTTP 404 (sin workflow) | Salida de la terminal | Cumple: las vacías no se envían |
| Persistencia | Dos ejecuciones seguidas | En la segunda, las finalizadas aparecen `[omitida]` | | | |
| Respuesta que incumple el contrato | Respuesta sin un campo obligatorio o con valores no permitidos | `error` con el motivo ("Faltan campos obligatorios…", "Fuentes no permitidas…") | | | |
| Estado corrupto | `Set-Content data\state_prueba.json "{roto"` y ejecutar con `config_prueba.json` (2026-12-04) | Mensaje de error visible, código de salida 2, el archivo queda igual | "ERROR: archivo de estado corrupto… No se modificó el archivo". No procesó consultas. `$LASTEXITCODE` = 2. `Get-Content` sigue mostrando `{roto` | Salida de la terminal | Cumple: el archivo no se sobrescribe |
| Fallo de conexión y recuperación | Estado de prueba borrado; `docker compose stop`; ejecutar; `docker compose up -d --wait`; ejecutar de nuevo (2026-12-04) | `error` "Fallo de comunicación con n8n…"; al volver a levantar n8n, se reintenta | Con n8n apagado: `prueba_normal` en `error` "No se pudo leer la respuesta del Webhook: [WinError 10061]… denegó expresamente dicha conexión"; el programa siguió y mostró el resumen. Con n8n levantado: `prueba_normal` se reintentó y el motivo pasó a "HTTP 404" | Salida de la terminal | Cumple: fallo registrado y reintento automático en la ejecución siguiente |
| Límite de reintentos | Las 3 consultas de prueba fallando en 3 ejecuciones seguidas (2026-12-04) | En la cuarta ejecución se omiten: "alcanzó el máximo de 3 intentos" | Cuarta ejecución: las 3 `[omitida]` "alcanzó el máximo de 3 intentos; requiere revisión manual". Resumen: 0 error, 3 omitidas | Salida de la terminal | Cumple: no hay reintentos indefinidos |

## Comparación de una mejora

(Completar en el paso 5: cambio realizado, motivo, resultados antes/después con las 12 consultas, decisión de conservarlo o descartarlo.)

| id | Línea de base | Después del cambio | ¿Mejoró? |
|---|---|---|---|
| consulta_001 | resolved · cursos · [cursos] (2º intento; el 1º dio HTTP 500) | "No necesitás conocimientos previos de programación" (cursos) | Cumple. El primer intento falló con HTTP 500 en n8n y se reintentó bien en la ejecución siguiente |

## Limitaciones

(Completar al final, distinguiendo problemas técnicos, respuestas no fundamentadas y derivaciones incorrectas.)
