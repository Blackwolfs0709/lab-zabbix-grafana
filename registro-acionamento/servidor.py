#!/usr/bin/env python3
"""Servidor local do registro de acionamento.

Serve a pagina (index.html) e faz proxy de /api para a API do Zabbix do lab,
evitando bloqueio de CORS do navegador. O token e digitado na pagina e so
passa pelo proxy; nada fica salvo aqui.

Uso:  python3 servidor.py
Depois abra http://localhost:8090 e cole o token da API do seu Zabbix.
Para outro endereco do Zabbix: ZABBIX_URL=http://host:8080/api_jsonrpc.php python3 servidor.py
"""
import os
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ZABBIX_URL = os.environ.get("ZABBIX_URL", "http://localhost:8080/api_jsonrpc.php")
PASTA = Path(__file__).resolve().parent


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PASTA), **kwargs)

    def do_POST(self):
        if self.path != "/api":
            self.send_error(404)
            return
        corpo = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        req = urllib.request.Request(
            ZABBIX_URL,
            data=corpo,
            headers={
                "Content-Type": "application/json",
                "Authorization": self.headers.get("Authorization", ""),
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                dados = resp.read()
                self.send_response(resp.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(dados)))
                self.end_headers()
                self.wfile.write(dados)
        except Exception as exc:  # Zabbix fora do ar, URL errada etc.
            msg = ('{"jsonrpc":"2.0","error":{"message":"proxy",'
                   '"data":"Nao consegui falar com o Zabbix em '
                   + ZABBIX_URL + ': ' + str(exc) + '"},"id":1}').encode()
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)


if __name__ == "__main__":
    print("Registro de acionamento em http://localhost:8090")
    print("API do Zabbix (proxy):", ZABBIX_URL)
    ThreadingHTTPServer(("127.0.0.1", 8090), Handler).serve_forever()
