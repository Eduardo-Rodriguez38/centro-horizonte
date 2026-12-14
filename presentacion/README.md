# Presentación · Centro Horizonte

Sistema inteligente de gestión de consultas. Proyecto integrador UTEC, diciembre de 2026.
Equipo: Eduardo, Juan y Fabricio.

La presentación está en este archivo: cada sección `##` es una diapositiva. Al final está el guion de la demostración.

---

## 1. El problema

- El Centro Horizonte recibe muchas consultas repetidas: cursos, inscripciones, horarios, calendario y constancias.
- Objetivo: **responder solo con la documentación oficial** y **derivar a una persona** lo que no se puede responder.
- Regla principal: **nunca inventar** (ni fechas, ni montos, ni contactos).

## 2. La solución

```
inbox/*.txt ─► Python ─► n8n ─► Gemini ─► n8n ─► Python ─► data/state.json
```

| Pieza | Responsabilidad |
|---|---|
| `processor.py` | Lee el inbox, envía, valida el contrato, guarda el estado y reintenta los errores |
| n8n (Docker) | Recibe la consulta, lee `knowledge_base.md` completo, arma el prompt y llama a Gemini con un Basic LLM Chain y un Structured Output Parser |
| Gemini | Decide la categoría, el estado y la respuesta, solo con la documentación |

**Python organiza el trabajo; n8n con Gemini decide la respuesta.**

## 3. Contrato y estados

`{ id, category, status, answer, reason, sources }`

| Estado | Cuándo | Quién lo decide |
|---|---|---|
| `resolved` | Todo está en la documentación; al menos una fuente | Gemini |
| `needs_review` | Falta información, es ambigua, está fuera de alcance o necesita a una persona | Gemini |
| `error` | Fallo técnico: n8n caído, respuesta inválida, consulta vacía | Python (se reintenta hasta 3 veces) |

## 4. Decisiones principales

| Decisión | Por qué |
|---|---|
| Documento completo en el prompt | Es corto: Gemini ve las 5 secciones y no se pierde contexto |
| Modelo fijado y temperatura 0 en el nodo de Gemini | Respuestas estables y repetibles |
| Structured Output Parser con el esquema del contrato | La respuesta siempre tiene los seis campos; si no, es un `error` que Python reintenta |
| Tres versiones del workflow comparadas con las 17 consultas | Decidir con datos (ver diapositiva 6) |
| Clave en una credencial de n8n | Nunca queda en el código ni en GitHub |
| La consulta es un dato no confiable | Protege contra órdenes escondidas (inyección de prompt) |
| Varias preguntas con una sin respuesta → se deriva todo | No dar respuestas a medias |
| Falta de información ≠ "no existe" | Solo una negación explícita permite responder que no |
| Estado guardado después de cada consulta | Si se corta el programa, no se pierde nada y no se repite trabajo |
| Validación doble (n8n y Python) | Una respuesta mal armada nunca se guarda como válida |

## 5. Resultados de las pruebas

| Prueba | Resultado |
|---|---|
| 12 consultas del curso (workflow final) | **12/12** con el estado esperado; ninguna con datos inventados |
| 5 casos propios (013–017) | **4/5** con el workflow final (la 016 se resuelve cuando debería derivarse); 5/5 con la versión HTTP Request |
| Persistencia | 2ª ejecución: las finalizadas se omiten; solo se reintenta la que falló |
| Robustez | Webhook 404, consulta vacía, estado corrupto, n8n apagado, límite de reintentos: todo correcto |
| Contrato | Una respuesta sin `category` quedó en `error` con el motivo exacto |

Esperados escritos **antes** de ejecutar. Detalle en [`docs/pruebas.md`](../docs/pruebas.md).

## 6. Decidir con datos: versiones del workflow y una mejora

| Versión del workflow | Estados correctos (17) |
|---|---|
| HTTP Request (hasta el 12/12) | 17/17 |
| Basic LLM Chain sin parser (Juan, v1) | 15/17 (fallan la 011, pública, y la 016) |
| **Basic LLM Chain + Structured Output Parser (Juan, v2) — final** | **16/17** (12/12 públicas; falla la 016) |

Se eligió la v2 por integrar el trabajo de Juan: después de que le agregó un Structured Output Parser; con ella las 12 consultas públicas dan el estado esperado.

**Mejora de prompt (tarea 5):** una "Guía de categorías" arregló la 015 pero empeoró la 011 → **se descartó**. Una mejora se mide, no se supone.

## 7. Limitaciones

- Errores HTTP 500 puntuales en n8n, resueltos por el reintento.
- Depende de internet y de la capa gratuita de Gemini.
- La consulta propia 016 (dos preguntas, una sin respuesta) se resuelve en lugar de derivarse.
- La categoría puede variar en consultas con dos temas.
- Si el modelo devuelve una categoría o un estado no válidos, el último nodo lo convierte en `needs_review`; debería ser `error`.
- Con una base de conocimiento grande habría que dividir el documento.

## 8. Lo que aprendimos

- Separar responsabilidades entre programas.
- No confiar ciegamente en la IA: validar y revisar lo que devuelve.
- Medir antes de cambiar algo.
- Documentar mientras se trabaja.

---

# Guion de la demostración (5 minutos)

## Antes de empezar (10 minutos antes)

1. Abrir Docker Desktop y esperar "Engine running".
2. En la carpeta del proyecto:

   ```powershell
   docker compose up -d --wait
   docker compose ps
   ```

   Debe decir `healthy` (si dice "unhealthy", esperar y repetir `docker compose ps`).
3. Abrir http://localhost:5678 y verificar que el workflow esté **publicado**.
4. Borrar el estado y los archivos de un ensayo anterior:

   ```powershell
   Remove-Item data\state_demo.json -ErrorAction SilentlyContinue
   Remove-Item demo\inbox\demo_fallo.txt -ErrorAction SilentlyContinue
   ```

## Parte 1: una consulta resuelta y una derivada

```powershell
python processor.py config_demo.json
```

Esperado:

- `demo_resuelta` → **resolved**, `institucion`: contesta con el correo de la documentación.
- `demo_derivada` → **needs_review**: la edad se cumple, pero no hay información sobre cursos presenciales en enero. Se deriva la consulta completa.

Mostrar el detalle en `data/state_demo.json` (respuesta, motivo y fuentes) y, si hay tiempo, la ejecución en n8n (*Executions*).

## Parte 2: un fallo técnico y su recuperación

El fallo se provoca **despublicando el workflow**: el Webhook deja de existir y n8n responde HTTP 404 al instante.
(Apagar el contenedor con `docker compose stop` también funciona, pero el procesador puede quedar esperando hasta 90 segundos antes de dar el error, y n8n tarda varios minutos en volver a arrancar.)

1. En n8n, tocar **Unpublish** en el workflow.
2. Agregar una consulta nueva y ejecutar:

   ```powershell
   Set-Content demo\inbox\demo_fallo.txt "Programacion Inicial requiere conocimientos previos?"
   python processor.py config_demo.json
   ```

   Esperado: las anteriores `[omitida]` (ya finalizadas) y `demo_fallo` → **error**: "El Webhook devolvió HTTP 404". El programa no se rompe y muestra el resumen.

3. En n8n, tocar **Publish** otra vez y ejecutar:

   ```powershell
   python processor.py config_demo.json
   ```

   Esperado: `demo_fallo` se **reintenta** y queda **resolved** (`cursos`). Las demás siguen omitidas.

Ensayado el 2026-12-12: los cuatro resultados esperados se cumplieron.

## Plan B

Si Gemini o n8n fallan en vivo, mostrar los resultados ya registrados en [`docs/pruebas.md`](../docs/pruebas.md) (línea de base, casos propios y la prueba de "fallo de conexión y recuperación") y explicar qué pasó: un fallo bien explicado también es parte de la demostración.

## Reparto de la exposición

El reparto se define entre los integrantes antes de la defensa. Todos deben poder explicar el código, el workflow, el uso de Gemini y las decisiones del equipo.
