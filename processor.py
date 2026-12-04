"""Procesador de consultas del Centro Horizonte.

Lee las consultas (.txt) de la carpeta inbox, las envía a n8n con call_n8n,
valida la respuesta según el contrato JSON y guarda el estado de cada
consulta en un archivo JSON para conservarlo entre ejecuciones.

Uso:
    python processor.py                 (usa config.json)
    python processor.py otra_config.json
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

from http_client import WebhookError, call_n8n

# ---------------------------------------------------------------------------
# Constantes del contrato (especificacion_tecnica.md / consigna del proyecto)
# ---------------------------------------------------------------------------

CATEGORIAS_VALIDAS = {
    "institucion",
    "cursos",
    "inscripciones",
    "horarios",
    "calendario",
    "certificaciones",
    "fuera_de_alcance",
}
FUENTES_VALIDAS = {"institucion", "cursos", "inscripciones", "calendario", "certificaciones"}
ESTADOS_RESPUESTA = {"resolved", "needs_review"}  # lo que puede devolver n8n
ESTADOS_FINALES = {"resolved", "needs_review"}  # no se vuelven a enviar
CAMPOS_OBLIGATORIOS = ("id", "category", "status", "answer", "reason", "sources")

CONFIG_POR_DEFECTO = {
    "inbox_dir": "inbox",
    "state_file": "data/state.json",
    "max_intentos": 3,  # no está en config.example.json del curso: se usa este valor
}


class ArchivoEstadoCorrupto(Exception):
    """El archivo de estado existe pero no se puede interpretar."""


class RespuestaInvalida(Exception):
    """La respuesta de n8n no cumple el contrato JSON."""


# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------

def cargar_configuracion(ruta_config):
    """Lee el archivo de configuración y completa los valores por defecto."""
    ruta = Path(ruta_config)
    if not ruta.exists():
        raise FileNotFoundError(
            f"No se encontró '{ruta}'. Copiá config.example.json como config.json "
            "y revisá la URL de producción del webhook ('webhook_url')."
        )
    with ruta.open(encoding="utf-8") as archivo:
        datos = json.load(archivo)

    config = {**CONFIG_POR_DEFECTO, **datos}
    if not config.get("webhook_url"):
        raise ValueError("Falta 'webhook_url' en la configuración.")
    return config


# ---------------------------------------------------------------------------
# Estado persistente
# ---------------------------------------------------------------------------

def cargar_estado(ruta_estado):
    """Carga el diccionario de estados. Si el archivo no existe, devuelve {}."""
    ruta = Path(ruta_estado)
    if not ruta.exists():
        return {}
    try:
        with ruta.open(encoding="utf-8") as archivo:
            estado = json.load(archivo)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ArchivoEstadoCorrupto(f"'{ruta}' no es un JSON válido ({error}).") from error

    if not isinstance(estado, dict):
        raise ArchivoEstadoCorrupto(f"'{ruta}' no contiene un diccionario de estados.")
    return estado


def guardar_estado(ruta_estado, estado):
    """Guarda el estado de forma segura: primero a un temporal y después lo reemplaza.

    Así, si el programa se corta a mitad de la escritura, el archivo anterior
    queda intacto.
    """
    ruta = Path(ruta_estado)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix(ruta.suffix + ".tmp")
    with temporal.open("w", encoding="utf-8") as archivo:
        json.dump(estado, archivo, ensure_ascii=False, indent=2)
    os.replace(temporal, ruta)


# ---------------------------------------------------------------------------
# Inbox
# ---------------------------------------------------------------------------

def listar_consultas(carpeta_inbox):
    """Devuelve los .txt del inbox ordenados por nombre."""
    carpeta = Path(carpeta_inbox)
    if not carpeta.is_dir():
        raise FileNotFoundError(f"No existe la carpeta de consultas '{carpeta}'.")
    return sorted(carpeta.glob("*.txt"))


def leer_consulta(ruta_archivo):
    """Lee el texto de una consulta en UTF-8 y le quita espacios sobrantes."""
    return ruta_archivo.read_text(encoding="utf-8").strip()


# ---------------------------------------------------------------------------
# Comunicación con n8n
# ---------------------------------------------------------------------------

def enviar_a_n8n(url, id_consulta, pregunta):
    """Envía la consulta a n8n con call_n8n (http_client.py) y devuelve la respuesta.

    call_n8n ya devuelve un diccionario o lanza WebhookError si hay un fallo técnico.
    """
    payload = {"id": id_consulta, "question": pregunta}
    return call_n8n(url, payload)


# ---------------------------------------------------------------------------
# Validación del contrato
# ---------------------------------------------------------------------------

def es_texto_no_vacio(valor):
    return isinstance(valor, str) and valor.strip() != ""


def validar_respuesta(respuesta, id_esperado):
    """Comprueba que la respuesta cumpla el contrato. Lanza RespuestaInvalida si no."""
    if not isinstance(respuesta, dict):
        raise RespuestaInvalida("La respuesta no es un objeto JSON.")

    faltantes = [campo for campo in CAMPOS_OBLIGATORIOS if campo not in respuesta]
    if faltantes:
        raise RespuestaInvalida(f"Faltan campos obligatorios: {', '.join(faltantes)}.")

    if respuesta["id"] != id_esperado:
        raise RespuestaInvalida(
            f"El id recibido ('{respuesta['id']}') no coincide con el enviado ('{id_esperado}')."
        )

    if respuesta["category"] not in CATEGORIAS_VALIDAS:
        raise RespuestaInvalida(f"Categoría no permitida: {respuesta['category']!r}.")

    estado = respuesta["status"]
    if estado not in ESTADOS_RESPUESTA:
        raise RespuestaInvalida(f"Estado no permitido: {estado!r}.")

    fuentes = respuesta["sources"]
    if not isinstance(fuentes, list) or not all(isinstance(f, str) for f in fuentes):
        raise RespuestaInvalida("'sources' debe ser una lista de textos.")
    invalidas = [f for f in fuentes if f not in FUENTES_VALIDAS]
    if invalidas:
        raise RespuestaInvalida(f"Fuentes no permitidas: {', '.join(invalidas)}.")
    if len(fuentes) != len(set(fuentes)):
        raise RespuestaInvalida("'sources' tiene elementos duplicados.")

    if estado == "resolved":
        if not es_texto_no_vacio(respuesta["answer"]):
            raise RespuestaInvalida("Estado resolved exige 'answer' con texto.")
        if respuesta["reason"] is not None:
            raise RespuestaInvalida("Estado resolved exige 'reason' en null.")
        if not fuentes:
            raise RespuestaInvalida("Estado resolved exige al menos una fuente.")
    else:  # needs_review
        if respuesta["answer"] is not None:
            raise RespuestaInvalida("Estado needs_review exige 'answer' en null.")
        if not es_texto_no_vacio(respuesta["reason"]):
            raise RespuestaInvalida("Estado needs_review exige 'reason' con una explicación.")


# ---------------------------------------------------------------------------
# Procesamiento
# ---------------------------------------------------------------------------

def ahora():
    return datetime.now().isoformat(timespec="seconds")


def registro_error(motivo, intentos):
    """Arma el registro que se guarda cuando una consulta queda en error."""
    return {
        "status": "error",
        "category": None,
        "answer": None,
        "reason": motivo,
        "sources": [],
        "intentos": intentos,
        "actualizado": ahora(),
    }


def debe_procesarse(registro_previo, max_intentos):
    """Decide si una consulta se envía en esta ejecución."""
    if registro_previo is None:
        return True, ""
    estado = registro_previo.get("status")
    if estado in ESTADOS_FINALES:
        return False, f"ya finalizada ({estado})"
    if registro_previo.get("intentos", 0) >= max_intentos:
        return False, f"alcanzó el máximo de {max_intentos} intentos; requiere revisión manual"
    return True, ""


def procesar_consulta(ruta_archivo, url, intentos_previos):
    """Procesa una consulta y devuelve el registro a guardar."""
    id_consulta = ruta_archivo.stem
    intentos = intentos_previos + 1

    try:
        pregunta = leer_consulta(ruta_archivo)
    except UnicodeDecodeError:
        return registro_error("El archivo no está en UTF-8.", intentos)
    except OSError as error:
        return registro_error(f"No se pudo leer el archivo: {error}", intentos)

    if not pregunta:
        # La consulta vacía no se envía a n8n.
        return registro_error("La consulta está vacía; no se envió a n8n.", intentos)

    try:
        respuesta = enviar_a_n8n(url, id_consulta, pregunta)
        validar_respuesta(respuesta, id_consulta)
    except RespuestaInvalida as error:
        return registro_error(f"Respuesta inválida de n8n: {error}", intentos)
    except WebhookError as error:  # n8n apagado, timeout, HTTP 4xx/5xx, JSON roto
        return registro_error(f"Fallo de comunicación con n8n: {error}", intentos)

    return {
        "status": respuesta["status"],
        "category": respuesta["category"],
        "answer": respuesta["answer"],
        "reason": respuesta["reason"],
        "sources": respuesta["sources"],
        "intentos": intentos,
        "actualizado": ahora(),
    }


def procesar_inbox(config):
    """Recorre el inbox una sola vez y devuelve un resumen de la ejecución."""
    estado = cargar_estado(config["state_file"])
    archivos = listar_consultas(config["inbox_dir"])
    resumen = {"resolved": 0, "needs_review": 0, "error": 0, "omitidas": 0}

    if not archivos:
        print("El inbox está vacío. No se enviaron solicitudes.")
        return resumen

    for ruta_archivo in archivos:
        id_consulta = ruta_archivo.stem
        previo = estado.get(id_consulta)
        procesar, motivo = debe_procesarse(previo, config["max_intentos"])
        if not procesar:
            print(f"[omitida]  {id_consulta}: {motivo}")
            resumen["omitidas"] += 1
            continue

        intentos_previos = previo.get("intentos", 0) if previo else 0
        registro = procesar_consulta(ruta_archivo, config["webhook_url"], intentos_previos)
        estado[id_consulta] = registro
        guardar_estado(config["state_file"], estado)  # se guarda tras cada consulta

        resumen[registro["status"]] += 1
        detalle = registro["reason"] if registro["status"] != "resolved" else registro["category"]
        print(f"[{registro['status']}] {id_consulta}: {detalle}")

    return resumen


def main():
    ruta_config = sys.argv[1] if len(sys.argv) > 1 else "config.json"
    try:
        config = cargar_configuracion(ruta_config)
        resumen = procesar_inbox(config)
    except ArchivoEstadoCorrupto as error:
        print(f"ERROR: archivo de estado corrupto. {error}")
        print("No se modificó el archivo. Revisalo o renombralo antes de volver a ejecutar.")
        return 2
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as error:
        print(f"ERROR de configuración: {error}")
        return 1

    print(
        f"\nResumen: {resumen['resolved']} resolved, {resumen['needs_review']} needs_review, "
        f"{resumen['error']} error, {resumen['omitidas']} omitidas."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
