# Lab Zabbix + Grafana

Laboratório pessoal de monitoramento e observabilidade, montado para estudar
administração de Zabbix e criação de dashboards no Grafana — habilidades que
complementam minha atuação em NOC.

## O que tem aqui

- **Zabbix Server 7.0** + PostgreSQL 16, em Docker Compose
- **Zabbix Agent 2** monitorando meu próprio notebook (host `notebook-yago`),
  com o template *Linux by Zabbix agent*
- **Item e trigger próprios**: carga de CPU por núcleo
  (`system.cpu.load[percpu,avg1]`) com alerta de CPU sobrecarregada
- **Item customizado de consumo da bateria em watts**, lendo
  `/sys/class/power_supply/BAT0/power_now` com pré-processamento
  (conversão de µW para W)
- **Grafana** com dashboard próprio: CPU, memória disponível, consumo da
  bateria, uptime e painel de problemas do Zabbix
- **Notificação por e-mail** via Gmail (SMTP), filtrada apenas para
  severidades **High** e **Disaster**, com mensagem de recuperação
- **Segundo host: roteador de casa** (ZTE, 192.168.0.1) monitorado via template *ICMP Ping* (simple checks): disponibilidade, perda de pacotes e tempo de resposta
- **Template próprio** (`Template Yago - Notebook`) com os itens customizados e a trigger de CPU, vinculado ao host do notebook. Inclui a regra de descoberta "Descoberta de sistemas de arquivos" (`vfs.fs.discovery`, filtro só para a raiz `/`), com protótipos de item de espaço livre (bytes e %) e protótipo de trigger de aviso abaixo de 15% livre; o item descoberto já coleta o espaço livre da raiz. O arquivo exportado está em `templates/template-yago-notebook.yaml` e pode ser importado em Data collection > Templates > Import.
- **Monitoramento web**: item HTTP agent que verifica a cada 5 min se a página do repositório no GitHub responde 200 (preprocessing por regex extraindo o código HTTP dos headers), com trigger Warning "Repositório do lab inacessível no GitHub" se o status for diferente de 200
- **Macro**: `{$DISCO_LIVRE_MIN}` no template, usada na trigger prototype de disco (limiar configurável por host)
- **Dependência entre triggers**: o alerta de GitHub inacessível depende do roteador estar respondendo ao ping (evita tempestade de alertas)
- **Manutenção programada**: diária 03:00-04:00 para o notebook (com coleta de dados, sem alertas)
- **Escalação de alerta**: action de e-mail reenvia após 30 min se o problema High/Disaster continuar
- **Item calculado**: "Disco usado (%)" derivado do espaço livre descoberto via LLD
- **Usuário somente leitura**: usuário `noc` (grupo NOC somente leitura, permissão Read nos hosts)
- **Tags e inventário**: tags de ambiente/criticidade nos hosts e inventário do notebook
- **Serviço e SLA**: serviço "Lab no ar" com SLA de 99% (semanal, 24x7), alimentado por triggers etiquetadas `scope=lab`
- **Dashboards Grafana**: dois dashboards separados, "Infraestrutura física" (hardware) e "Operação e SLA" (status HTTP, problemas, disco e SLA em 100%), com regra de alerta do Grafana para disco abaixo de 15%
## Dashboard

![Dashboard Notebook do Yago no Grafana](docs/dashboard-grafana.png)

![Dashboard Operação e SLA](docs/dashboard-operacao-sla.png)

### Tabela multi-métrica (dashboard "Operação e SLA")

Painel de tabela em largura total que cruza três itens do Zabbix numa única visão por minuto: carga da CPU por núcleo (1 min), espaço livre em `/` (%) e consumo da bateria (W).

- As três queries usam `groupBy(1m, avg)` para alinhar séries coletadas em intervalos diferentes nos mesmos timestamps de minuto.
- O disco é coletado a cada ~5 minutos, por isso a coluna aparece só nesses minutos — sem preenchimento artificial de valores.
- Bateria em 0 W = notebook ligado na tomada.
- Fuso do dashboard fixado em America/Sao_Paulo.

![Tabela multi-métrica no Grafana](docs/grafana-tabela-multi-metrica.png)

## Registro de acionamento (protótipo)

O protótipo em [`registro-acionamento/index.html`](registro-acionamento/index.html) é uma página local que lista alertas (horário, criticidade, host e problema), permite selecionar a equipe acionada e o analista que tratou o caso e gera o template de registro para WhatsApp, com botão de copiar. A página busca os problemas ativos na API do Zabbix do lab (`problem.get` + `trigger.get`); sem token, ela mostra alertas fictícios. Para usar de verdade, rode `python3 registro-acionamento/servidor.py`, abra http://localhost:8090 e cole o token da API na página (o token não fica salvo no repositório).

## Como subir o ambiente

Pré-requisito: Docker com Compose.

```bash
docker compose up -d
```

- Zabbix: http://localhost:8080
- Grafana: http://localhost:3000

## Contexto

Trabalho com NOC/monitoramento (alertas, priorização, escalonamento e
janelas de manutenção no Zabbix 3/5/7). Este laboratório é onde pratico a
parte de administração — templates, triggers e dashboards — sem tocar em
produção.

## Próximos passos

- [x] Adicionar o roteador de casa como segundo host (ping/portas)
- [x] Criar um template próprio a partir dos itens customizados
- [x] Explorar LLD (descoberta de baixo nível)

## Dashboards Grafana (JSON)

Os JSONs exportados dos dois dashboards estão na pasta `grafana/`:

- `grafana/infraestrutura-fisica.json` — dashboard "Infraestrutura física"
- `grafana/operacao-e-sla.json` — dashboard "Operação e SLA"

Para importar um deles no Grafana, acesse **Dashboards > New > Import**, envie o arquivo JSON desejado (ou cole o conteúdo dele) e confirme a importação, selecionando a fonte de dados do Zabbix quando solicitado.

## Scripts

### `scripts/check-rede.sh`
Checagem rápida de rede em Shell: ping (ICMP) em um host e teste de portas TCP, com leitura do resultado (host vivo x serviço no ar). Uso: `./check-rede.sh [host] [porta...]` — sem argumentos, testa o roteador da rede local. Feito para acompanhar o lab: é a versão manual do que o Zabbix faz automaticamente no host `roteador-casa`.
