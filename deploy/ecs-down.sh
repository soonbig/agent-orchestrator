#!/usr/bin/env bash
# Tear down the retail agent ECS Express Mode service to stop all charges
# (Fargate task + ALB). The ECR image and IAM roles are left intact so
# ./deploy/ecs-up.sh can recreate it later.
#
# Usage:  ./deploy/ecs-down.sh
set -euo pipefail

REGION="${AWS_REGION:-ap-northeast-1}"
SERVICE="retail-agent"
ACCOUNT="$(aws sts get-caller-identity --query Account --output text)"
ARN="arn:aws:ecs:${REGION}:${ACCOUNT}:service/default/${SERVICE}"

echo "==> Deleting Express Mode service ${SERVICE} in ${REGION}…"
aws ecs delete-express-gateway-service --service-arn "$ARN" --region "$REGION" >/dev/null 2>&1 \
  || echo "    (service may already be gone)"

echo "==> Current cluster state:"
aws ecs describe-clusters --clusters default --region "$REGION" \
  --query 'clusters[0].{services:activeServicesCount,running:runningTasksCount}' --output json
echo "==> Charges for compute + load balancer are stopped."
