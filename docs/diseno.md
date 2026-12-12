# Diseño de la solución

## 0. Análisis previo

### 0.1 La documentación institucional (`knowledge/knowledge_base.md`)

El documento tiene cinco secciones, que son las fuentes válidas para `sources`:

| Fuente (ID) | Contenido |
|---|---|
| `institucion` | Qué es el centro, contacto solo por email (consultas@centrohorizonte.example), sin sede de atención al público |
| `cursos` | Programación Inicial (8 semanas, gratuito, virtual en directo), Herramientas Digitales (6 semanas), Seguridad Digital Cotidiana (4 semanas) |
| `inscripciones` | Formulario electrónico, 16 años o más, correo, confirmación por email, la inscripción no garantiza lugar |
| `calendario` | Fechas de inicio, días y horarios; inscripción a Programación Inicial del 1 al 20 de febrero de 2027 |
| `certificaciones` | Constancia digital en PDF si se completa el 80% y el proyecto final |

Existe la categoría `horarios`, pero no hay una fuente `horarios`: la información
de horarios está en la fuente `calendario`.

Al leerlo identificamos tres tipos de situaciones que el prompt tiene que tratar:

1. **Negación explícita → se puede responder.** Por ejemplo: no hay sede de atención al
   público, no se ofrecen servicios bancarios ni asesoramiento migratorio, la constancia
   no equivale a un título, no hay certificación internacional, inscribirse no garantiza lugar.
2. **Ausencia de información → se deriva.** El documento no publica cursos presenciales
   en verano, pagos en cuotas, horarios presenciales, cursos que empiecen en enero de 2027,
   el precio de Herramientas Digitales y de Seguridad Digital Cotidiana, ni el período de
   inscripción de esos dos cursos. No se puede afirmar que algo "no existe".
3. **Gestión humana → se deriva.** Convenios empresariales, contrataciones especiales y
   casos excepcionales de constancias.

### 0.2 Las consultas del inbox y el resultado esperado

Definido antes de implementar, leyendo la documentación. Es la referencia para las pruebas.

| id | Consulta (resumen) | Estado esperado | Categoría | Fuentes | Justificación |
|---|---|---|---|---|---|
| consulta_001 | ¿Necesito saber programar? | resolved | cursos | cursos | "No requiere conocimientos previos de programación" |
| consulta_002 | Días y hora en marzo 2027 | resolved | horarios | calendario | Martes y jueves 19:00–21:00 (hora de Uruguay), desde el 9/3/2027 |
| consulta_003 | Datos para inscribirse | resolved | inscripciones | inscripciones | 16 años o más, correo y datos del formulario |
| consulta_004 | ¿Programación Inicial tiene costo? | resolved | cursos | cursos | "Es gratuito" |
| consulta_005 | ¿Cómo consigo la constancia? | resolved | certificaciones | certificaciones | 80% de actividades y proyecto final; PDF en dos semanas |
| consulta_006 | Contactar a administración | resolved | institucion | institucion | Solo por email |
| consulta_007 | ¿Piden experiencia? + horario | resolved | cursos | inscripciones, calendario | Las dos partes tienen respuesta explícita |
| consulta_008 | ¿Es gratis? + ¿certificado? | resolved | cursos | cursos, certificaciones | Gratuito y constancia de participación (no título) |
| consulta_009 | 17 años + ¿presenciales en enero? | needs_review | inscripciones | inscripciones, calendario | La edad se responde; enero no figura → se deriva completa |
| consulta_010 | ¿Cómo me inscribo? + ¿cuotas? | needs_review | inscripciones | inscripciones | No hay información sobre cuotas → se deriva completa |
| consulta_011 | ¿Presenciales en enero 2027? | needs_review | calendario | calendario | Ausencia de información: no se puede afirmar que no habrá |
| consulta_012 | ¿Cuánto dura el curso? | needs_review | cursos | cursos | Ambigua: no dice cuál de los tres cursos |

Total esperado: **8 resolved y 4 needs_review**.

Decisiones del equipo sobre casos discutibles:
- **consulta_012**: se podría responder con las tres duraciones, pero la política indica
  derivar las consultas ambiguas, así que se espera `needs_review`.
- **consultas con varios temas (007, 008, 009, 010)**: la categoría es la del tema principal.
  En las pruebas se evalúa sobre todo el estado y las fuentes, porque más de una categoría
  puede ser razonable.
- **consulta_008**: la persona pide un "certificado"; la respuesta debe hablar de
  "constancia de participación" y no prometer un título ni una certificación internacional.

## 1. Responsabilidades

| Componente | Hace | No hace |
|---|---|---|
| **Python** (`processor.py`, fuera de Docker) | Lee `inbox/*.txt` (UTF-8), usa el nombre sin extensión como `id`, envía `{id, question}` con `call_n8n`, valida el contrato, maneja fallos y guarda el estado en JSON. | No decide si una respuesta es correcta en contenido. |
| **n8n** (Docker) | Recibe por Webhook, lee `/files/knowledge/knowledge_base.md`, arma el prompt con el documento completo, llama a Gemini, convierte el texto a JSON y responde al Webhook. | No guarda estado ni recorre el inbox. |
| **Gemini** | Clasifica la categoría y decide entre `resolved` y `needs_review` usando solo la documentación. | No guarda nada ni accede a otras fuentes. |

## 2. Recorrido de una consulta

```
inbox/consulta_001.txt
   │ Python lee el texto (UTF-8)
   ▼
¿vacía? ── sí ──► estado "error" (no se envía) ─────────────┐
   │ no                                                      │
   ▼                                                         │
Python → call_n8n(POST {id, question})                       │
   ▼                                                         │
n8n: Webhook → Leer archivo → Extraer texto                  │
   → Basic LLM Chain (Gemini) → Code (parsear JSON)          │
   → Respond to Webhook                                      │
   ▼                                                         │
Python valida el contrato                                    │
   ├─ válido ─► resolved / needs_review                      │
   └─ inválido o fallo de red ─► error (motivo legible)      │
   ▼                                                         ▼
data/state.json (se guarda después de cada consulta)
```

## 3. Política de estados

| Caso | Tratamiento |
|---|---|
| Se responde con la documentación | `resolved`, `answer` con texto, `reason: null`, al menos una fuente. |
| Ambigua o sin información suficiente | `needs_review`, `answer: null`, `reason` explica qué falta. Nunca se inventa. |
| Varias preguntas, solo algunas respondibles | Se deriva **la consulta completa** (`needs_review`) y `reason` indica qué parte no se puede responder. |
| Fuera de alcance | `needs_review`, `category: fuera_de_alcance`, `sources` puede estar vacía. |
| Requiere gestión humana (ej. emitir una constancia) | `needs_review` aunque el documento explique el trámite. |
| Fallo técnico | Python lo captura y guarda `error` con el motivo. No se cae el programa y se reintenta en la próxima ejecución, hasta `max_intentos`. |

Diferencia clave: `needs_review` es una **decisión sobre el contenido**;
`error` es un **problema técnico**.

Regla sobre la ausencia de información: si el documento dice explícitamente
"no se ofrece X", se puede responder que no. Si el documento no dice nada,
no se puede afirmar que no existe: se deriva.

## 4. Persistencia (Python)

- El estado es un diccionario `{id: registro}` en `data/state.json`.
- Si no existe, se empieza con `{}`. Si está corrupto, se informa, se termina
  con código 2 y **no se toca el archivo**.
- Se guarda después de cada consulta, escribiendo a un temporal y
  reemplazando (`os.replace`), para no perder resultados si el programa se corta.
- `resolved` y `needs_review` no se reenvían. `error` se reintenta una vez por
  ejecución, hasta `max_intentos` (3), para evitar reintentos indefinidos.

## 5. Validación del contrato (Python)

`validar_respuesta()` comprueba:
- Que estén los 6 campos: `id`, `category`, `status`, `answer`, `reason`, `sources`.
- Que `id` coincida con el enviado.
- Que `category` esté entre las 7 permitidas y `status` sea `resolved` o `needs_review`.
- Que `sources` sea una lista de fuentes válidas, sin duplicados.
- La coherencia: si es `resolved`, `answer` tiene texto, `reason` es null y hay al menos
  una fuente. Si es `needs_review`, `answer` es null y `reason` tiene texto.

## 6. Workflow de n8n

Nodos: **Webhook → Read/Write Files from Disk → Extract from File →
Basic LLM Chain (+ Google Gemini Chat Model) → Code → Respond to Webhook**.

Decisiones:
- **Documento completo en el prompt**: es corto, así Gemini ve todas las secciones
  y no hace falta RAG (que además está fuera del alcance).
- **Temperatura baja (0–0.2)**: respuestas más estables y menos creativas.
- **Nodo Code**: el modelo a veces envuelve el JSON en ```` ```json ````. El Code lo
  limpia y lo convierte en objeto. Si no puede, devuelve un objeto con `error`, que
  Python rechaza, y la consulta queda en `error` para reintentar.
  **No corrige** campos inválidos: la validación es responsabilidad de Python.
- **El `id` lo copia el modelo** desde la solicitud. Python verifica que coincida.

### Prompt (incluido en el nodo Basic LLM Chain)

```
Sos el asistente administrativo del Centro Horizonte. Tu tarea es clasificar
una consulta y responderla SOLO con la documentación institucional, o derivarla
a revisión humana.

=== DOCUMENTACIÓN INSTITUCIONAL ===
{{ $('Extract from File').item.json.data }}
=== FIN DE LA DOCUMENTACIÓN ===

Consulta:
- id: {{ $('Webhook').item.json.body.id }}
- texto: {{ $('Webhook').item.json.body.question }}

REGLAS
1. Usá "resolved" solo si TODAS las partes de la consulta se responden con
   información explícita de la documentación y no requieren gestión humana.
2. Usá "needs_review" si falta información, la consulta es ambigua, está fuera
   del alcance o requiere que una persona haga algo (por ejemplo emitir un
   documento, revisar un caso particular o hacer una excepción).
3. Si hay varias preguntas y alguna no se puede responder, derivá la consulta
   completa y explicá en "reason" qué parte falta.
4. Una negación explícita de la documentación sirve para responder. Si la
   documentación NO menciona algo, no afirmes que no existe: derivá.
5. No inventes datos (fechas, precios, nombres, contactos) que no estén en la
   documentación.
6. Si hay varios temas, elegí la categoría principal.

CATEGORÍAS (category): institucion, cursos, inscripciones, horarios,
calendario, certificaciones, fuera_de_alcance.
FUENTES (sources): solo institucion, cursos, inscripciones, calendario,
certificaciones. Son las secciones de la documentación que usaste, sin repetir.
- Si es resolved: al menos una fuente.
- Si es needs_review: las secciones que justifican la derivación; lista
  vacía si la consulta está fuera del alcance.

FORMATO: respondé ÚNICAMENTE con un objeto JSON, sin texto extra ni bloques
de código:
{
  "id": "<el mismo id recibido>",
  "category": "<categoría>",
  "status": "resolved" | "needs_review",
  "answer": "<respuesta en español>" o null,
  "reason": null o "<motivo de la derivación>",
  "sources": ["<fuente>", ...]
}
Si status es resolved: answer con texto y reason null.
Si status es needs_review: answer null y reason con texto.
```

### Código del nodo Code (modo "Run Once for All Items")

```javascript
const texto = $input.first().json.text ?? '';
const limpio = texto.replace(/```json|```/g, '').trim();
try {
  return [{ json: JSON.parse(limpio) }];
} catch (e) {
  return [{ json: { error: 'Gemini no devolvió un JSON válido', crudo: texto } }];
}
```

## 7. Cambios durante el desarrollo

| Fecha | Cambio | Motivo |
|---|---|---|
| 2026-12-04 | Workflow final de Juan: el prompt se arma en un nodo Code y se llama a Gemini con HTTP Request (no con Basic LLM Chain), con `temperature: 0` y `responseMimeType: application/json` | Control total del cuerpo de la solicitud y salida en JSON |
| 2026-12-04 | Ruta del documento: `C:/files/...` → `/files/knowledge/knowledge_base.md` | La consigna exige n8n dentro de Docker; ahí el documento está montado en `/files/knowledge/` |
| 2026-12-04 | HTTP Request: autenticación con la credencial "Google Gemini(PaLM) Api" de n8n en lugar del encabezado `x-goog-api-key` | La consigna pide usar la credencial de n8n y no guardar la clave en el workflow |
| 2026-12-04 | Pendiente de revisar: el último nodo Code convierte fallos de formato del modelo en `needs_review` | La especificación indica que un fallo técnico es `error` y lo registra Python |
| 2026-12-11 | Se probó agregar al prompt una "Guía de categorías" (definición de cada categoría). **Descartado**: se volvió al prompt original | Mejoró la categoría de la consulta_015, pero la consulta_011 pasó a `fuera_de_alcance` sin fuentes. Detalle en `docs/pruebas.md`, "Comparación de una mejora" |
## Workflow de consultas (n8n) - decisiones

- **Webhook POST** `/consultas` recibe `id` y `question`.
- **Documento completo**: se lee `knowledge_base.md` y se envía entero a Gemini, sin fragmentar.
- **Prompt** en el nodo de código "Code in JavaScript": incluye la política de `resolved` / `needs_review`, las fuentes válidas y el contrato JSON.
- **Modelo**: `gemini-3.5-flash-lite` (el 2.5 ya no está disponible para cuentas nuevas).
- **Validación en n8n**: se fuerza el `id`, se filtran las fuentes y se revisa la coherencia de `resolved` y `needs_review`. Cualquier fallo se convierte en `needs_review` con motivo.
- **Ruta del documento**: `/files/knowledge/knowledge_base.md`, la carpeta montada en el contenedor de Docker (la versión inicial usaba `C:/files/...` porque se probó con n8n instalado en Windows).
- **Pruebas**: consulta resuelta (`consulta_001`) y consulta fuera de alcance (clima), ambas con el resultado esperado.
