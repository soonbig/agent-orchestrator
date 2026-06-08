#!/usr/bin/env bash
# Bring the retail agent back up on Amazon ECS Express Mode.
# The image already lives in ECR and the IAM roles persist, so this just
# recreates the service. NOTE: Express Mode assigns a NEW random HTTPS URL
# each time the service is created.
#
# Usage:  ./deploy/ecs-up.sh
# Run from anywhere; it cd's to the project root to read ./.env.
set -euo pipefail

REGION="${AWS_REGION:-ap-northeast-1}"
SERVICE="retail-agent"
cd "$(dirname "$0")/.."

ACCOUNT="$(aws sts get-caller-identity --query Account --output text)"
IMAGE="${ACCOUNT}.dkr.ecr.${REGION}.amazonaws.com/${SERVICE}:latest"
EXEC_ROLE="arn:aws:iam::${ACCOUNT}:role/ecsTaskExecutionRole"
INFRA_ROLE="arn:aws:iam::${ACCOUNT}:role/ecsInfrastructureRoleForExpressServices"

KEY="$(grep -E '^OPENAI_API_KEY=' .env 2>/dev/null | head -1 | cut -d= -f2- || true)"
[[ -z "$KEY" ]] && { echo "ERROR: OPENAI_API_KEY missing in ./.env" >&2; exit 1; }
echo "==> Loaded OPENAI_API_KEY (length ${#KEY})"

echo "==> Creating Express Mode service '${SERVICE}' in ${REGION}…"
aws ecs create-express-gateway-service \
  --region "$REGION" \
  --service-name "$SERVICE" \
  --execution-role-arn "$EXEC_ROLE" \
  --infrastructure-role-arn "$INFRA_ROLE" \
  --primary-container "{\"image\":\"${IMAGE}\",\"containerPort\":8000,\"environment\":[{\"name\":\"OPENAI_API_KEY\",\"value\":\"${KEY}\"},{\"name\":\"APP_MOCK_MODE\",\"value\":\"0\"}]}" \
  --health-check-path "/api/health" >/dev/null

# The public endpoint lives under activeConfigurations[].ingressPaths[].endpoint
# (no scheme), and is populated a few seconds after creation. Poll for it.
SERVICE_ARN="arn:aws:ecs:${REGION}:${ACCOUNT}:service/default/${SERVICE}"
HOST=""
for i in $(seq 1 15); do
  HOST="$(aws ecs describe-express-gateway-service \
    --region "$REGION" --service-arn "$SERVICE_ARN" \
    --query 'service.activeConfigurations[0].ingressPaths[0].endpoint' \
    --output text 2>/dev/null || true)"
  [[ -n "$HOST" && "$HOST" != "None" ]] && break
  sleep 4
done
[[ -z "$HOST" || "$HOST" == "None" ]] && { echo "ERROR: could not resolve endpoint; check the ECS console (Tokyo)." >&2; exit 1; }
URL="https://${HOST}"
echo "$URL" | tee /tmp/retail-endpoint.txt
echo "==> Endpoint: ${URL}"
echo "==> Waiting for it to go live (ALB + task provisioning, ~3-5 min)…"
for i in $(seq 1 30); do
  CODE="$(curl -s -o /dev/null -w '%{http_code}' --max-time 8 "${URL}/api/health" || true)"
  echo "    attempt ${i}: HTTP ${CODE}"
  if [[ "$CODE" == "200" ]]; then
    echo ""
    echo "============================================================"
    echo " LIVE:  ${URL}"
    echo "   text  : ${URL}/"
    echo "   voice : ${URL}/voice"
    echo "============================================================"
    exit 0
  fi
  sleep 20
done
echo "Service created but health check not green yet — check the ECS console (Tokyo)."
