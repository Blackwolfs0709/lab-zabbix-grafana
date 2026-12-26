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

### Painel no Grafana (alternativa sem Power BI)

Rodar `python3 gerar_dashboard_grafana.py` gera `grafana-governanca.json` a partir do CSV de incidentes. Para importar no Grafana, acesse **Dashboards > New > Import**, selecione o arquivo `grafana-governanca.json` e confirme a importação.

O painel traz painéis de total de incidentes, MTTR, % reconhecidos, horas de indisponibilidade, incidentes críticos, incidentes por semana, distribuição por criticidade, top hosts e top problemas.

Ele usa a fonte de dados **TestData**, com os agregados embutidos no próprio JSON, sem necessidade de plugin adicional.

## Projeto 2 — Relatório mensal automatizado (em breve)

Script que gera o relatório mensal de operação do lab (uptime,
incidentes, SLA, top problemas) em HTML/PDF, sem trabalho manual.

## Projeto 3 — Análise de fadiga de alertas (em breve)

Estudo dos triggers que mais disparam e dos que se resolvem sozinhos em
poucos minutos, com sugestões de ajuste de threshold e dependência.

> Laboratório pessoal de estudos. Nenhum dado real de produção;
> a base de exemplo é fictícia.
