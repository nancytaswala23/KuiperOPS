from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, List


class Severity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(Enum):
    OPEN = "open"
    DIAGNOSING = "diagnosing"
    RESOLVED = "resolved"
    ESCALATED = "escalated"


class AnomalyType(Enum):
    SIGNAL_LOSS = "signal_loss"
    HIGH_LATENCY = "high_latency"
    PACKET_LOSS = "packet_loss"
    POWER_ANOMALY = "power_anomaly"
    THERMAL_ANOMALY = "thermal_anomaly"
    ORBIT_DEVIATION = "orbit_deviation"
    UNKNOWN = "unknown"


@dataclass
class TelemetryEvent:
    """A single telemetry reading from a satellite."""
    satellite_id: str
    timestamp: datetime
    signal_strength_dbm: float
    latency_ms: float
    packet_loss_pct: float
    power_watts: float
    temperature_celsius: float
    altitude_km: float
    event_id: str = ""

    def to_dict(self) -> dict:
        return {
            "satellite_id": self.satellite_id,
            "timestamp": self.timestamp.isoformat(),
            "signal_strength_dbm": self.signal_strength_dbm,
            "latency_ms": self.latency_ms,
            "packet_loss_pct": self.packet_loss_pct,
            "power_watts": self.power_watts,
            "temperature_celsius": self.temperature_celsius,
            "altitude_km": self.altitude_km,
        }


@dataclass
class Incident:
    """A diagnosed satellite incident with AI-generated runbook."""
    incident_id: str
    satellite_id: str
    anomaly_type: AnomalyType
    severity: Severity
    status: IncidentStatus
    diagnosis: str
    root_cause: str
    recommended_actions: List[str]
    estimated_resolution_time: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None
    raw_telemetry: Optional[dict] = None

    def to_dict(self) -> dict:
        return {
            "incident_id": self.incident_id,
            "satellite_id": self.satellite_id,
            "anomaly_type": self.anomaly_type.value,
            "severity": self.severity.value,
            "status": self.status.value,
            "diagnosis": self.diagnosis,
            "root_cause": self.root_cause,
            "recommended_actions": self.recommended_actions,
            "estimated_resolution_time": self.estimated_resolution_time,
            "created_at": self.created_at.isoformat(),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "raw_telemetry": self.raw_telemetry,
        }
