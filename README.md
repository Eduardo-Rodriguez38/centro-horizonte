# Sistema inteligente de gestión de consultas — starter

Este paquete prepara el entorno de trabajo del Centro Horizonte, una institución ficticia. El equipo construirá el procesador Python y el workflow de n8n que utiliza Gemini para responder consultas con evidencia o derivarlas a revisión humana.

## Por dónde empezar

1. Consulten la consigna oficial y las tareas del proyecto en la plataforma.
2. Consulten los [criterios de evaluación](criterios_evaluacion.md).
3. Comiencen con las tareas de la plataforma y registren las decisiones del equipo. En «Preparar y verificar el entorno», sigan la [guía de inicio](guia_de_inicio.md).
4. Durante el diseño, la implementación y las pruebas, consulten la [especificación técnica](especificacion_tecnica.md).

La plataforma presenta el proyecto y sus tareas. La especificación define el intercambio de datos y los estados; la guía explica cómo preparar y comprobar las herramientas. Este README se actualizará para explicar cómo funciona y cómo se reproduce la solución del equipo.

## Qué incluye el paquete

| Archivo o carpeta | Función |
|---|---|
| `compose.yaml` | Instancia local de n8n con versión fijada y volumen persistente |
| `knowledge/knowledge_base.md` | Documentación sintética del Centro Horizonte |
| `inbox/consulta_*.txt` | Doce consultas públicas de entrada |
| `http_client.py` | Función `call_n8n` para el transporte HTTP |
| `config.example.json` | Configuración local de ejemplo, sin claves |
| `data/.gitkeep` | Carpeta para los archivos de ejecución locales |
| `plantillas/` | Modelos vacíos de diseño, bitácora y pruebas |
| `guia_de_inicio.md` | Preparación, verificaciones del entorno y diagnóstico |
| `especificacion_tecnica.md` | Contrato JSON y política de estados requeridos para implementar y probar |
| `criterios_evaluacion.md` | Rúbrica pública y evidencias evaluadas |

El equipo desarrollará `processor.py` y `workflow.json` siguiendo la consigna de la plataforma y la especificación técnica.

Pueden usar las plantillas de `plantillas/` para crear los documentos de `docs/` al comenzar el primer hito. Si ya escribieron sus documentos, conserven ese trabajo. Las plantillas no son evidencias de trabajo hasta que el equipo las complete.

## Cómo conectar el sistema completo

El recorrido de una consulta es: `inbox/*.txt` → `processor.py` → Webhook de n8n → Gemini → n8n → `processor.py` → `data/state.json`.

1. Levantar n8n con Docker Desktop abierto (ver la [guía de inicio](guia_de_inicio.md)):

   ```powershell
   docker compose up -d --wait
   ```

2. En n8n (http://localhost:5678), crear una credencial **Google Gemini(PaLM) Api** con una clave propia de la capa gratuita. La clave no se guarda en el repositorio.
3. Crear un workflow vacío y, desde el menú `…` del lienzo, elegir **Import from File** y seleccionar `workflow.json`.
4. Abrir el nodo **HTTP Request** y seleccionar la credencial propia en el campo de Google Gemini(PaLM) Api.
5. Guardar y **publicar** el workflow. La URL de producción queda en `http://127.0.0.1:5678/webhook/consultas`, que es la de `config.example.json`.
6. Probar una consulta antes de procesar el inbox:

   ```powershell
   Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5678/webhook/consultas -ContentType "application/json" -Body '{"id":"prueba_manual","question":"Como puedo contactar al area administrativa?"}' | ConvertTo-Json
   ```

   Debe devolver un JSON con `id`, `category`, `status`, `answer`, `reason` y `sources`.

7. Ejecutar el procesador como se indica en la sección siguiente.

## Cómo ejecutar el procesador

Requisitos: Python 3.11 o posterior (solo biblioteca estándar) y n8n levantado según la [guía de inicio](guia_de_inicio.md), con el workflow del equipo publicado.

1. Crear la configuración local a partir del ejemplo (no se sube al repositorio):

   ```powershell
   Copy-Item config.example.json config.json
   ```

   | Campo | Significado |
   |---|---|
   | `webhook_url` | URL de producción del Webhook de n8n |
   | `inbox_dir` | Carpeta con las consultas `.txt` |
   | `state_file` | Archivo JSON donde se guarda el estado de cada consulta |
   | `max_intentos` | (Opcional) Intentos máximos para una consulta en `error`. Si no está, se usa 3 |

2. Ejecutar desde la carpeta del proyecto:

   ```powershell
   python processor.py
   ```

   Para usar otra configuración: `python processor.py otra_config.json`.

3. El resultado de cada consulta queda en `data/state.json`. Al ejecutar de nuevo:
   - las consultas `resolved` y `needs_review` se omiten;
   - las consultas en `error` se reintentan, hasta `max_intentos`;
   - si el archivo de estado está dañado, el programa lo informa, termina con código 2 y no lo modifica.

## Documentación de la solución del equipo

Durante el proyecto, reemplacen esta sección con información concreta:

- Nombre del equipo e integrantes.
- Qué construyeron y cómo recorre el sistema una consulta.
- Cómo configurar e importar el workflow, seleccionar la credencial y ejecutar el procesador desde una copia limpia. Pueden enlazar la guía común para la instalación.
- Cómo reproducir las pruebas y dónde consultar sus evidencias.
- Decisiones, resultados y limitaciones, con enlaces a `docs/diseno.md`, `docs/bitacora.md` y `docs/pruebas.md`.
- Presentación y demostración en `presentacion/README.md`.

Antes de entregar, el README debe describir su solución y contener comandos que hayan comprobado.
