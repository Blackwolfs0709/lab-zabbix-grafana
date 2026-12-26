#!/usr/bin/env python3
"""Gera uma base de exemplo (ficticia) de 90 dias de incidentes.

Serve para montar e praticar o painel no Power BI enquanto o historico
real do lab ainda e pequeno. Nenhum dado real de producao.
Saida: dados/incidentes_exemplo.csv
"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)
SAIDA = Path(__file__).resolve().parent / "dados" / "incidentes_exemplo.csv"
HOSTS = ["servidor-web-01", "servidor-web-02", "banco-dados-01",
         "roteador-matriz", "firewall-01", "servidor-arquivos",
         "app-interno-01", "backup-01"]
PROBLEMAS = [
    ("CPU acima de 90% por 5 minutos", "Alta", 18),
    ("Zabbix agent is not available (for 5m)", "Alta", 14),
    ("Disco com menos de 15% livre", "Media", 12),
    ("Memoria acima de 85%", "Media", 11),
    ("Host indisponivel (ICMP)", "Desastre", 4),
    ("Servico HTTP nao responde", "Alta", 9),
    ("Latencia alta no link WAN", "Media", 8),
    ("Backup noturno falhou", "Alta", 5),
    ("Certificado SSL vence em 7 dias", "Aviso", 3),
    ("Fila de e-mails acima do limite", "Media", 6),
]
DURACAO = {"Desastre": (60, 300), "Alta": (20, 180),
           "Media": (10, 90), "Aviso": (5, 45)}


def main():
    fim = datetime.now().replace(minute=0, second=0, microsecond=0)
    inicio = fim - timedelta(days=90)
    linhas, atual, seq = [], inicio, 1000001
    while atual < fim:
        atual += timedelta(hours=random.expovariate(1 / 9))
        if atual >= fim:
            break
        problema, sev, _ = random.choices(
            PROBLEMAS, weights=[p[2] for p in PROBLEMAS])[0]
        dur = random.randint(*DURACAO[sev])
        linhas.append([
            seq, atual.strftime("%Y-%m-%d %H:%M:%S"),
            (atual + timedelta(minutes=dur)).strftime("%Y-%m-%d %H:%M:%S"),
            dur, random.choice(HOSTS), problema, sev,
            "Sim" if random.random() < 0.82 else "Nao",
        ])
        seq += 1
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    with SAIDA.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "inicio", "fim", "duracao_min", "host",
                    "problema", "criticidade", "reconhecido"])
        w.writerows(linhas)
    print(f"{len(linhas)} incidentes de exemplo salvos em {SAIDA}")


if __name__ == "__main__":
    main()
