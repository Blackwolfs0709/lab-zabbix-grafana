#!/usr/bin/env bash
# check-rede.sh — checagem simples de rede para laboratório NOC
# Uso: ./check-rede.sh [host] [porta...]
# Exemplo: ./check-rede.sh 192.168.0.1 80 443
# Sem argumentos, testa o roteador de casa e as portas do lab Zabbix/Grafana no notebook.

HOST="${1:-192.168.0.1}"
shift 2>/dev/null || true
PORTAS=("$@")
if [ ${#PORTAS[@]} -eq 0 ]; then
  PORTAS=(80)
fi

echo "== Ping (ICMP) em $HOST =="
# ICMP é o protocolo do ping: testa se o host responde na camada 3 (rede/IP).
# Não usa porta — porta é conceito de TCP/UDP, camada 4 (transporte).
if ping -c 3 -W 2 "$HOST"; then
  echo "OK: $HOST responde ao ping"
else
  echo "FALHA: $HOST não respondeu ao ping (host desligado, firewall ou rede fora?)"
fi

echo
echo "== Portas TCP em $HOST =="
for porta in "${PORTAS[@]}"; do
  # /dev/tcp é um recurso do bash: tenta abrir uma conexão TCP sem instalar nada.
  if timeout 3 bash -c "cat < /dev/null > /dev/tcp/$HOST/$porta" 2>/dev/null; then
    echo "OK: porta $porta/TCP aberta em $HOST"
  else
    echo "FECHADA/SEM RESPOSTA: porta $porta/TCP em $HOST"
  fi
done

echo
echo "Leitura rápida:"
echo "- Ping OK + porta fechada = host vivo, serviço parado ou filtrado."
echo "- Ping falhando + porta aberta = ICMP bloqueado, mas o serviço responde."
echo "- Os dois falhando = conferir cabo/Wi-Fi, IP certo e se o host está ligado."
