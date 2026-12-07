#!/usr/bin/env bash
# Atualiza a stack existente do anúncio por change set, recusando qualquer substituição de recurso.
#
#   ./infra/atualizar-stack.sh            cria o change set, confere e executa
#   ./infra/atualizar-stack.sh --teste    cria o change set, mostra, confere e APAGA (não executa)
#
# No GitHub Actions roda com a role do próprio anúncio, que não tem permissão de IAM: um change set que mexa na
# role (AWS::IAM::*) é recusado no CI e precisa ser aplicado localmente, com credenciais de administrador.
#
# Variáveis: LEITURA_PUBLICA (sim|nao, obrigatória), APP_DOMAIN e APP_CERTIFICATE_ARN (opcionais, juntas),
#            STACK, REGION, NOME_DO_BUCKET (padrões da stack atual).
set -euo pipefail
cd "$(dirname "$0")"

STACK="${STACK:-landing-audi-a3-1-8t-a-venda-f96239}"
REGION="${REGION:-sa-east-1}"
NOME_DO_BUCKET="${NOME_DO_BUCKET:-audi-a3-1-8t-a-venda-f96239}"
TESTE=false; [ "${1:-}" = "--teste" ] && TESTE=true

case "${LEITURA_PUBLICA:-}" in sim|nao) ;; *) echo "LEITURA_PUBLICA precisa ser sim ou nao"; exit 1 ;; esac

NOME="motors-${GITHUB_RUN_ID:-local}-$(date +%s)"
cf() { aws cloudformation --region "$REGION" "$@"; }

cf create-change-set --stack-name "$STACK" --change-set-name "$NOME" --change-set-type UPDATE \
  --template-body file://site-estatico.yaml --capabilities CAPABILITY_IAM \
  --parameters \
    ParameterKey=NomeDoBucket,ParameterValue="$NOME_DO_BUCKET" \
    ParameterKey=DomainName,ParameterValue="${APP_DOMAIN:-}" \
    ParameterKey=CertificateArn,ParameterValue="${APP_CERTIFICATE_ARN:-}" \
    ParameterKey=LeituraPublica,ParameterValue="$LEITURA_PUBLICA" >/dev/null

if ! cf wait change-set-create-complete --stack-name "$STACK" --change-set-name "$NOME" 2>/dev/null; then
  motivo="$(cf describe-change-set --stack-name "$STACK" --change-set-name "$NOME" --query StatusReason --output text)"
  cf delete-change-set --stack-name "$STACK" --change-set-name "$NOME"
  if [[ "$motivo" == *"didn't contain changes"* || "$motivo" == *"No updates are to be performed"* ]]; then
    echo "Infraestrutura sem mudanças."; exit 0
  fi
  echo "::error::Change set falhou: $motivo"; exit 1
fi

echo "Mudanças do change set $NOME:"
cf describe-change-set --stack-name "$STACK" --change-set-name "$NOME" \
  --query 'Changes[].ResourceChange.[Action,LogicalResourceId,ResourceType,Replacement]' --output table

substituicoes="$(cf describe-change-set --stack-name "$STACK" --change-set-name "$NOME" \
  --query "Changes[?ResourceChange.Replacement=='True' || ResourceChange.Replacement=='Conditional'].ResourceChange.LogicalResourceId" \
  --output text)"
if [ -n "$substituicoes" ] && [ "$substituicoes" != "None" ]; then
  cf delete-change-set --stack-name "$STACK" --change-set-name "$NOME"
  echo "::error::O change set substituiria recursos ($substituicoes). Nada foi executado."; exit 1
fi

if [ "${GITHUB_ACTIONS:-}" = true ]; then
  iam="$(cf describe-change-set --stack-name "$STACK" --change-set-name "$NOME" \
    --query "Changes[?starts_with(ResourceChange.ResourceType, 'AWS::IAM::')].ResourceChange.LogicalResourceId" --output text)"
  if [ -n "$iam" ] && [ "$iam" != "None" ]; then
    cf delete-change-set --stack-name "$STACK" --change-set-name "$NOME"
    echo "::error::O change set altera IAM ($iam). Aplique localmente com credenciais de administrador: ./infra/atualizar-stack.sh"; exit 1
  fi
fi

if $TESTE; then
  cf delete-change-set --stack-name "$STACK" --change-set-name "$NOME"
  echo "Teste: nenhuma substituição. Change set apagado sem executar."; exit 0
fi

cf execute-change-set --stack-name "$STACK" --change-set-name "$NOME"
echo "Executando... (a distribuição do CloudFront pode levar alguns minutos)"
cf wait stack-update-complete --stack-name "$STACK"
echo "Stack $STACK atualizada."
