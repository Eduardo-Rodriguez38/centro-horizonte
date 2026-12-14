# Centro Horizonte · Sistema inteligente de gestión de consultas

Proyecto integrador del curso de UTEC. El sistema lee consultas de estudiantes, las responde **solo con la documentación oficial** del Centro Horizonte (institución ficticia) o las **deriva a revisión humana**, y guarda el resultado de cada una sin repetir trabajo.

## Integrantes

| Integrante | GitHub | Aporte principal |
|---|---|---|
| Eduardo | Eduardo-Rodriguez38 | Diseño, procesador Python, integración, pruebas y documentación |
| Juan | juangigliova-jpg | Workflow de n8n y prompt de Gemini |
| Fabricio | Fabri21213 | Defensa (ver contribuciones en la bitácora) |

## Cómo funciona

```
inbox/*.txt ─► processor.py ─► Webhook n8n ─► leer knowledge_base.md ─► prompt ─► Gemini
                    ▲                                                                │
                    └──────── JSON validado ◄── n8n revisa la respuesta ◄─────────────┘
                    │
                    ▼
             data/state.json
```

- **`processor.py` (Python)** recorre `inbox/`, envía cada consulta (`id` = nombre del archivo, `question` = texto) al Webhook, **valida el contrato** de la respuesta y guarda el estado **después de cada consulta** (archivo temporal + `os.replace`).
- **n8n** (en Docker) lee el documento completo, arma el prompt y llama a **Gemini** con un **Basic LLM Chain** + **Google Gemini Chat Model** (`gemini-3.5-flash-lite`, temperatura 0). Un **Structured Output Parser** exige que la respuesta tenga los seis campos del contrato (`id`, `category`, `status`, `answer`, `reason`, `sources`), y un nodo de código final la revisa antes de responder.
- **Estados**:
  - `resolved`: todo se responde con la documentación, con al menos una fuente.
  - `needs_review`: falta información, la consulta es ambigua, está fuera de alcance o requiere a una persona. Si una parte de la consulta no se puede responder, se deriva completa.
  - `error`: fallo técnico (n8n caído, respuesta inválida, consulta vacía). Lo registra Python y se reintenta en la ejecución siguiente, hasta 3 veces.
- Al volver a ejecutar, las consultas `resolved` y `needs_review` se **omiten**.

Detalle del diseño y de las decisiones: [`docs/diseno.md`](docs/diseno.md).

## Requisitos

- Docker Desktop abierto (n8n 2.46.5, fijado en `compose.yaml`).
- Python 3.11 o posterior (solo biblioteca estándar; se probó con 3.15.2 en Windows).
- Una clave propia de la capa gratuita de Gemini (Google AI Studio). **No se guarda en el repositorio.**

Los comandos de este README son para PowerShell en Windows, desde la carpeta del proyecto.

## Puesta en marcha desde una copia limpia

1. Clonar el repositorio y entrar en la carpeta:

   ```powershell
   git clone https://github.com/Eduardo-Rodriguez38/centro-horizonte.git
   cd centro-horizonte
   ```

2. Levantar n8n (la primera vez descarga la imagen; puede tardar varios minutos):

   ```powershell
   docker compose up -d --wait
   ```

   Si informa "unhealthy", esperar un poco y comprobar con `docker compose ps` que diga `healthy`.

3. Entrar a http://localhost:5678 y crear la cuenta local de n8n.
4. Crear una credencial **Google Gemini(PaLM) Api** con la clave propia (*Credentials → Add credential*).
5. Crear un workflow vacío; en el menú `…` elegir **Import from File** y seleccionar `workflow.json`.
6. Abrir el nodo **Google Gemini Chat Model** y elegir la credencial del paso 4. Verificar el modelo `gemini-3.5-flash-lite` y, en *Options*, la temperatura de muestreo en `0`.
7. Guardar y **publicar** el workflow. La URL de producción es `http://127.0.0.1:5678/webhook/consultas`.
8. Probar una consulta:

   ```powershell
   Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5678/webhook/consultas -ContentType "application/json" -Body '{"id":"prueba_manual","question":"Como puedo contactar al area administrativa?"}' | ConvertTo-Json
   ```

   Debe devolver `status: resolved`, `category: institucion` y el correo de la documentación.

9. Crear la configuración local (no se sube al repositorio) y ejecutar el procesador:

   ```powershell
   Copy-Item config.example.json config.json
   python processor.py
   ```

10. Al terminar, apagar n8n **sin borrar los datos**: `docker compose stop`. (No usar `docker compose down -v`: borra la cuenta, la credencial y el workflow.)

### Configuración

| Campo | Significado |
|---|---|
| `webhook_url` | URL de producción del Webhook de n8n |
| `inbox_dir` | Carpeta con las consultas `.txt` |
| `state_file` | Archivo JSON donde se guarda el estado de cada consulta |
| `max_intentos` | (Opcional) intentos máximos para una consulta en `error`; si falta, se usa 3 |

Para usar otra configuración: `python processor.py otra_config.json`. Si el archivo de estado está dañado, el programa lo informa, termina con código 2 y no lo modifica.

| Archivo | Uso |
|---|---|
| `config.example.json` | Ejecución normal (`inbox/`, `data/state.json`) |
| `config_prueba.json` | Pruebas de robustez (`pruebas/inbox/`, `data/state_prueba.json`) |
| `config_contrato.json` | Prueba con el servidor falso del puerto 8765 |
| `config_mejora.json` | Comparación de la mejora (`data/state_mejora.json`) |
| `config_demo.json` | Demostración de la defensa (`demo/inbox/`, `data/state_demo.json`) |
| `config_llm.json` | Comparación con una variante de workflow publicada en `/webhook/consultas-llm` (`data/state_llm.json`) |

## Pruebas

Todas las pruebas, con el resultado esperado escrito **antes** de ejecutar y el resultado observado, están en [`docs/pruebas.md`](docs/pruebas.md), junto con la tabla **"Cómo reproducir las pruebas"**.

Resumen de resultados:

- **Workflow final (LLM Chain con Structured Output Parser, 2026-12-13):** 12 de 12 consultas públicas con el estado esperado; casos propios 4 de 5 (la 016 se marcó `resolved` aunque la documentación no informa el costo, cuando debería derivarse). Demo ensayada: resuelta, derivada, fallo HTTP 404 y recuperación.
- **Versión anterior (HTTP Request, hasta el 2026-12-12):** 12 de 12 públicas y 5 de 5 casos propios. Se conserva en `alternativas/workflow_http_request.json`.
- **Robustez del procesador:** webhook inexistente, consulta vacía, estado corrupto, n8n apagado y recuperación, límite de 3 reintentos y respuesta que incumple el contrato. Todas se comportaron como se esperaba.
- **Alternativas comparadas con las 17 consultas:** HTTP Request 17/17; LLM Chain sin parser 15/17; LLM Chain con parser (final) 16/17.
- **Mejora evaluada:** "Guía de categorías" en el prompt (sobre la versión HTTP Request). Mejoró la 015 pero empeoró la 011, así que **se descartó**.

## Limitaciones conocidas

- Errores HTTP 500 puntuales de n8n, resueltos por el reintento; no se identificó la causa.
- Depende de internet y de los límites de la capa gratuita de Gemini.
- Con el workflow final, la consulta propia 016 (dos preguntas, una sin respuesta en la documentación) se resuelve en lugar de derivarse.
- La categoría puede variar en consultas con dos temas o sobre fechas.
- El nodo final del workflow convierte una respuesta inválida del modelo en `needs_review`, cuando según el diseño debería ser `error`.
- El documento se envía completo porque es corto; una base grande requeriría dividirlo.

Detalle en [`docs/pruebas.md`](docs/pruebas.md#limitaciones).

## Documentación

- Diseño y decisiones: [`docs/diseno.md`](docs/diseno.md)
- Bitácora, contribuciones y uso de IA: [`docs/bitacora.md`](docs/bitacora.md)
- Pruebas y resultados: [`docs/pruebas.md`](docs/pruebas.md)
- Presentación y guion de la demostración: [`presentacion/README.md`](presentacion/README.md)
- Versiones alternativas del workflow: carpeta [`alternativas/`](alternativas/)
- Material del curso: [especificación técnica](especificacion_tecnica.md), [guía de inicio](guia_de_inicio.md), [criterios de evaluación](criterios_evaluacion.md)

## Seguridad

- No hay claves en el repositorio: la de Gemini está en una credencial de n8n.
- `config.json`, `data/*.json`, `.env` y credenciales están excluidos por `.gitignore`.
- La documentación y las consultas son sintéticas; no hay datos reales de personas.
