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

# Imagens e vídeo: cache longo. HTML/XML/TXT: cache curto. O bucket fica igual à dist/ (--delete).
aws s3 sync dist/img "s3://$BUCKET/img" --delete --cache-control "public, max-age=31536000, immutable"
aws s3 sync dist/video "s3://$BUCKET/video" --delete --content-type "video/mp4" --cache-control "public, max-age=31536000, immutable"
aws s3 sync dist "s3://$BUCKET" --exclude "img/*" --exclude "video/*" --delete --cache-control "public, max-age=300"
for f in index.html error.html; do
  aws s3 cp "dist/$f" "s3://$BUCKET/$f" --content-type "text/html; charset=utf-8" --cache-control "public, max-age=300"
done
aws s3 cp dist/favicon.svg "s3://$BUCKET/favicon.svg" --content-type "image/svg+xml" --cache-control "public, max-age=86400"

aws cloudfront create-invalidation --distribution-id "$CLOUDFRONT_ID" --paths "/*" --query Invalidation.Id --output text
echo "Publicado no bucket $BUCKET (distribuição $CLOUDFRONT_ID)."
