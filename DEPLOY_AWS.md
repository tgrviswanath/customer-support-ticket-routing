# AWS Deployment Guide — Project 06 Customer Support Ticket Routing

---

## AWS Services for Ticket Routing

### 1. Ready-to-Use AI (No Model Needed)

| Service                    | What it does                                                                 | When to use                                        |
|----------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Amazon Comprehend Custom** | Train on your ticket categories (billing, technical, account, shipping, returns) | Replace your TF-IDF + LinearSVC / BERT model |
| **Amazon Lex**             | Intent detection and slot filling for support ticket routing                 | When you need conversational ticket intake         |
| **Amazon Bedrock**         | Claude/Titan for zero-shot ticket routing via prompt                         | When you need flexible routing without training    |

> **Amazon Comprehend Custom Classification** trained on your ticket data is the direct replacement for your two-stage TF-IDF + BERT pipeline.

### 2. Host Your Own Model (Keep Current Stack)

| Service                    | What it does                                                        | When to use                                           |
|----------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **AWS App Runner**         | Run backend container — simplest, no VPC or cluster needed          | Quickest path to production                           |
| **Amazon ECS Fargate**     | Run backend + nlp-service containers in a private VPC               | Best match for your current microservice architecture |
| **Amazon ECR**             | Store your Docker images                                            | Used with App Runner, ECS, or EKS                     |

### 3. Train and Manage Your Model

| Service                         | What it does                                                        | When to use                                           |
|---------------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **AWS SageMaker**               | Fine-tune BERT, track experiments, deploy managed endpoints         | Full ML pipeline for BERT fine-tuning                 |
| **SageMaker Managed Endpoints** | Serve your BERT model as a REST endpoint                            | Replace nlp-service with a managed inference endpoint |

### 4. Frontend Hosting

| Service               | What it does                                                                  |
|-----------------------|-------------------------------------------------------------------------------|
| **Amazon S3**         | Host your React build as a static website                                     |
| **Amazon CloudFront** | CDN in front of S3 — HTTPS, low latency globally                              |

### 5. Supporting Services

| Service                  | Purpose                                                                   |
|--------------------------|---------------------------------------------------------------------------|
| **Amazon SQS**           | Queue incoming tickets for async processing                               |
| **Amazon CloudWatch**    | Track routing accuracy, latency, department SLA compliance                |
| **AWS Secrets Manager**  | Store API keys and connection strings instead of .env files               |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  S3 + CloudFront — React Frontend                           │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  AWS App Runner / ECS Fargate — Backend (FastAPI :8000)     │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────────────┐
│ ECS Fargate       │    │ Amazon Comprehend Custom           │
│ NLP Service :8001 │    │ Classification                     │
│ TF-IDF + BERT     │    │ No model maintenance needed        │
└───────────────────┘    └────────────────────────────────────┘
```

---

## Prerequisites

```bash
aws configure
AWS_REGION=eu-west-2
AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
```

---

## Step 1 — Create ECR and Push Images

```bash
aws ecr create-repository --repository-name ticketrouting/nlp-service --region $AWS_REGION
aws ecr create-repository --repository-name ticketrouting/backend --region $AWS_REGION
ECR=$AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ECR
docker build -f docker/Dockerfile.nlp-service -t $ECR/ticketrouting/nlp-service:latest ./nlp-service
docker push $ECR/ticketrouting/nlp-service:latest
docker build -f docker/Dockerfile.backend -t $ECR/ticketrouting/backend:latest ./backend
docker push $ECR/ticketrouting/backend:latest
```

---

## Step 2 — Deploy with App Runner

```bash
aws apprunner create-service \
  --service-name ticketrouting-backend \
  --source-configuration '{
    "ImageRepository": {
      "ImageIdentifier": "'$ECR'/ticketrouting/backend:latest",
      "ImageRepositoryType": "ECR",
      "ImageConfiguration": {
        "Port": "8000",
        "RuntimeEnvironmentVariables": {
          "NLP_SERVICE_URL": "http://nlp-service:8001"
        }
      }
    }
  }' \
  --instance-configuration '{"Cpu": "1 vCPU", "Memory": "2 GB"}' \
  --region $AWS_REGION
```

---

## Option B — Use Amazon Comprehend Custom Classification

```python
import boto3

comprehend = boto3.client("comprehend", region_name="eu-west-2")

ROUTING = {
    "billing": {"department": "Finance Team", "priority": "high", "sla": "4h"},
    "technical": {"department": "Tech Support Team", "priority": "high", "sla": "2h"},
    "account": {"department": "Account Management", "priority": "medium", "sla": "8h"},
    "shipping": {"department": "Logistics Team", "priority": "medium", "sla": "6h"},
    "returns": {"department": "Returns & Refunds", "priority": "low", "sla": "24h"},
}

def route_ticket(text: str) -> dict:
    result = comprehend.classify_document(
        Text=text,
        EndpointArn="arn:aws:comprehend:eu-west-2:<account>:document-classifier-endpoint/ticket-router"
    )
    top = max(result["Classes"], key=lambda x: x["Score"])
    category = top["Name"].lower()
    routing = ROUTING.get(category, {})
    return {"category": category, "confidence": round(top["Score"] * 100, 2), **routing}
```

---

## Estimated Monthly Cost

| Service                    | Tier              | Est. Cost          |
|----------------------------|-------------------|--------------------|
| App Runner (backend)       | 1 vCPU / 2 GB     | ~$20–25/month      |
| App Runner (nlp-service)   | 1 vCPU / 2 GB     | ~$20–25/month      |
| ECR + S3 + CloudFront      | Standard          | ~$3–7/month        |
| Amazon Comprehend          | Custom classifier | Pay per call       |
| **Total (Option A)**       |                   | **~$43–57/month**  |
| **Total (Option B)**       |                   | **~$23–32/month**  |

For exact estimates → https://calculator.aws

---

## Teardown

```bash
aws ecr delete-repository --repository-name ticketrouting/backend --force
aws ecr delete-repository --repository-name ticketrouting/nlp-service --force
```
