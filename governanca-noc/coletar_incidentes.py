#!/usr/bin/env python3
"""Coleta o historico de incidentes do Zabbix (lab) e gera um CSV para o Power BI.

Uso:
  ZABBIX_TOKEN=seu_token python3 coletar_incidentes.py
  ZABBIX_URL=http://localhost:8080/api_jsonrpc.php ZABBIX_TOKEN=... python3 coletar_incidentes.py

O token nunca fica salvo no repositorio: ele vem da variavel de ambiente.
Saida: dados/incidentes.csv
"""
import csv
import json
import os
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

URL = os.environ.get("ZABBIX_URL", "http://localhost:8080/api_jsonrpc.php")
TOKEN = os.environ.get("ZABBIX_TOKEN", "")
SAIDA = Path(__file__).resolve().parent / "dados" / "incidentes.csv"
SEVERIDADE = {0: "Nao classificado", 1: "Informacao", 2: "Aviso",
              3: "Media", 4: "Alta", 5: "Desastre"}


def rpc(metodo, params):
    req = urllib.request.Request(
        URL,
        data=json.dumps({"jsonrpc": "2.0", "method": metodo,
                         "params": params, "id": 1}).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + TOKEN},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        corpo = json.loads(resp.read())
    if "error" in corpo:
        raise SystemExit("Erro da API: " + str(corpo["error"]))
    return corpo["result"]


def fmt(clock):
    return datetime.fromtimestamp(int(clock)).strftime("%Y-%m-%d %H:%M:%S")


def main():
    if not TOKEN:
        raise SystemExit("Defina ZABBIX_TOKEN com o token da API do seu lab.")
    eventos = rpc("event.get", {
        "output": ["eventid", "clock", "name", "severity", "acknowledged",
                   "r_eventid", "objectid"],
        "source": 0, "object": 0, "value": 1,
        "sortfield": ["clock"], "sortorder": "ASC",
    })
    if not eventos:
        print("Nenhum incidente no historico ainda.")
        return
    triggers = rpc("trigger.get", {
        "output": ["triggerid"],
        "triggerids": sorted({e["objectid"] for e in eventos}),
        "selectHosts": ["host", "name"],
    })
    host_por_trigger = {
        t["triggerid"]: (t["hosts"][0]["name"] or t["hosts"][0]["host"])
        if t.get("hosts") else "(host)"
        for t in triggers
    }
    recuperacao = {}
    r_ids = [e["r_eventid"] for e in eventos if e.get("r_eventid") not in (None, "0")]
    if r_ids:
        for ev in rpc("event.get", {"output": ["eventid", "clock"],
                                    "eventids": r_ids}):
            recuperacao[ev["eventid"]] = int(ev["clock"])

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    with SAIDA.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "inicio", "fim", "duracao_min", "host",
                    "problema", "criticidade", "reconhecido"])
        for e in eventos:
            inicio = int(e["clock"])
            fim = recuperacao.get(e.get("r_eventid"))
            w.writerow([
                e["eventid"], fmt(inicio), fmt(fim) if fim else "",
                round((fim - inicio) / 60, 1) if fim else "",
                host_por_trigger.get(e["objectid"], "(host)"),
                e["name"], SEVERIDADE.get(int(e["severity"]), e["severity"]),
                "Sim" if e["acknowledged"] == "1" else "Nao",
            ])
    print(f"{len(eventos)} incidente(s) salvos em {SAIDA}")


if __name__ == "__main__":
    main()
