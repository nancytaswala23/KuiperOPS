import json
import logging
import os
import uuid
from datetime import datetime
from typing import List, Optional

import urllib.request
import urllib.error

from models.models import (
    AnomalyType,
    Incident,
    IncidentStatus,
    Severity,
    TelemetryEvent,
)

logger = logging.getLogger(__name__)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama3-8b-8192"

SEVERITY_MAP = {
    AnomalyType.SIGNAL_LOSS: Severity.CRITICAL,
    AnomalyType.HIGH_LATENCY: Severity.HIGH,
    AnomalyType.PACKET_LOSS: Severity.HIGH,
    AnomalyType.POWER_ANOMALY: Severity.CRITICAL,
    AnomalyType.THERMAL_ANOMALY: Severity.HIGH,
    AnomalyType.ORBIT_DEVIATION: Severity.MEDIUM,
    AnomalyType.UNKNOWN: Severity.LOW,
}


class KuiperOpsAgent:
    """
    AI-powered satellite operations agent.
    Diagnoses anomalies in telemetry data and generates actionable runbooks
    using Groq LLM (llama3-8b).
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("GROQ_API_KEY not set")
        self._incident_store: dict = {}

    def detect_anomaly(self, events: List[TelemetryEvent]) -> AnomalyType:
        """
        Rule-based anomaly detection on telemetry batch.
        Returns the most likely anomaly type.
        """
        if not events:
            return AnomalyType.UNKNOWN

        latest = events[-1]
        avg_latency = sum(e.latency_ms for e in events) / len(events)
        avg_packet_loss = sum(e.packet_loss_pct for e in events) / len(events)
        avg_signal = sum(e.signal_strength_dbm for e in events) / len(events)

        if latest.signal_strength_dbm < -90 and latest.packet_loss_pct > 30:
            return AnomalyType.SIGNAL_LOSS
        if latest.latency_ms > 500:
            return AnomalyType.HIGH_LATENCY
        if latest.packet_loss_pct > 20:
            return AnomalyType.PACKET_LOSS
        if latest.power_watts < 1400:
            return AnomalyType.POWER_ANOMALY
        if latest.temperature_celsius > 60:
            return AnomalyType.THERMAL_ANOMALY
        if latest.altitude_km < 530:
            return AnomalyType.ORBIT_DEVIATION

        return AnomalyType.UNKNOWN

    def diagnose(self, events: List[TelemetryEvent]) -> Incident:
        """
        Full diagnosis pipeline:
        1. Detect anomaly type from telemetry
        2. Call Groq LLM for structured diagnosis + runbook
        3. Return Incident with all details
        """
        if not events:
            raise ValueError("No telemetry events provided")

        satellite_id = events[0].satellite_id
        anomaly_type = self.detect_anomaly(events)
        severity = SEVERITY_MAP.get(anomaly_type, Severity.LOW)

        logger.info(f"Detected {anomaly_type.value} on {satellite_id} — calling AI agent")

        # Build telemetry summary for LLM
        latest = events[-1]
        telemetry_summary = {
            "satellite_id": satellite_id,
            "anomaly_detected": anomaly_type.value,
            "latest_readings": latest.to_dict(),
            "averages_over_last_10_events": {
                "avg_latency_ms": round(sum(e.latency_ms for e in events) / len(events), 2),
                "avg_packet_loss_pct": round(sum(e.packet_loss_pct for e in events) / len(events), 2),
                "avg_signal_dbm": round(sum(e.signal_strength_dbm for e in events) / len(events), 2),
                "avg_power_watts": round(sum(e.power_watts for e in events) / len(events), 2),
            },
        }

        # Call Groq LLM
        ai_response = self._call_groq(telemetry_summary, anomaly_type)

        # Build incident
        incident = Incident(
            incident_id=f"INC-{str(uuid.uuid4())[:8].upper()}",
            satellite_id=satellite_id,
            anomaly_type=anomaly_type,
            severity=severity,
            status=IncidentStatus.OPEN,
            diagnosis=ai_response.get("diagnosis", "Unable to diagnose"),
            root_cause=ai_response.get("root_cause", "Unknown"),
            recommended_actions=ai_response.get("recommended_actions", []),
            estimated_resolution_time=ai_response.get("estimated_resolution_time", "Unknown"),
            raw_telemetry=telemetry_summary,
        )

        self._incident_store[incident.incident_id] = incident
        logger.info(f"Incident {incident.incident_id} created — severity: {severity.value}")
        return incident

    def resolve_incident(self, incident_id: str) -> Optional[Incident]:
        """Mark an incident as resolved."""
        incident = self._incident_store.get(incident_id)
        if not incident:
            return None
        incident.status = IncidentStatus.RESOLVED
        incident.resolved_at = datetime.utcnow()
        return incident

    def get_incident(self, incident_id: str) -> Optional[Incident]:
        return self._incident_store.get(incident_id)

    def get_all_incidents(self) -> List[Incident]:
        return list(self._incident_store.values())

    def _call_groq(self, telemetry: dict, anomaly_type: AnomalyType) -> dict:
        """
        Call Groq LLM with telemetry data.
        Returns structured diagnosis as a dict.
        """
        prompt = f"""You are KuiperOps, an expert satellite operations AI for a LEO satellite network.

Analyze this satellite telemetry anomaly and provide a structured diagnosis.

Telemetry Data:
{json.dumps(telemetry, indent=2)}

Respond ONLY with a valid JSON object (no markdown, no extra text) with these exact fields:
{{
  "diagnosis": "2-3 sentence technical diagnosis of what is happening",
  "root_cause": "Most likely root cause in 1 sentence",
  "recommended_actions": ["action 1", "action 2", "action 3"],
  "estimated_resolution_time": "e.g. 15-30 minutes"
}}"""

        payload = json.dumps({
            "model": MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a satellite operations expert. Always respond with valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.3,
            "max_tokens": 500,
        }).encode("utf-8")

        req = urllib.request.Request(
            GROQ_API_URL,
            data=payload,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                result = json.loads(response.read().decode("utf-8"))
                content = result["choices"][0]["message"]["content"].strip()
                # Strip markdown fences if present
                content = content.replace("```json", "").replace("```", "").strip()
                return json.loads(content)
        except urllib.error.HTTPError as e:
            logger.error(f"Groq API error: {e.code} {e.reason}")
            return self._fallback_diagnosis(anomaly_type)
        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Failed to parse Groq response: {e}")
            return self._fallback_diagnosis(anomaly_type)

    def _fallback_diagnosis(self, anomaly_type: AnomalyType) -> dict:
        """Fallback diagnosis if AI call fails."""
        fallbacks = {
            AnomalyType.SIGNAL_LOSS: {
                "diagnosis": "Severe signal degradation detected. Satellite may be entering eclipse or experiencing interference.",
                "root_cause": "Possible antenna misalignment or atmospheric interference.",
                "recommended_actions": [
                    "Check antenna pointing angles",
                    "Verify ground station line-of-sight",
                    "Switch to backup frequency band",
                ],
                "estimated_resolution_time": "15-30 minutes",
            },
            AnomalyType.HIGH_LATENCY: {
                "diagnosis": "Abnormal latency detected across multiple telemetry windows.",
                "root_cause": "Network congestion or onboard processing bottleneck.",
                "recommended_actions": [
                    "Reduce data transmission rate",
                    "Check onboard buffer utilization",
                    "Restart communications subsystem",
                ],
                "estimated_resolution_time": "10-20 minutes",
            },
        }
        return fallbacks.get(anomaly_type, {
            "diagnosis": "Anomaly detected. Manual review required.",
            "root_cause": "Unknown — insufficient telemetry data.",
            "recommended_actions": ["Escalate to operations team", "Review raw telemetry logs"],
            "estimated_resolution_time": "TBD",
        })
