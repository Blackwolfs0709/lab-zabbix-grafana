#!/usr/bin/env python3
"""Gera um dashboard do Grafana (JSON importavel) a partir do CSV de incidentes.

Uso:
  python3 gerar_dashboard_grafana.py                 # usa dados/incidentes_exemplo.csv
  python3 gerar_dashboard_grafana.py dados/incidentes.csv

Saida: grafana-governanca.json
Importe no Grafana em Dashboards > New > Import. Os paineis usam a fonte
TestData com os agregados embutidos, entao nao precisa instalar plugin.
"""
import csv
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
ENTRADA = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "dados" / "incidentes_exemplo.csv"
if not ENTRADA.is_absolute():
    ENTRADA = BASE / ENTRADA
SAIDA = BASE / "grafana-governanca.json"
DS = "${DS_TESTDATA}"


def painel(pid, titulo, tipo, x, y, w, h, csv_texto, extra=None):
    p = {
        "id": pid, "title": titulo, "type": tipo, "datasource": DS,
        "gridPos": {"x": x, "y": y, "w": w, "h": h},
        "targets": [{"refId": "A", "datasource": DS, "scenarioId": "csv_content",
                     "csvContent": csv_texto}],
        "options": {}, "fieldConfig": {"defaults": {}, "overrides": []},
    }
    if extra:
        p.update(extra)
    return p


def main():
    linhas = list(csv.DictReader(ENTRADA.open(encoding="utf-8")))
    if not linhas:
        raise SystemExit("CSV vazio: " + str(ENTRADA))
    total = len(linhas)
    duracoes = [float(l["duracao_min"]) for l in linhas if l["duracao_min"]]
    mttr = sum(duracoes) / len(duracoes) if duracoes else 0
    reconhecidos = sum(1 for l in linhas if l["reconhecido"] == "Sim")
    pct_rec = 100 * reconhecidos / total
    horas = sum(duracoes) / 60
    criticos = sum(1 for l in linhas if l["criticidade"] in ("Alta", "Desastre"))

    def stat(pid, titulo, valor, x, unidade=""):
        return painel(pid, titulo, "stat", x, 0, 6, 4,
                      f"valor\n{valor}",
                      {"fieldConfig": {"defaults": {"unit": unidade}, "overrides": []},
                       "options": {"reduceOptions": {"calcs": ["lastNotNull"]},
                                   "colorMode": "value", "graphMode": "none"}})

    por_crit = Counter(l["criticidade"] for l in linhas)
    ordem = ["Desastre", "Alta", "Media", "Aviso", "Informacao", "Nao classificado"]
    csv_crit = "criticidade,incidentes\n" + "\n".join(
        f"{c},{por_crit[c]}" for c in ordem if por_crit.get(c))
    top_hosts = Counter(l["host"] for l in linhas).most_common(5)
    csv_hosts = "host,incidentes\n" + "\n".join(f"{h},{n}" for h, n in top_hosts)
    top_prob = Counter(l["problema"] for l in linhas).most_common(5)
    csv_prob = "problema,incidentes\n" + "\n".join(
        f'"{p}",{n}' for p, n in top_prob)
    por_semana = Counter()
    for l in linhas:
        d = datetime.strptime(l["inicio"], "%Y-%m-%d %H:%M:%S")
        segunda = d.date().fromordinal(d.date().toordinal() - d.weekday())
        por_semana[segunda] += 1
    csv_semana = "time,incidentes\n" + "\n".join(
        f"{int(datetime(d.year, d.month, d.day).timestamp() * 1000)},{por_semana[d]}" for d in sorted(por_semana))

    bar = {"options": {"orientation": "horizontal", "showValue": "always"}}
    dashboard = {
        "title": "Governanca NOC - incidentes",
        "uid": "governanca-noc",
        "schemaVersion": 39, "version": 1, "refresh": "",
        "timezone": "America/Sao_Paulo",
        "tags": ["governanca", "noc", "lab"],
        "__inputs": [{
            "name": "DS_TESTDATA", "label": "TestData", "description": "",
            "type": "datasource", "pluginId": "grafana-testdata-datasource",
            "pluginName": "TestData",
        }],
        "panels": [
            stat(1, "Total de incidentes", total, 0),
            stat(2, "MTTR (min)", round(mttr, 1), 6),
            stat(3, "% reconhecidos", round(pct_rec, 1), 12, "percent"),
            stat(4, "Horas de indisponibilidade", round(horas, 1), 18),
            painel(5, "Incidentes criticos (Alta + Desastre)", "stat", 0, 4, 6, 4,
                   f"valor\n{criticos}",
                   {"options": {"reduceOptions": {"calcs": ["lastNotNull"]},
                                "colorMode": "value", "graphMode": "none"}}),
            painel(6, "Incidentes por semana", "timeseries", 6, 4, 18, 8, csv_semana),
            painel(7, "Incidentes por criticidade", "barchart", 0, 12, 8, 8, csv_crit, bar),
            painel(8, "Top 5 hosts", "barchart", 8, 12, 8, 8, csv_hosts, bar),
            painel(9, "Top 5 problemas", "barchart", 16, 12, 8, 8, csv_prob, bar),
        ],
    }
    SAIDA.write_text(json.dumps(dashboard, ensure_ascii=False, indent=2),
                     encoding="utf-8")
    print(f"Dashboard gerado de {total} incidentes: {SAIDA}")


if __name__ == "__main__":
    main()
