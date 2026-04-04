# GCP Deployment Guide — Project 06 Customer Support Ticket Routing

---

## GCP Services for Ticket Routing

### 1. Ready-to-Use AI (No Model Needed)

| Service                              | What it does                                                                 | When to use                                        |
|--------------------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Vertex AI AutoML Text**            | Train on your ticket categories — billing, technical, account, shipping, returns | Replace your TF-IDF + LinearSVC / BERT model |
| **Dialogflow CX**                    | Intent detection and conversation flow for support ticket routing            | When you need conversational ticket intake         |
| **Vertex AI Gemini**                 | Gemini Pro for zero-shot ticket routing via prompt                           | When you need flexible routing without training    |

> **Vertex AI AutoML Text Classification** trained on your ticket data is the direct replacement for your two-stage TF-IDF + BERT pipeline.

### 2. Host Your Own Model (Keep Current Stack)

| Service                    | What it does                                                        | When to use                                           |
|----------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **Cloud Run**              | Run backend + nlp-service containers — serverless, scales to zero   | Best match for your current microservice architecture |
| **Artifact Registry**      | Store your Docker images                                            | Used with Cloud Run or GKE                            |

### 3. Train and Manage Your Model

| Service                      | What it does                                                              | When to use                                           |
|------------------------------|---------------------------------------------------------------------------|-------------------------------------------------------|
| **Vertex AI**                | Fine-tune BERT, track experiments, deploy managed endpoints               | Full ML pipeline for BERT fine-tuning                 |
| **Vertex AI Endpoints**      | Serve your BERT model as a REST endpoint                                  | Replace nlp-service with a managed inference endpoint |

### 4. Frontend Hosting

| Service                    | What it does                                                              |
|----------------------------|---------------------------------------------------------------------------|
| **Firebase Hosting**       | Host your React frontend — free tier, auto CI/CD from GitHub              |

### 5. Supporting Services

| Service                        | Purpose                                                                   |
|--------------------------------|---------------------------------------------------------------------------|
| **Cloud Pub/Sub**              | Queue incoming tickets for async processing                               |
| **Cloud Monitoring + Logging** | Track routing accuracy, latency, department SLA compliance                |
| **Secret Manager**             | Store API keys and connection strings instead of .env files               |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Firebase Hosting — React Frontend                          │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  Cloud Run — Backend (FastAPI :8000)                        │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal HTTPS
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────────────┐
│ Cloud Run         │    │ Vertex AI AutoML Text              │
│ NLP Service :8001 │    │ Custom Classification              │
│ TF-IDF + BERT     │    │ No model maintenance needed        │
└───────────────────┘    └────────────────────────────────────┘
```

---

## Prerequisites

```bash
gcloud auth login
gcloud projects create ticketrouting-project --name="Ticket Routing"
gcloud config set project ticketrouting-project
gcloud services enable run.googleapis.com artifactregistry.googleapis.com \
  secretmanager.googleapis.com aiplatform.googleapis.com \
  dialogflow.googleapis.com cloudbuild.googleapis.com
```

---

## Step 1 — Create Artifact Registry and Push Images

```bash
GCP_REGION=europe-west2
gcloud artifacts repositories create ticketrouting-repo \
  --repository-format=docker --location=$GCP_REGION
gcloud auth configure-docker $GCP_REGION-docker.pkg.dev
AR=$GCP_REGION-docker.pkg.dev/ticketrouting-project/ticketrouting-repo
docker build -f docker/Dockerfile.nlp-service -t $AR/nlp-service:latest ./nlp-service
docker push $AR/nlp-service:latest
docker build -f docker/Dockerfile.backend -t $AR/backend:latest ./backend
docker push $AR/backend:latest
```

---

## Step 2 — Deploy to Cloud Run

```bash
gcloud run deploy nlp-service \
  --image $AR/nlp-service:latest --region $GCP_REGION \
  --port 8001 --no-allow-unauthenticated \
  --min-instances 1 --max-instances 3 --memory 2Gi --cpu 1

NLP_URL=$(gcloud run services describe nlp-service --region $GCP_REGION --format "value(status.url)")

gcloud run deploy backend \
  --image $AR/backend:latest --region $GCP_REGION \
  --port 8000 --allow-unauthenticated \
  --min-instances 1 --max-instances 5 --memory 1Gi --cpu 1 \
  --set-env-vars NLP_SERVICE_URL=$NLP_URL
```

---

## Option B — Use Vertex AI AutoML Text Classification

```python
from google.cloud import aiplatform

aiplatform.init(project="ticketrouting-project", location="europe-west2")
endpoint = aiplatform.Endpoint("projects/ticketrouting-project/locations/europe-west2/endpoints/<endpoint-id>")

ROUTING = {
    "billing": {"department": "Finance Team", "priority": "high", "sla": "4h"},
    "technical": {"department": "Tech Support Team", "priority": "high", "sla": "2h"},
    "account": {"department": "Account Management", "priority": "medium", "sla": "8h"},
    "shipping": {"department": "Logistics Team", "priority": "medium", "sla": "6h"},
    "returns": {"department": "Returns & Refunds", "priority": "low", "sla": "24h"},
}

def route_ticket(text: str) -> dict:
    prediction = endpoint.predict(instances=[{"content": text}])
    names = prediction.predictions[0]["displayNames"]
    scores = prediction.predictions[0]["confidences"]
    top_idx = scores.index(max(scores))
    category = names[top_idx].lower()
    return {"category": category, "confidence": round(scores[top_idx] * 100, 2), **ROUTING.get(category, {})}
```

---

## Estimated Monthly Cost

| Service                    | Tier                  | Est. Cost          |
|----------------------------|-----------------------|--------------------|
| Cloud Run (backend)        | 1 vCPU / 1 GB         | ~$10–15/month      |
| Cloud Run (nlp-service)    | 1 vCPU / 2 GB         | ~$12–18/month      |
| Artifact Registry          | Storage               | ~$1–2/month        |
| Firebase Hosting           | Free tier             | $0                 |
| Vertex AI AutoML           | Pay per node hour     | Pay per use        |
| **Total (Option A)**       |                       | **~$23–35/month**  |
| **Total (Option B)**       |                       | **~$13–20/month**  |

For exact estimates → https://cloud.google.com/products/calculator

---

## Teardown

```bash
gcloud run services delete backend --region $GCP_REGION --quiet
gcloud run services delete nlp-service --region $GCP_REGION --quiet
gcloud artifacts repositories delete ticketrouting-repo --location=$GCP_REGION --quiet
gcloud projects delete ticketrouting-project
```
