# Governança NOC — do alerta ao indicador

Projetos de portfólio para sair do monitoramento puro e mostrar visão de
governança de TI: coletar os dados de incidentes, tratar e apresentar
indicadores (SLA, MTTR, tendência, top ofensores).

## Projeto 1 — Painel de governança no Power BI

Coleta o histórico de incidentes do Zabbix do laboratório pela API e gera
um CSV pronto para o Power BI.

```bash
# Base de exemplo (fictícia, 90 dias) para montar o painel
python3 gerar_base_exemplo.py

# Base real do lab (token só na variável de ambiente, nunca no repo)
ZABBIX_TOKEN=seu_token python3 coletar_incidentes.py
```

Colunas: `id, inicio, fim, duracao_min, host, problema, criticidade, reconhecido`.

### Medidas DAX sugeridas

```DAX
Total de incidentes = COUNTROWS(incidentes)

MTTR (min) = AVERAGE(incidentes[duracao_min])

Incidentes criticos =
CALCULATE([Total de incidentes],
    incidentes[criticidade] IN {"Alta", "Desastre"})

% reconhecidos =
DIVIDE(CALCULATE([Total de incidentes], incidentes[reconhecido] = "Sim"),
       [Total de incidentes])

Horas de indisponibilidade = SUM(incidentes[duracao_min]) / 60
```

### Layout do painel

1. **Visão geral** — cartões: total de incidentes, MTTR, % reconhecidos,
   horas de indisponibilidade; gráfico de incidentes por semana.
2. **Criticidade e hosts** — barras por criticidade, top 5 hosts e
   top 5 problemas.
3. **Padrão temporal** — incidentes por dia da semana x hora (mapa de
   calor) para enxergar janela crítica.

## Projeto 2 — Relatório mensal automatizado

`gerar_relatorio_mensal.py` lê o CSV de incidentes e gera um relatório
HTML autocontido (tema escuro, pronto para imprimir em PDF): KPIs do mês
com variação contra o mês anterior, barras por criticidade, top 5 hosts,
top 5 problemas, incidentes por semana e uma leitura automática do mês
(host que concentrou incidentes, problema mais recorrente, tendência).

```bash
python3 gerar_relatorio_mensal.py 2026-11            # base de exemplo
python3 gerar_relatorio_mensal.py 2026-11 dados/incidentes.csv  # base real do lab
```

Exemplo gerado: `relatorio-2026-11.html` (85 incidentes, MTTR 84,5 min).

## Projeto 3 — Análise de fadiga de alertas (em breve)

Estudo dos triggers que mais disparam e dos que se resolvem sozinhos em
poucos minutos, com sugestões de ajuste de threshold e dependência.

> Laboratório pessoal de estudos. Nenhum dado real de produção;
> a base de exemplo é fictícia.
