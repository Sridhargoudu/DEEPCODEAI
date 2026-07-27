# DeepCode Studio Deployment Guide

This guide details how to deploy **DeepCode Studio** in local, Docker Compose, and Kubernetes environments.

---

## 1. Prerequisites

- Python 3.12+
- Node.js 20+ & npm
- Docker & Docker Compose
- Git

---

## 2. Local Developer Setup

### 2.1 Backend Setup (FastAPI & LangGraph Agents)
```bash
# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -e .
pip install fastapi uvicorn[standard] pytest httpx

# Set environment variables
cp .env.example .env

# Run FastAPI backend service
uvicorn deepcode.api:app --host 0.0.0.0 --port 8000 --reload
```

### 2.2 Frontend Setup (Next.js IDE Web App)
```bash
cd frontend

# Install dependencies
npm install

# Run Next.js development server
npm run dev
```
Navigate to `http://localhost:3000` to open **DeepCode Studio**.

---

## 3. Docker Compose Full-Stack Deployment

Run the complete system (FastAPI Backend, Next.js Frontend, PostgreSQL, Redis, Docker Sandbox connection) with a single command:

```bash
docker-compose up -d --build
```

Access services at:
- **Frontend IDE**: `http://localhost:3000`
- **Backend REST API & WebSockets**: `http://localhost:8000`
- **FastAPI OpenAPI Docs**: `http://localhost:8000/docs`

---

## 4. Kubernetes Production Deployment

DeepCode Studio is Kubernetes ready. Deploy using the manifests in `k8s/` or via Helm:

```bash
kubectl apply -f k8s/
```
