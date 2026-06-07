# Deploying the demo to AWS

The app is a containerized FastAPI server, so any AWS container service works.
**Recommended: Amazon ECS Express Mode** — it provisions a load balancer and a
managed **HTTPS** URL with one command, which the live voice feature requires.
All options use the same `Dockerfile`.

> **Why not App Runner?** App Runner was the original easy path, but AWS
> **closed it to new customers on 2026-04-30**. New accounts get a
> `SubscriptionRequiredException`. **ECS Express Mode** is its official
> successor and is used below.

## Prerequisites
- AWS CLI authenticated (`aws sts get-caller-identity` works).
- Docker available. If Docker Desktop is blocked by a corporate sign-in policy,
  use **Colima**: `brew install colima docker-buildx && colima start`.
- Your `OPENAI_API_KEY` in `./.env` (or run offline with `APP_MOCK_MODE=1`).

## Option A — Amazon ECS Express Mode (recommended)

The repo ships helper scripts that automate everything below:

```bash
./deploy/ecs-up.sh     # create the service and print the HTTPS URL
./deploy/ecs-down.sh   # delete the service to stop all charges
```

Under the hood, the first deploy does the following.

1. **Build + push** the image to Amazon ECR (built for `linux/amd64`):
   ```bash
   AWS_REGION=ap-northeast-1
   ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
   REPO=retail-agent
   aws ecr create-repository --repository-name $REPO --region $AWS_REGION || true
   aws ecr get-login-password --region $AWS_REGION \
     | docker login --username AWS --password-stdin $ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com
   docker buildx build --platform linux/amd64 \
     -t $ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com/$REPO:latest --push .
   ```
2. **Create the two IAM roles** Express Mode requires (once):
   ```bash
   aws iam create-role --role-name ecsTaskExecutionRole \
     --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ecs-tasks.amazonaws.com"},"Action":"sts:AssumeRole"}]}'
   aws iam attach-role-policy --role-name ecsTaskExecutionRole \
     --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
   aws iam create-role --role-name ecsInfrastructureRoleForExpressServices \
     --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ecs.amazonaws.com"},"Action":"sts:AssumeRole"}]}'
   aws iam attach-role-policy --role-name ecsInfrastructureRoleForExpressServices \
     --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSInfrastructureRoleforExpressGatewayServices
   ```
3. **Create the service** (defaults to 1 vCPU / 2 GB; do not pass `--cpu/--memory`
   unless you use a valid Fargate combination):
   ```bash
   aws ecs create-express-gateway-service --region $AWS_REGION \
     --service-name retail-agent \
     --execution-role-arn arn:aws:iam::$ACCOUNT:role/ecsTaskExecutionRole \
     --infrastructure-role-arn arn:aws:iam::$ACCOUNT:role/ecsInfrastructureRoleForExpressServices \
     --primary-container "{\"image\":\"$ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com/retail-agent:latest\",\"containerPort\":8000,\"environment\":[{\"name\":\"OPENAI_API_KEY\",\"value\":\"<KEY>\"}]}" \
     --health-check-path "/api/health"
   ```
   It returns an HTTPS endpoint like `https://<id>.ecs.<region>.on.aws`.

Notes:
- Express Mode assigns a **new random HTTPS URL** each time the service is
  created. For a stable address, attach a custom domain via Route 53 + ACM.
- It runs an always-on Fargate task + ALB (~$40–50/mo if left up). Use
  `./deploy/ecs-down.sh` to stop charges when idle.

## Option B — ECS Fargate (manual, behind an ALB)
Push the image as above, then create a standard ECS Fargate service with an
Application Load Balancer targeting port 8000. More moving parts (VPC, ALB, task
role) but fully customizable. Easiest via `copilot` or Terraform.

## Option C — Elastic Beanstalk (no container)
`eb init` (Python platform) → `eb create`. Add a `Procfile`:
```
web: uvicorn src.web.server:app --host 0.0.0.0 --port 8080
```
and set env vars in the EB console.

## Option D — Lambda + API Gateway (cheapest at idle)
Wrap the FastAPI app with `mangum` (`handler = Mangum(app)`) and deploy via SAM
or container-image Lambda. Good for spiky/low traffic; websockets/streaming need
extra setup, so it's the least convenient for a rich demo.

## Notes for a public demo
- The mock SQLite DB is seeded into the container at startup — stateless and
  fine for a demo. For persistence, point `retail_service` at RDS/DynamoDB.
- Session state is in-memory per instance; keep the service at 1 task for the
  demo, or move sessions to ElastiCache/DynamoDB for horizontal scale.
- Set a sensible request timeout; LLM calls can take a few seconds.
