#!/usr/bin/env python3
"""Análise de fadiga de alertas (Projeto 3 - governança NOC).

Le o CSV de incidentes e identifica quais alertas mais cansam a equipe:
os que disparam toda hora, se resolvem sozinhos em minutos, ninguém
reconhece e voltam no mesmo dia (flapping). Para cada par host+problema
calcula um índice de ruído de 0 a 100 e sugere a ação de governança:
ajustar threshold, criar dependência, agrupar, baixar severidade ou
investigar causa raiz.

Uso:
    python3 analisar_fadiga_alertas.py                  # base de exemplo
    python3 analisar_fadiga_alertas.py dados/incidentes.csv

Saídas: fadiga-alertas.html (relatório) e fadiga-alertas.csv (ranking).
"""
import csv
import html
import os
import sys
from collections import defaultdict
from datetime import datetime


def carregar(caminho):
    with open(caminho, newline="", encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    for l in linhas:
        l["inicio_dt"] = datetime.strptime(l["inicio"], "%Y-%m-%d %H:%M:%S")
        l["duracao_min"] = float(l["duracao_min"] or 0)
    return sorted(linhas, key=lambda l: l["inicio_dt"])


def analisar(linhas):
    grupos = defaultdict(list)
    for l in linhas:
        grupos[(l["host"], l["problema"])].append(l)
    total = len(linhas)
    ranking = []
    for (host, problema), itens in grupos.items():
        qtd = len(itens)
        curtos = sum(1 for i in itens if i["duracao_min"] <= 15) / qtd * 100
        nao_reconhecidos = sum(1 for i in itens if i["reconhecido"] != "Sim") / qtd * 100
        repeticoes = sum(
            1 for a, b in zip(itens, itens[1:])
            if (b["inicio_dt"] - a["inicio_dt"]).total_seconds() < 86400
        )
        flapping = repeticoes / max(qtd - 1, 1) * 100
        madrugada = sum(1 for i in itens if i["inicio_dt"].hour < 6) / qtd * 100
        participacao = qtd / total * 100
        # Índice de ruído: frequência pesa mais, depois autorresolução,
        # flapping e falta de reconhecimento.
        # Volume manda: os demais fatores so pesam cheio a partir de
        # 5 ocorrencias, senao um alerta unico e curto lideraria o ranking.
        peso = min(1, qtd / 5)
        ruido = min(100, participacao * 5 + (curtos * 0.2 + flapping * 0.15
                    + nao_reconhecidos * 0.1) * peso)
        if curtos >= 50:
            ação = "Aumentar a janela de avaliação da trigger (ex.: média de 10 min) ou histerese: metade se resolve sozinha em até 15 min."
        elif flapping >= 20 and qtd >= 5:
            ação = "Flapping: criar dependência entre triggers ou agrupar notificações do mesmo host."
        elif nao_reconhecidos >= 30 and qtd >= 5:
            ação = "Ninguém reconhece: revisar severidade e roteamento; talvez não deva acordar a equipe."
        elif participacao >= 4:
            ação = "Alto volume: investigar causa raiz no host antes de mexer na trigger."
        else:
            ação = "Monitorar: ruído dentro do aceitável por enquanto."
        ranking.append({
            "host": host, "problema": problema, "ocorrencias": qtd,
            "participacao_pct": round(participacao, 1),
            "curtos_pct": round(curtos, 1),
            "nao_reconhecidos_pct": round(nao_reconhecidos, 1),
            "flapping_pct": round(flapping, 1),
            "madrugada_pct": round(madrugada, 1),
            "indice_ruido": round(ruido, 1),
            "acao_sugerida": ação,
        })
    return sorted(ranking, key=lambda r: r["indice_ruido"], reverse=True)


def gerar_html(ranking, total):
    def num(v):
        return str(v).replace(".", ",")

    linhas = []
    for r in ranking[:12]:
        cor = "#e57373" if r["indice_ruido"] >= 50 else "#ffb74d" if r["indice_ruido"] >= 30 else "#4db6ac"
        linhas.append(
            f"<tr><td><b>{html.escape(r['host'])}</b><br><span class='sub'>{html.escape(r['problema'])}</span></td>"
            f"<td>{r['ocorrencias']}</td><td>{num(r['participacao_pct'])}%</td>"
            f"<td>{num(r['curtos_pct'])}%</td><td>{num(r['flapping_pct'])}%</td>"
            f"<td>{num(r['nao_reconhecidos_pct'])}%</td>"
            f"<td><span class='ruído' style='background:{cor}'>{num(r['indice_ruido'])}</span></td>"
            f"<td class='ação'>{html.escape(r['acao_sugerida'])}</td></tr>"
        )
    top = ranking[0]
    pagina = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>Fadiga de alertas - governança NOC</title>
<style>
  body {{ background:#0f2a30; color:#e8f1f2; font-family:system-ui,sans-serif; margin:0; padding:32px; }}
  h1 {{ margin:0; font-size:30px; }} .sub {{ color:#9fc3c9; }}
  p.resumo {{ color:#cfe6ea; max-width:900px; line-height:1.6; }}
  table {{ width:100%; border-collapse:collapse; background:#173a42; border-radius:12px; overflow:hidden; font-size:14px; }}
  th, td {{ padding:10px 12px; text-align:left; vertical-align:top; }}
  th {{ color:#9fc3c9; text-transform:uppercase; font-size:12px; letter-spacing:.05em; }}
  tr:nth-child(even) td {{ background:#14323a; }}
  .ruído {{ color:#10222a; font-weight:700; border-radius:8px; padding:2px 8px; }}
  .ação {{ color:#cfe6ea; max-width:340px; line-height:1.45; }}
  footer {{ color:#9fc3c9; font-size:12px; margin-top:20px; }}
  @média print {{ body {{ background:#fff; color:#111; }} table {{ background:#eef4f5; }} }}
</style></head><body>
<h1>Fadiga de alertas</h1>
<p class="sub">{total} incidentes analisados · índice de ruído 0-100 por par host + problema</p>
<p class="resumo">O alerta mais ruidoso é <b>{html.escape(top['problema'])}</b> em
<b>{html.escape(top['host'])}</b>: {top['ocorrencias']} ocorrências
({num(top['participacao_pct'])}% do volume), índice de ruído {num(top['indice_ruido'])}.
A ação sugerida para ele: {html.escape(top['acao_sugerida'])}</p>
<table>
<tr><th>Host / problema</th><th>Ocorr.</th><th>% volume</th><th>Curtos ≤15min</th>
<th>Flapping &lt;24h</th><th>Não reconhecidos</th><th>Ruído</th><th>Ação sugerida</th></tr>
{''.join(linhas)}
</table>
<footer>Governança NOC - laboratório pessoal. Dados de exemplo quando gerado da base fictícia.
Curtos = autorresolvidos em até 15 min; flapping = repetição em menos de 24 h.</footer>
</body></html>"""
    with open("fadiga-alertas.html", "w", encoding="utf-8") as f:
        f.write(pagina)


if __name__ == "__main__":
    padrao = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "dados", "incidentes_exemplo.csv")
    caminho = sys.argv[1] if len(sys.argv) > 1 else padrao
    linhas = carregar(caminho)
    ranking = analisar(linhas)
    with open("fadiga-alertas.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(ranking[0].keys()))
        w.writeheader()
        w.writerows(ranking)
    gerar_html(ranking, len(linhas))
    top = ranking[0]
    print(f"{len(linhas)} incidentes, {len(ranking)} pares host+problema.")
    print(f"Mais ruidoso: {top['host']} / {top['problema']} "
          f"({top['ocorrencias']}x, ruído {top['indice_ruido']})")
    print("Gerados: fadiga-alertas.html e fadiga-alertas.csv")
