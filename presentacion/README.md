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
| n8n (Docker) | Recibe la consulta, lee `knowledge_base.md` completo, arma el prompt y llama a Gemini |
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
| HTTP Request con `temperature: 0` y salida JSON | Respuestas estables y en el formato del contrato |
| Clave en una credencial de n8n | Nunca queda en el código ni en GitHub |
| La consulta es un dato no confiable | Protege contra órdenes escondidas (inyección de prompt) |
| Varias preguntas con una sin respuesta → se deriva todo | No dar respuestas a medias |
| Falta de información ≠ "no existe" | Solo una negación explícita permite responder que no |
| Estado guardado después de cada consulta | Si se corta el programa, no se pierde nada y no se repite trabajo |
| Validación doble (n8n y Python) | Una respuesta mal armada nunca se guarda como válida |

## 5. Resultados de las pruebas

| Prueba | Resultado |
|---|---|
| 12 consultas del curso | **12/12** con el estado esperado; ninguna con datos inventados |
| 5 casos propios (013–017) | **5/5**: negación explícita, fuera de alcance, ambigua, multipregunta y gestión humana |
| Persistencia | 2ª ejecución: 11 omitidas; solo se reintentó la que había fallado |
| Robustez | Webhook 404, consulta vacía, estado corrupto, n8n apagado, límite de reintentos: todo correcto |
| Contrato | Una respuesta sin `category` quedó en `error` con el motivo exacto |

Esperados escritos **antes** de ejecutar. Detalle en [`docs/pruebas.md`](../docs/pruebas.md).

## 6. Una mejora evaluada (y descartada)

- **Problema:** la 011 y la 015 (preguntas sobre fechas) quedaban en `cursos` en lugar de `calendario`.
- **Cambio:** una "Guía de categorías" en el prompt.
- **Medición:** las 17 consultas, antes y después, con archivos de estado separados.
- **Resultado:** los estados siguieron 17/17; la 015 mejoró, pero la **011 empeoró** (pasó a `fuera_de_alcance` sin fuentes).
- **Decisión:** se descartó y se volvió al prompt original. Una mejora se mide, no se supone.

## 7. Limitaciones

- Errores HTTP 500 puntuales en n8n, resueltos por el reintento.
- Depende de internet y de la capa gratuita de Gemini.
- La categoría puede variar en consultas con dos temas (el estado fue siempre correcto).
- El último nodo del workflow convierte un fallo del modelo en `needs_review`; debería ser `error`.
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

## Reparto sugerido de la exposición

| Parte | Quién |
|---|---|
| Diapositivas 1 y 2: problema y solución | Fabricio |
| Diapositivas 3 y 4: contrato, estados, prompt y workflow | Juan |
| Diapositivas 5 a 7: pruebas, mejora y limitaciones | Eduardo |
| Demostración | Eduardo (ejecuta) y Juan (muestra n8n) |
| Preguntas | Los tres: todos deben poder explicar el código, el workflow, el uso de Gemini y las decisiones |
