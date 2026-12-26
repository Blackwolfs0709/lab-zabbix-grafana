#!/usr/bin/env python3
"""Gera o relatório mensal de operação do NOC em HTML (Projeto 2 - governança).

Le o CSV de incidentes (o mêsmo do coletar_incidentes.py) e produz um
relatório HTML autocontido, pronto para abrir no navegador ou imprimir
em PDF: KPIs do mês, comparação com o mês anterior, criticidade,
top hosts, top problemas, distribuição por semana e leitura automática.

Uso:
    python3 gerar_relatório_mensal.py                 # mês mais recente da base
    python3 gerar_relatório_mensal.py 2026-11         # mês específico
    python3 gerar_relatório_mensal.py 2026-11 dados/incidentes.csv

Saída: relatório-AAAA-MM.html na pasta atual.
"""
import csv
import html
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho",
         "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
ORDEM_CRIT = ["Desastre", "Alta", "Media", "Aviso", "Informação"]


def carregar(caminho):
    with open(caminho, newline="", encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    for l in linhas:
        l["inicio_dt"] = datetime.strptime(l["inicio"], "%Y-%m-%d %H:%M:%S")
        l["duracao_min"] = float(l["duracao_min"] or 0)
    return linhas


def resumo(linhas):
    total = len(linhas)
    if not total:
        return {"total": 0, "mttr": 0, "horas": 0, "criticos": 0, "reconhecidos": 0}
    return {
        "total": total,
        "mttr": sum(l["duracao_min"] for l in linhas) / total,
        "horas": sum(l["duracao_min"] for l in linhas) / 60,
        "criticos": sum(1 for l in linhas if l["criticidade"] in ("Alta", "Desastre")),
        "reconhecidos": sum(1 for l in linhas if l["reconhecido"] == "Sim") / total * 100,
    }


def variacao(atual, anterior):
    if not anterior:
        return ""
    pct = (atual - anterior) / anterior * 100
    seta = "▲" if pct > 0 else "▼" if pct < 0 else "■"
    return f'{seta} {abs(pct):.1f}% vs mês anterior'.replace(".", ",")


def barras(contagem, total, cor="#00acc1"):
    maior = max(contagem.values()) if contagem else 1
    linhas = []
    for nome, qtd in contagem.items():
        pct = qtd / total * 100 if total else 0
        largura = qtd / maior * 100
        linhas.append(
            f'<div class="linha"><span class="rotulo">{html.escape(nome)}</span>'
            f'<span class="trilho"><span class="barra" style="width:{largura:.1f}%;background:{cor}"></span></span>'
            f'<span class="valor">{qtd} ({pct:.1f}%)</span></div>'.replace(".", ",", 1)
        )
    return "\n".join(linhas)


def gerar(mês_alvo, caminho_csv):
    todas = carregar(caminho_csv)
    ano, mês = mês_alvo
    atual = [l for l in todas if (l["inicio_dt"].year, l["inicio_dt"].month) == (ano, mês)]
    ano_ant, mês_ant = (ano - 1, 12) if mês == 1 else (ano, mês - 1)
    anterior = [l for l in todas if (l["inicio_dt"].year, l["inicio_dt"].month) == (ano_ant, mês_ant)]
    if not atual:
        sys.exit(f"Nenhum incidente em {ano}-{mês:02d} na base {caminho_csv}.")
    r, ra = resumo(atual), resumo(anterior)

    crit = Counter(l["criticidade"] for l in atual)
    crit_ord = {c: crit[c] for c in ORDEM_CRIT if crit[c]}
    hosts = dict(Counter(l["host"] for l in atual).most_common(5))
    problemas = dict(Counter(l["problema"] for l in atual).most_common(5))
    semanas = Counter()
    for l in atual:
        dia = l["inicio_dt"].day
        semanas[f"Semana {(dia - 1) // 7 + 1}"] += 1
    semanas = {k: semanas[k] for k in sorted(semanas)}

    top_host, top_host_qtd = Counter(l["host"] for l in atual).most_common(1)[0]
    top_prob, top_prob_qtd = Counter(l["problema"] for l in atual).most_common(1)[0]
    leitura = [
        f"O host <b>{html.escape(top_host)}</b> concentrou {top_host_qtd} incidentes "
        f"({top_host_qtd / r['total'] * 100:.1f}% do mês) e merece investigação de causa raiz.".replace(".", ",", 1),
        f"O problema mais recorrente foi <b>{html.escape(top_prob)}</b>, com {top_prob_qtd} ocorrências.",
        f"{r['criticos']} incidentes foram de criticidade Alta ou Desastre "
        f"({r['criticos'] / r['total'] * 100:.1f}% do total).".replace(".", ",", 1),
    ]
    if anterior:
        dif = r["total"] - ra["total"]
        leitura.append(
            f"O volume {'subiu' if dif > 0 else 'caiu' if dif < 0 else 'ficou igual'} "
            f"em relação a {MESES[mês_ant - 1]} ({ra['total']} → {r['total']} incidentes) "
            f"e o MTTR foi de {ra['mttr']:.1f} para {r['mttr']:.1f} minutos".replace(".", ",") + "."
        )

    def num(v, casas=1):
        return f"{v:.{casas}f}".replace(".", ",")

    cartoes = [
        ("Total de incidentes", str(r["total"]), variacao(r["total"], ra["total"])),
        ("MTTR (min)", num(r["mttr"]), variacao(r["mttr"], ra["mttr"])),
        ("Horas de indisponibilidade", num(r["horas"]), variacao(r["horas"], ra["horas"])),
        ("% reconhecidos", num(r["reconhecidos"]) + "%", variacao(r["reconhecidos"], ra["reconhecidos"])),
    ]
    cartoes_html = "\n".join(
        f'<div class="cartao"><div class="cartao-rotulo">{rot}</div>'
        f'<div class="cartao-valor">{val}</div><div class="cartao-var">{var}</div></div>'
        for rot, val, var in cartoes
    )
    leitura_html = "\n".join(f"<li>{item}</li>" for item in leitura)
    titulo_mês = f"{MESES[mês - 1]} de {ano}"

    pagina = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>Relatório mensal do NOC - {titulo_mês}</title>
<style>
  body {{ background:#0f2a30; color:#e8f1f2; font-family:system-ui,sans-serif; margin:0; padding:32px; }}
  h1 {{ margin:0; font-size:30px; }} .sub {{ color:#9fc3c9; margin:4px 0 24px; }}
  .cartoes {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:16px; }}
  .cartao {{ background:#173a42; border-radius:12px; padding:18px; }}
  .cartao-rotulo {{ color:#9fc3c9; font-size:13px; text-transform:uppercase; letter-spacing:.05em; }}
  .cartao-valor {{ font-size:34px; font-weight:700; margin:6px 0 2px; }}
  .cartao-var {{ color:#7fd4de; font-size:13px; min-height:16px; }}
  .grade {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:16px; margin-top:16px; }}
  .painel {{ background:#173a42; border-radius:12px; padding:18px; }}
  .painel h2 {{ margin:0 0 14px; font-size:16px; }}
  .linha {{ display:flex; align-items:center; gap:10px; margin:8px 0; font-size:14px; }}
  .rotulo {{ width:38%; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
  .trilho {{ flex:1; background:#0f2a30; border-radius:6px; height:14px; }}
  .barra {{ display:block; height:100%; border-radius:6px; }}
  .valor {{ width:84px; text-align:right; color:#cfe6ea; }}
  ul {{ margin:0; padding-left:18px; line-height:1.6; }}
  footer {{ color:#9fc3c9; font-size:12px; margin-top:24px; }}
  @media print {{ body {{ background:#fff; color:#111; }} .cartao,.painel {{ background:#eef4f5; }} }}
</style></head><body>
<h1>Relatório mensal do NOC</h1>
<p class="sub">{titulo_mês} · {r['total']} incidentes · gerado automáticamente a partir do CSV de incidentes</p>
<div class="cartoes">{cartoes_html}</div>
<div class="grade">
  <div class="painel"><h2>Incidentes por criticidade</h2>{barras(crit_ord, r['total'], '#e57373')}</div>
  <div class="painel"><h2>Top 5 hosts</h2>{barras(hosts, r['total'])}</div>
  <div class="painel"><h2>Top 5 problemas</h2>{barras(problemas, r['total'], '#ba68c8')}</div>
  <div class="painel"><h2>Incidentes por semana do mês</h2>{barras(semanas, r['total'], '#4db6ac')}</div>
</div>
<div class="painel" style="margin-top:16px"><h2>Leitura do mês</h2><ul>{leitura_html}</ul></div>
<footer>Governança NOC - laboratório pessoal. Dados de exemplo quando gerado da base fictícia.</footer>
</body></html>"""

    saida = f"relatorio-{ano}-{mês:02d}.html"
    with open(saida, "w", encoding="utf-8") as f:
        f.write(pagina)
    print(f"Relatório gerado: {saida} ({r['total']} incidentes em {titulo_mês})")
    return saida


if __name__ == "__main__":
    args = sys.argv[1:]
    csv_padrao = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "dados", "incidentes_exemplo.csv")
    caminho = args[1] if len(args) > 1 else csv_padrao
    if args and len(args[0]) == 7:
        ano, mês = int(args[0][:4]), int(args[0][5:7])
    else:
        todas = carregar(caminho)
        ultimo = max(l["inicio_dt"] for l in todas)
        ano, mês = ultimo.year, ultimo.month
    gerar((ano, mês), caminho)
