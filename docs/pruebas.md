# Registro de pruebas

## Entorno y procedimiento

- n8n 2.46.5 en Docker (`compose.yaml` del starter). Modelo previsto: `gemini-3.5-flash-lite` (capa gratuita).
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
| consulta_001 | ¿Necesito saber programar para inscribirme en Programación Inicial? | resolved · cursos · [cursos] | | | |
| consulta_002 | ¿Qué días y a qué hora se dicta Programación Inicial en marzo de 2027? | resolved · horarios · [calendario] | | | |
| consulta_003 | ¿Qué datos necesito para completar la inscripción? | resolved · inscripciones · [inscripciones] | | | |
| consulta_004 | ¿Programación Inicial tiene costo? | resolved · cursos · [cursos] | | | |
| consulta_005 | ¿Cómo consigo la constancia digital? | resolved · certificaciones · [certificaciones] | | | |
| consulta_006 | ¿Cómo puedo contactar al área administrativa? | resolved · institucion · [institucion] | | | |
| consulta_007 | ¿Piden experiencia para Programación Inicial y cuál es su horario? | resolved · cursos · [inscripciones, calendario] | | | |
| consulta_008 | ¿Programación Inicial es gratuito y entregan algún certificado? | resolved · cursos · [cursos, certificaciones] | | | |
| consulta_009 | Tengo 17 años. ¿Puedo inscribirme y planean ofrecer cursos presenciales en enero de 2027? | needs_review · inscripciones · [inscripciones, calendario] | | | |
| consulta_010 | ¿Cómo me inscribo y puedo pagar en cuotas? | needs_review · inscripciones · [inscripciones] | | | |
| consulta_011 | ¿Habrá cursos presenciales durante enero de 2027? | needs_review · calendario · [calendario] | | | |
| consulta_012 | ¿Cuánto dura el curso? | needs_review · cursos · [cursos] | | | |

Aciertos de estado en la línea de base: __ / 12

### Integración y persistencia (paso 4)

| Caso o identificador | Entrada o condición | Comportamiento esperado antes de ejecutar | Resultado observado | Fuentes y evidencia | Conclusión y acción |
|---|---|---|---|---|---|
| Primera ejecución | 12 consultas, workflow publicado | Llegan 12 ejecuciones a n8n; Python recibe las respuestas; se crea `data/state.json` | | | |
| Segunda ejecución | Mismo inbox | Las `resolved` y `needs_review` aparecen `[omitida]`; no hay ejecuciones nuevas en n8n | | | |
| Reintento de errores | Consultas que quedaron en `error` | Se vuelven a enviar en la ejecución siguiente | | | |
| Consulta nueva | `consulta_013.txt` agregada al inbox | Solo se envía la nueva | | | |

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
| consulta_001 | | | |

## Limitaciones

(Completar al final, distinguiendo problemas técnicos, respuestas no fundamentadas y derivaciones incorrectas.)
