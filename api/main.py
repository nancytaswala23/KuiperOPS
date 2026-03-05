import sys
sys.path.insert(0, "/app")

import os
from datetime import datetime
from typing import Optional
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from agent.agent import KuiperOpsAgent
from data.simulator import TelemetrySimulator
from models.models import AnomalyType, IncidentStatus

app = FastAPI(
    title="KuiperOps API",
    description="AI-Powered Satellite Operations Automation — Incident Diagnosis & Runbook Generation",
    version="1.0.0",
)

simulator = TelemetrySimulator()
agent = KuiperOpsAgent()


# ── Request schemas ────────────────────────────────────────────────────────────
class DiagnoseRequest(BaseModel):
    satellite_id: str
    anomaly_type: Optional[str] = None  # if None, auto-detected
    event_count: int = 10


class TelemetryRequest(BaseModel):
    satellite_id: str
    signal_strength_dbm: float
    latency_ms: float
    packet_loss_pct: float
    power_watts: float
    temperature_celsius: float
    altitude_km: float


# ── Endpoints ──────────────────────────────────────────────────────────────────
@app.get("/health")
def health():
    return {"status": "healthy", "service": "KuiperOps", "timestamp": datetime.utcnow().isoformat()}


@app.post("/diagnose")
def diagnose(req: DiagnoseRequest):
    """
    Run AI diagnosis on a satellite.
    Optionally inject a specific anomaly type for simulation.
    """
    anomaly = None
    if req.anomaly_type:
        try:
            anomaly = AnomalyType[req.anomaly_type.upper()]
        except KeyError:
            raise HTTPException(400, f"Invalid anomaly_type. Choose from: {[a.name for a in AnomalyType]}")

    # Generate telemetry batch (with optional injected anomaly)
    events = simulator.generate_batch(
        satellite_id=req.satellite_id,
        count=req.event_count,
        inject_anomaly=anomaly,
    )

    incident = agent.diagnose(events)
    return {
        "message": "Diagnosis complete",
        "incident": incident.to_dict(),
    }


@app.get("/incidents")
def get_all_incidents():
    """Get all incidents across all satellites."""
    incidents = agent.get_all_incidents()
    return {
        "total": len(incidents),
        "open": sum(1 for i in incidents if i.status == IncidentStatus.OPEN),
        "resolved": sum(1 for i in incidents if i.status == IncidentStatus.RESOLVED),
        "incidents": [i.to_dict() for i in incidents],
    }


@app.get("/incidents/{incident_id}")
def get_incident(incident_id: str):
    """Get a specific incident by ID."""
    incident = agent.get_incident(incident_id)
    if not incident:
        raise HTTPException(404, f"Incident {incident_id} not found")
    return incident.to_dict()


@app.post("/incidents/{incident_id}/resolve")
def resolve_incident(incident_id: str):
    """Mark an incident as resolved."""
    incident = agent.resolve_incident(incident_id)
    if not incident:
        raise HTTPException(404, f"Incident {incident_id} not found")
    return {"message": "Incident resolved", "incident": incident.to_dict()}


@app.get("/satellites")
def get_satellites():
    """List all monitored satellites."""
    return {"satellites": simulator.satellites}


@app.post("/simulate/{satellite_id}")
def simulate_anomaly(satellite_id: str, anomaly_type: str):
    """
    Simulate a specific anomaly on a satellite and auto-diagnose.
    Great for demos!
    """
    try:
        anomaly = AnomalyType[anomaly_type.upper()]
    except KeyError:
        raise HTTPException(400, f"Invalid anomaly. Choose from: {[a.name for a in AnomalyType]}")

    events = simulator.generate_batch(satellite_id, count=10, inject_anomaly=anomaly)
    incident = agent.diagnose(events)

    return {
        "message": f"Simulated {anomaly_type} on {satellite_id}",
        "incident": incident.to_dict(),
    }


if __name__ == "__main__":
    uvicorn.run("api.main:app", host="0.0.0.0", port=8001, reload=True)
