#!/usr/bin/env bash
# Gera a pasta dist/ do portal (home + uma página por carro) com tools/gerar.py.
# Valores: variáveis de ambiente (GitHub Actions) ou, para as que faltarem, o config.env local.
#   ./build.sh                      usa o config.env, se existir
#   CONFIG=/dev/null ./build.sh     só variáveis de ambiente (CI, testes)
set -euo pipefail
cd "$(dirname "$0")"

KEYS="APP_DOMAIN SITE_URL WHATSAPP CIDADE GA_ID"
CONFIG="${CONFIG:-config.env}"
if [ -f "$CONFIG" ] || [ "$CONFIG" = /dev/null ]; then
  # O config.env é um arquivo bash; o que já veio do ambiente tem prioridade
  for k in $KEYS; do [ -n "${!k:-}" ] && eval "SALVO_$k=\"\${$k}\""; done
  # shellcheck disable=SC1091
  source "$CONFIG"
  for k in $KEYS; do s="SALVO_$k"; [ -n "${!s:-}" ] && eval "$k=\"\${$s}\""; done
fi
: "${SITE_URL:=https://${APP_DOMAIN:?Falta APP_DOMAIN}}"
for v in WHATSAPP CIDADE; do
  [ -n "${!v:-}" ] || { echo "Falta $v (config.env ou variável de ambiente)"; exit 1; }
done
export SITE_URL WHATSAPP CIDADE GA_ID="${GA_ID:-}" LASTMOD="$(date +%Y-%m-%d)"

# Home, páginas dos carros, sitemap e página de erro, a partir de carros/*/ e modelos/.
# Os valores vão por variável de ambiente (nunca interpolados no código Python). Falha em qualquer erro de dados.
python3 tools/gerar.py dist
echo "dist/ gerado para $SITE_URL"
