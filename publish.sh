#!/usr/bin/env bash
# Envia a dist/ ao bucket do anúncio e limpa o cache do CloudFront.
# Bucket e distribuição vêm das saídas da stack. Precisa de credenciais da AWS (no CI: OIDC).
#   ./build.sh && ./publish.sh
set -euo pipefail
cd "$(dirname "$0")"
STACK="${STACK:-landing-audi-a3-1-8t-a-venda-f96239}"
REGION="${REGION:-sa-east-1}"
[ -f dist/index.html ] || { echo "Gere a dist/ antes: ./build.sh"; exit 1; }

out() { aws cloudformation describe-stacks --region "$REGION" --stack-name "$STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }
BUCKET="$(out NomeDoBucket)"; CLOUDFRONT_ID="$(out CloudFrontId)"
[ -n "$BUCKET" ] && [ -n "$CLOUDFRONT_ID" ] || { echo "Saídas NomeDoBucket/CloudFrontId não encontradas na stack $STACK"; exit 1; }

# Fotos e vídeos dos carros: cache longo. HTML, assets/, XML e TXT: 5 min. Favicon: 1 dia.
# O bucket fica igual à dist/ (--delete), inclusive apagando as pastas img/ e video/ antigas da raiz.
LONGO="public, max-age=31536000, immutable"; CURTO="public, max-age=300"
aws s3 sync dist "s3://$BUCKET" --delete --exclude "*" --include "carros/*/img/*" --cache-control "$LONGO"
aws s3 sync dist "s3://$BUCKET" --delete --exclude "*" --include "carros/*/video/*" --content-type "video/mp4" --cache-control "$LONGO"
aws s3 sync dist "s3://$BUCKET" --delete --exclude "carros/*/img/*" --exclude "carros/*/video/*" --cache-control "$CURTO"
# Content-Type exato (o sync adivinha pela extensão, sem charset)
while IFS= read -r f; do
  aws s3 cp "dist/$f" "s3://$BUCKET/$f" --content-type "text/html; charset=utf-8" --cache-control "$CURTO" --only-show-errors
done < <(cd dist && find . -name "*.html" | sed 's#^\./##')
for f in dist/assets/*.css; do aws s3 cp "$f" "s3://$BUCKET/${f#dist/}" --content-type "text/css; charset=utf-8" --cache-control "$CURTO" --only-show-errors; done
for f in dist/assets/*.js; do aws s3 cp "$f" "s3://$BUCKET/${f#dist/}" --content-type "text/javascript; charset=utf-8" --cache-control "$CURTO" --only-show-errors; done
aws s3 cp dist/favicon.svg "s3://$BUCKET/favicon.svg" --content-type "image/svg+xml" --cache-control "public, max-age=86400" --only-show-errors

aws cloudfront create-invalidation --distribution-id "$CLOUDFRONT_ID" --paths "/*" --query Invalidation.Id --output text
echo "Publicado no bucket $BUCKET (distribuição $CLOUDFRONT_ID)."
