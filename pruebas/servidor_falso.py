"""Servidor falso de n8n para probar respuestas que NO cumplen el contrato.

Uso (en una segunda terminal):
    python pruebas/servidor_falso.py

Después, en la otra terminal:
    python processor.py config_contrato.json

config_contrato.json apunta a este servidor (puerto 8765) y guarda el estado
aparte, en data/state_contrato.json. Cada solicitud recibe una respuesta inválida:
le falta 'category' y dice status resolved con answer vacío y sin fuentes.
El procesador debe registrar 'error' con un motivo comprensible.
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer

PUERTO = 8765


class ManejadorFalso(BaseHTTPRequestHandler):
    def do_POST(self):
        largo = int(self.headers.get("Content-Length", 0))
        datos = json.loads(self.rfile.read(largo) or b"{}")
        respuesta = {
            "id": datos.get("id"),
            "status": "resolved",
            "answer": "",
            "reason": None,
            "sources": [],
        }
        cuerpo = json.dumps(respuesta, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)


if __name__ == "__main__":
    print(f"Servidor falso escuchando en http://localhost:{PUERTO} (Ctrl+C para salir)")
    HTTPServer(("localhost", PUERTO), ManejadorFalso).serve_forever()
