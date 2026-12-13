# Bitácora del proyecto

## Integrantes

- Eduardo Rodríguez
- Fabricio
- Juan

## Organización y acuerdos del equipo

- Nos comunicamos por un grupo de WhatsApp, donde compartimos avances, dudas y decisiones.
- El trabajo se reparte de forma flexible: cada uno avanza en lo que puede y lo comenta en el grupo.
  Las decisiones de diseño se consultan en el grupo antes de darlas por cerradas.
- Usamos exactamente los estados, campos, categorías y fuentes de la especificación técnica.
- No se suben claves, `config.json`, `.env` ni el volumen de n8n al repositorio (están en `.gitignore`).
- Cada integrante tiene su propio n8n local y su propia credencial de Gemini. El workflow se comparte
  exportado como `workflow.json`.
- Antes de la defensa, los tres repasamos el código, el workflow y el prompt para poder explicar
  cualquier parte.

## Distribución del trabajo

Áreas de referencia (se ajusta según el avance de cada uno):

| Área | Responsable principal | Apoyo |
|---|---|---|
| Procesador Python (`processor.py`) | Eduardo | |
| Workflow n8n y prompt de Gemini | Juan | Eduardo (ajustes para Docker) |
| Integración y pruebas (`docs/pruebas.md`) | Eduardo | |
| Documentación (diseño, README, bitácora) | Eduardo | Juan (notas del workflow en `docs/diseno.md`) |
| Presentación y defensa | Todos | |

## Registro

| Fecha | Quién | Qué se hizo / decisión | Problemas y solución |
|---|---|---|---|
| 2026-12-02 | Eduardo | Lectura de la consigna completa (pasos 0 a 6) y primer borrador de diseño, procesador y plantillas de documentación | — |
| 2026-12-03 | Eduardo | Descarga del starter (`utec_integrador_starter_v0.3.0`), extracción y apertura en VS Code | El ZIP se estaba abriendo sin extraer; se usó "Extraer todo". La ruta quedó larga y con espacios, así que se movió a `C:\proyectos\utec_integrador_starter` para evitar problemas con Docker. |
| 2026-12-03 | Eduardo | Paso 0: lectura de `knowledge_base.md` y de las 12 consultas del inbox. Tabla de resultados esperados (8 resolved, 4 needs_review) en `docs/diseno.md` | — |
| 2026-12-03 | Equipo | Acuerdos de organización: comunicación por WhatsApp, reparto flexible, decisiones consultadas en el grupo | — |
| 2026-12-03 | Eduardo | Paso 1: verificación del entorno. Python 3.15.2, Docker 29.8.1, Docker Compose v5.5.1 | — |
| 2026-12-03 | Eduardo | Paso 1: `docker compose up -d --wait` → contenedor `utec_integrador_starter-n8n-1` en estado *healthy*. `n8n --version` → 2.46.5. `knowledge_base.md` visible en `/files/knowledge/` dentro del contenedor | Error `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine`. Causa: Docker Desktop no estaba iniciado. Solución: abrir Docker Desktop y esperar a "Engine running". La primera descarga de la imagen de n8n tardó unos 23 minutos por la velocidad de la conexión. |
| 2026-12-03 | Eduardo | Paso 1: cuenta local de n8n creada (se omitió el n8n Assistant para construir el workflow sin esa ayuda). Credencial "Google Gemini(PaLM) Api" configurada con clave de la capa gratuita de Google AI Studio → "Connection tested successfully". La clave no se guarda en el repositorio. | — |
| 2026-12-03 | Eduardo | Paso 2: `processor.py` adaptado a `http_client.py` (`call_n8n`, `WebhookError`) y a `config.example.json` del curso (`webhook_url`, `data/state.json`). Validación revisada contra `especificacion_tecnica.md`. `config.json` local creado a partir del ejemplo (no se sube: está en `.gitignore`). | El primer borrador usaba otros nombres de configuración (`n8n_url`, `output/estado.json`); se cambiaron a los del curso. La descarga del archivo desde el chat no funcionó; se conectó la carpeta del proyecto para copiarlo directamente. |
| 2026-12-04 | Eduardo | Repositorio privado creado en GitHub (`Eduardo-Rodriguez38/centro-horizonte`) desde VS Code ("Publish to GitHub"), con el material del starter, `processor.py` y `docs/diseno.md`. Se verificó que `config.json` no se subiera (lo excluye el `.gitignore` del curso). | — |
| 2026-12-04 | Eduardo | Invitación al repositorio enviada a Fabricio (Fabri21213) y Juan (juangigliova-jpg) como colaboradores. | — |
| 2026-12-04 | Eduardo | Prueba de `processor.py` en la PC con n8n levantado y sin workflow: las 12 consultas quedaron en `error` con motivo "El Webhook devolvió HTTP 404" y el programa terminó con un resumen, sin romperse. Se borró `data/state.json` después de la prueba. Se agregó al README la sección "Cómo ejecutar el procesador". | Docker Desktop estaba cerrado otra vez; se abrió antes de `docker compose up -d --wait`. |
| 2026-12-04 | Equipo | Reparto: Juan toma el paso 3 (workflow de n8n y prompt). Eduardo prepara el paso 4: `docs/pruebas.md` con la plantilla del curso, la línea de base esperada y la primera prueba de robustez (webhook inexistente → HTTP 404). | — |
| 2026-12-04 | Eduardo | Pruebas de robustez con una configuración aparte (`config_prueba.json`, `pruebas/inbox/`, `data/state_prueba.json`) para no tocar el estado real: consulta vacía, estado corrupto, fallo de conexión con recuperación y límite de 3 reintentos. Todas cumplieron; resultados en `docs/pruebas.md`. | — |
| 2026-12-04 | Juan | Paso 3: workflow de n8n (Webhook → leer documento → prompt en nodo Code → HTTP Request a Gemini → validación en nodo Code → Respond to Webhook), exportado como `workflow.json` y subido al repositorio. | Lo probó con n8n instalado en Windows. |
| 2026-12-04 | Eduardo | Revisión e integración del workflow en n8n con Docker: ruta del documento cambiada a `/files/knowledge/knowledge_base.md`; autenticación con la credencial de n8n en lugar de la clave en un encabezado; "Send Body" reactivado con `{{ $json.requestBody }}`. Workflow publicado y probado con una consulta manual. | Al importar, el nodo HTTP Request quedó con "Send Body" apagado; se reactivó. |
| 2026-12-04 | Eduardo | Paso 4: integración con las 12 consultas. 1ª ejecución: 7 resolved, 4 needs_review, 1 error (HTTP 500 en consulta_001). 2ª ejecución: consulta_001 reintentada → resolved; 11 omitidas. Resultado final 12/12 con el estado esperado. Revisión del contenido de cada respuesta contra la documentación en `docs/pruebas.md`. | Causa del HTTP 500 no identificada; fallo puntual de n8n en esa consulta. |
| 2026-12-11 | Eduardo | Verificación antes de la tarea 5: `git pull` sin cambios nuevos, `git status` limpio, n8n healthy y el workflow responde bien (consulta de prueba sobre el costo de Programación Inicial → resolved, cursos). | `docker compose up -d --wait` devolvió "unhealthy" porque n8n tardó más de 3,5 minutos en arrancar; con `docker compose ps` se comprobó que quedó healthy poco después. Para la demo, levantar n8n con anticipación. |
| 2026-12-11 | Eduardo | Tarea 5: definición de 4 casos propios (fuera de alcance, ambigua, varias preguntas con una sin respuesta, gestión humana) con el resultado esperado escrito antes de ejecutarlos. | — |
| 2026-12-11 | Eduardo | Tarea 5: ejecución de los casos propios (013 resolved; 014 a 017 needs_review, como se esperaba; la 015 con categoría distinta a la esperada) y prueba de respuesta que incumple el contrato con un servidor falso (`pruebas/servidor_falso.py`): el procesador la marcó como `error` "Faltan campos obligatorios: category". | — |
| 2026-12-11 | Eduardo | Tarea 5: mejora probada: "Guía de categorías" en el prompt. Se reprocesaron las 17 consultas con `config_mejora.json`. Estados 17/17 iguales; 015 mejoró (→ calendario), 011 empeoró (→ fuera_de_alcance sin fuentes), 009 cambió (discutible). Decisión: descartar el cambio y volver al prompt original. | Otro HTTP 500 puntual en la consulta_016, recuperado con el reintento. Al principio se entró por error a n8n Cloud; se usó el n8n local. |
| 2026-12-12 | Eduardo | Tarea 6: README final (integrantes, funcionamiento, configuración, reproducción de pruebas, limitaciones y enlaces), sección "Cómo reproducir las pruebas" y "Limitaciones" en `docs/pruebas.md`, `presentacion/README.md` con la presentación y el guion de la demo. La bitácora vuelve al repositorio (estaba solo en local mientras se completaba). | La sección 6 de `docs/diseno.md` todavía describía el borrador inicial (Basic LLM Chain); se actualizó para que coincida con el workflow final. |
| 2026-12-12 | Eduardo | Revisión de la presentación que circuló en el grupo (autor no identificado): no mencionaba Python, Gemini ni los resultados de las pruebas, e incluía afirmaciones sin respaldo ("100 %", "sin margen de error"). Se decidió hacer una presentación nueva basada en las pruebas. | — |
| 2026-12-12 | Eduardo | Ensayo completo de la demo con `config_demo.json`: `demo_resuelta` → resolved (institucion); `demo_derivada` → needs_review; con el workflow despublicado, `demo_fallo` → error HTTP 404; al volver a publicar, reintento → resolved. Las finalizadas se omitieron en cada ejecución. | n8n arrancó "unhealthy" con "Last session crashed" y "Database ping failed": tardó unos 4 minutos en quedar healthy y un poco más en mostrar el editor ("Cannot GET /"). Al probar el fallo con `docker compose stop`, el procesador quedó esperando la conexión (Docker mantiene el puerto); se cortó con Ctrl+C y se cambió la demo a despublicar el workflow, que da HTTP 404 al instante. |
| 2026-12-12 | Eduardo | Verificación desde una copia limpia: `git clone` del repositorio en `C:\proyectos\copia_limpia`, `Copy-Item config.example.json config.json` y `python processor.py` contra el n8n local con el workflow publicado. Resultado: 9 resolved, 8 needs_review, 0 error (17/17 con el estado esperado). Revisión de secretos con `git grep` ("AIza", "apikey", "x-goog-api-key"): solo menciones en documentación y en `.gitignore`, ninguna clave. | La importación del workflow y la creación de la credencial (pasos 3 a 7 del README) se habían comprobado el 2026-12-04; no se repitieron con una instancia nueva de n8n. |

## Contribuciones finales

Registro honesto según lo que consta en este documento y en el historial de commits del repositorio.

- **Eduardo**: análisis previo y diseño (`docs/diseno.md`), procesador (`processor.py`), creación del repositorio, integración del workflow con Docker (ruta, credencial, Send Body), todas las pruebas (línea de base, integración, casos propios, robustez, contrato y comparación de la mejora) y su registro, README, bitácora y presentación.
- **Juan**: workflow de n8n y prompt de Gemini (`workflow.json`, commit `d9cea36`) y notas de decisiones del workflow en `docs/diseno.md`.
- **Fabricio**: hasta el 2026-12-12 no hay aportes registrados en la bitácora ni en el repositorio. Participará en la defensa.

Coordinación: grupo de WhatsApp; el código se compartió por GitHub (`Eduardo-Rodriguez38/centro-horizonte`).

## Uso de IA durante el desarrollo

| Fecha | Herramienta | Para qué se usó | Cómo se verificó / qué se corrigió o descartó |
|---|---|---|---|
| 2026-12-02 / 03 | Claude | Explicación de la consigna, borrador de `processor.py`, del prompt y de la documentación, y análisis de la base de conocimiento y de las 12 consultas | `processor.py` se probó con un n8n simulado (inbox vacío, consulta vacía, caída de n8n, respuesta inválida, estado corrupto, reintentos). La tabla de resultados esperados se contrastó con `knowledge_base.md` sección por sección. Pendiente: revisión del código entre los tres. |
| 2026-12-03 / 04 | Claude | Adaptar `processor.py` a `http_client.py` y `config.example.json` del curso; guía paso a paso de Docker, n8n, la credencial y Git | Se ejecutó cada comando en la PC y se compararon las salidas con lo esperado. El primer borrador usaba otros nombres de configuración y se corrigió. |
| 2026-12-04 | Claude | Diagnóstico de la integración del workflow de Juan (ruta `C:/files`, clave en un encabezado, Send Body apagado) | Cada cambio se probó en n8n con una consulta manual y después con las 12 consultas. |
| 2026-12-11 | Claude | Propuesta de los 4 casos propios, del servidor falso (`pruebas/servidor_falso.py`) y del cambio de prompt de la mejora; comparación de los estados antes/después | Los esperados se contrastaron con `knowledge_base.md` antes de ejecutar. La comparación se hizo sobre los archivos de estado reales. La mejora se **descartó** por la evidencia. |
| 2026-12-11 / 12 | Claude | Videos explicativos de cada tarea y material de práctica para la defensa (preguntas y respuestas) | Uso de estudio; el contenido se revisó contra el código, el workflow y las pruebas. |
| 2026-12-12 | Claude | Borrador del README final, limitaciones, presentación y actualización de esta bitácora | Revisado por Eduardo; el procesador se ejecutó desde una copia limpia del repositorio (17/17) y el ensayo de la demo cumplió lo esperado. |
| — | n8n Assistant | No se usó: el workflow se construyó sin el asistente de n8n | — |
| — | (Juan) | Juan debe indicar si usó IA para el workflow o el prompt | Pendiente de confirmar con Juan |
