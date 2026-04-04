# Azure Deployment Guide — Project 06 Customer Support Ticket Routing

---

## Azure Services for Ticket Routing

### 1. Ready-to-Use AI (No Model Needed)

| Service                              | What it does                                                                 | When to use                                        |
|--------------------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Azure AI Language — Custom Classification** | Train on your ticket categories (billing, technical, account, shipping, returns) | Replace your TF-IDF + LinearSVC / BERT model |
| **Azure OpenAI Service**             | GPT-4 for zero-shot ticket routing via prompt                                | When you need flexible routing without training    |
| **Azure AI Language — Intent Recognition** | Detect intent from support messages                                    | Enhance routing with intent signals                |

> **Azure AI Language Custom Text Classification** is the direct replacement for your two-stage TF-IDF + BERT pipeline. Train on your ticket data via Language Studio — no code needed.

### 2. Host Your Own Model (Keep Current Stack)

| Service                        | What it does                                                        | When to use                                           |
|--------------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **Azure Container Apps**       | Run your 3 Docker containers (frontend, backend, nlp-service)       | Best match for your current microservice architecture |
| **Azure App Service**          | Host FastAPI backend + nlp-service as web apps                      | Simple deployment, no containers needed               |
| **Azure Container Registry**   | Store your Docker images                                            | Used with Container Apps or AKS                       |

### 3. Train and Manage Your Model

| Service                        | What it does                                                              | When to use                                           |
|--------------------------------|---------------------------------------------------------------------------|-------------------------------------------------------|
| **Azure Machine Learning**     | Train, track, register BERT fine-tuning experiments                       | Full ML pipeline for BERT fine-tuning                 |
| **Azure ML Managed Endpoints** | Serve your BERT model as a REST endpoint                                  | Replace nlp-service with a managed inference endpoint |

### 4. Frontend Hosting

| Service                   | What it does                                                               |
|---------------------------|----------------------------------------------------------------------------|
| **Azure Static Web Apps** | Host your React frontend — free tier available, auto CI/CD from GitHub     |

### 5. Supporting Services

| Service                       | Purpose                                                                  |
|-------------------------------|--------------------------------------------------------------------------|
| **Azure Service Bus**         | Queue incoming tickets for async processing                              |
| **Azure Monitor + App Insights** | Track routing accuracy, latency, department SLA compliance           |
| **Azure Key Vault**           | Store API keys and connection strings instead of .env files              |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Azure Static Web Apps — React Frontend                     │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  Azure Container Apps — Backend (FastAPI :8000)             │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────────────┐
│ Container Apps    │    │ Azure AI Language                  │
│ NLP Service :8001 │    │ Custom Text Classification         │
│ TF-IDF + BERT     │    │ No model maintenance needed        │
└───────────────────┘    └────────────────────────────────────┘
```

---

## Prerequisites

```bash
az login
az group create --name rg-ticket-routing --location uksouth
az extension add --name containerapp --upgrade
```

---

## Step 1 — Create Container Registry and Push Images

```bash
az acr create --resource-group rg-ticket-routing --name ticketroutingacr --sku Basic --admin-enabled true
az acr login --name ticketroutingacr
ACR=ticketroutingacr.azurecr.io
docker build -f docker/Dockerfile.nlp-service -t $ACR/nlp-service:latest ./nlp-service
docker push $ACR/nlp-service:latest
docker build -f docker/Dockerfile.backend -t $ACR/backend:latest ./backend
docker push $ACR/backend:latest
```

---

## Step 2 — Deploy Container Apps

```bash
az containerapp env create --name ticket-env --resource-group rg-ticket-routing --location uksouth

az containerapp create \
  --name nlp-service --resource-group rg-ticket-routing \
  --environment ticket-env --image $ACR/nlp-service:latest \
  --registry-server $ACR --target-port 8001 --ingress internal \
  --min-replicas 1 --max-replicas 3 --cpu 1 --memory 2.0Gi

az containerapp create \
  --name backend --resource-group rg-ticket-routing \
  --environment ticket-env --image $ACR/backend:latest \
  --registry-server $ACR --target-port 8000 --ingress external \
  --min-replicas 1 --max-replicas 5 --cpu 0.5 --memory 1.0Gi \
  --env-vars NLP_SERVICE_URL=http://nlp-service:8001
```

---

## Option B — Use Azure AI Language Custom Classification

```bash
az cognitiveservices account create \
  --name ticket-routing-language \
  --resource-group rg-ticket-routing \
  --kind TextAnalytics --sku S --location uksouth --yes
```

Train via Language Studio: https://language.cognitive.azure.com
Upload your ticket training data → train custom classifier → deploy → call via REST API.

```python
from azure.ai.textanalytics import TextAnalyticsClient
from azure.core.credentials import AzureKeyCredential

client = TextAnalyticsClient(
    endpoint=os.getenv("AZURE_LANGUAGE_ENDPOINT"),
    credential=AzureKeyCredential(os.getenv("AZURE_LANGUAGE_KEY"))
)

def route_ticket(text: str) -> dict:
    result = client.single_label_classify([text], project_name="ticket-routing", deployment_name="production")[0]
    top = result.classifications[0]
    return {"category": top.category, "confidence": round(top.confidence_score * 100, 2)}
```

---

## Estimated Monthly Cost

| Service                  | Tier      | Est. Cost         |
|--------------------------|-----------|-------------------|
| Container Apps (backend) | 0.5 vCPU  | ~$10–15/month     |
| Container Apps (nlp-svc) | 1 vCPU    | ~$15–20/month     |
| Container Registry       | Basic     | ~$5/month         |
| Static Web Apps          | Free      | $0                |
| Azure AI Language        | S tier    | Pay per call      |
| **Total (Option A)**     |           | **~$30–40/month** |
| **Total (Option B)**     |           | **~$15–20/month** |

For exact estimates → https://calculator.azure.com

---

## Teardown

```bash
az group delete --name rg-ticket-routing --yes --no-wait
```
