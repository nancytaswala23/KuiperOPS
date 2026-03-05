# 🤖 KuiperOps

**AI-Powered Satellite Operations Automation — Incident Diagnosis & Runbook Generation**

[![CI](https://github.com/nancytaswala23/kuiperops/actions/workflows/ci.yml/badge.svg)](https://github.com/nancytaswala23/kuiperops/actions)
![Python](https://img.shields.io/badge/python-3.11-blue)
![Groq](https://img.shields.io/badge/LLM-Groq%20Llama3-orange)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110-green)

---

## 📡 Overview

KuiperOps is an AI-powered satellite operations automation service. It ingests real-time telemetry from LEO satellites, detects anomalies using rule-based signal analysis, and calls a Groq LLM (Llama3) to generate structured incident diagnoses and actionable runbooks for operations teams.

Inspired by real satellite ops challenges in networks like Amazon Kuiper/Leo, where engineers need to rapidly diagnose and resolve incidents across hundreds of satellites.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    KuiperOps System                      │
│                                                         │
│  ┌──────────────┐    ┌──────────────┐                   │
│  │  FastAPI     │    │  KuiperOps   │                   │
│  │  REST API    │───▶│  AI Agent    │                   │
│  │  :8001       │    │              │                   │
│  └──────────────┘    └──────┬───────┘                   │
│                             │                           │
│                    ┌────────▼────────┐                  │
│                    │ Anomaly         │                  │
│                    │ Detector        │                  │
│                    │ (Rule-based)    │                  │
│                    └────────┬────────┘                  │
│                             │                           │
│                    ┌────────▼────────┐                  │
│                    │  Groq LLM       │                  │
│                    │  (Llama3-8b)    │                  │
│                    │  Diagnosis +    │                  │
│                    │  Runbook        │                  │
│                    └────────┬────────┘                  │
│                             │                           │
│                    ┌────────▼────────┐                  │
│                    │ Incident Store  │                  │
│                    │ (DynamoDB-ready)│                  │
│                    └─────────────────┘                  │
└─────────────────────────────────────────────────────────┘
```

---

## ✨ Key Features

- **Rule-Based Anomaly Detection** — detects signal loss, high latency, packet loss, power anomalies, thermal anomalies, orbit deviation
- **AI Diagnosis** — Groq Llama3 generates structured diagnosis + root cause + recommended actions
- **Incident Management** — create, track, and resolve incidents with full audit trail
- **Telemetry Simulator** — realistic LEO satellite telemetry with injectable anomalies for testing
- **REST API** — full FastAPI service with Swagger docs
- **CI/CD** — GitHub Actions runs tests on every push

---

## 🚀 Quick Start

```bash
git clone https://github.com/nancytaswala23/kuiperops.git
cd kuiperops

# Set your Groq API key
export GROQ_API_KEY=your_key_here   # Mac/Linux
$env:GROQ_API_KEY="your_key_here"   # Windows PowerShell

# Run with Docker
docker-compose up --build

# API at http://localhost:8001
# Docs at http://localhost:8001/docs
```

---

## 📮 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/diagnose` | Diagnose a satellite with AI |
| POST | `/simulate/{satellite_id}` | Simulate anomaly + auto-diagnose |
| GET | `/incidents` | All incidents dashboard |
| GET | `/incidents/{id}` | Specific incident details |
| POST | `/incidents/{id}/resolve` | Resolve an incident |
| GET | `/satellites` | List monitored satellites |

---

## 🧪 Demo

```bash
# Simulate a signal loss on KP-SAT-001
curl -X POST "http://localhost:8001/simulate/KP-SAT-001?anomaly_type=SIGNAL_LOSS"

# Response includes AI-generated diagnosis:
# {
#   "incident_id": "INC-A3F2B1C4",
#   "severity": "critical",
#   "diagnosis": "Severe signal degradation detected across...",
#   "root_cause": "Possible antenna misalignment...",
#   "recommended_actions": ["Check antenna pointing", "Switch to backup band", ...],
#   "estimated_resolution_time": "15-30 minutes"
# }
```

---

## 🗂️ Project Structure

```
kuiperops/
├── agent/
│   └── agent.py           # AI agent — anomaly detection + Groq LLM
├── api/
│   └── main.py            # FastAPI REST layer
├── data/
│   └── simulator.py       # Realistic telemetry simulator
├── models/
│   └── models.py          # Core data classes (OOP)
├── tests/
│   └── test_kuiperops.py  # Full test suite
├── .github/workflows/
│   └── ci.yml             # GitHub Actions CI
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## 🌍 Real-World Relevance

Satellite ops teams at LEO networks need to:
- Monitor hundreds of satellites simultaneously
- Diagnose incidents in minutes, not hours
- Generate consistent runbooks across different anomaly types
- Track incident history for post-mortems

KuiperOps automates this entire workflow using AI.
