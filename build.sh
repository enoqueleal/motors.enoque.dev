#!/usr/bin/env bash
# Gera a pasta dist/ trocando os marcadores __NOME__ pelos valores do anúncio.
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

rm -rf dist && mkdir -p dist
cp -R img video favicon.svg index.html error.html robots.txt sitemap.xml dist/

# Os valores vão por variável de ambiente (nunca interpolados no código Python)
python3 - dist/index.html dist/error.html dist/robots.txt dist/sitemap.xml <<'PY'
import os, re, sys
env = os.environ
for p in sys.argv[1:]:
    s = open(p, encoding="utf-8").read()
    if not env["GA_ID"].strip():
        s = re.sub(r"[ \t]*<!--GA-->.*?<!--/GA-->\n?", "", s, flags=re.S)
    for k in ("SITE_URL", "WHATSAPP", "CIDADE", "GA_ID", "LASTMOD"):
        s = s.replace(f"__{k}__", env[k].strip())
    open(p, "w", encoding="utf-8").write(s)
PY

if grep -rno "__[A-Z_]*__" dist --include="*.html" --include="*.txt" --include="*.xml"; then
  echo "Ainda há marcadores sem valor (acima)."; exit 1
fi
echo "dist/ gerado para $SITE_URL"
