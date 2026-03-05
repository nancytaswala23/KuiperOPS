import random
import uuid
from datetime import datetime, timedelta
from typing import List

from models.models import TelemetryEvent, AnomalyType


# Normal operating ranges for a LEO satellite
NORMAL_RANGES = {
    "signal_strength_dbm": (-70, -50),
    "latency_ms": (20, 60),
    "packet_loss_pct": (0, 2),
    "power_watts": (1800, 2200),
    "temperature_celsius": (-10, 40),
    "altitude_km": (550, 560),
}


class TelemetrySimulator:
    """
    Generates realistic satellite telemetry data with injected anomalies.
    Simulates real LEO satellite operating conditions.
    """

    def __init__(self):
        self._satellites = [
            "KP-SAT-001", "KP-SAT-002", "KP-SAT-003",
            "KP-SAT-004", "KP-SAT-005",
        ]

    def generate_normal(self, satellite_id: str) -> TelemetryEvent:
        """Generate a normal telemetry reading."""
        return TelemetryEvent(
            event_id=str(uuid.uuid4())[:8],
            satellite_id=satellite_id,
            timestamp=datetime.utcnow(),
            signal_strength_dbm=random.uniform(*NORMAL_RANGES["signal_strength_dbm"]),
            latency_ms=random.uniform(*NORMAL_RANGES["latency_ms"]),
            packet_loss_pct=random.uniform(*NORMAL_RANGES["packet_loss_pct"]),
            power_watts=random.uniform(*NORMAL_RANGES["power_watts"]),
            temperature_celsius=random.uniform(*NORMAL_RANGES["temperature_celsius"]),
            altitude_km=random.uniform(*NORMAL_RANGES["altitude_km"]),
        )

    def generate_anomaly(
        self,
        satellite_id: str,
        anomaly_type: AnomalyType,
    ) -> TelemetryEvent:
        """Generate telemetry with a specific injected anomaly."""
        base = self.generate_normal(satellite_id)

        if anomaly_type == AnomalyType.SIGNAL_LOSS:
            base.signal_strength_dbm = random.uniform(-120, -95)
            base.packet_loss_pct = random.uniform(40, 80)

        elif anomaly_type == AnomalyType.HIGH_LATENCY:
            base.latency_ms = random.uniform(800, 2000)
            base.packet_loss_pct = random.uniform(10, 30)

        elif anomaly_type == AnomalyType.PACKET_LOSS:
            base.packet_loss_pct = random.uniform(25, 60)
            base.signal_strength_dbm = random.uniform(-85, -75)

        elif anomaly_type == AnomalyType.POWER_ANOMALY:
            base.power_watts = random.uniform(800, 1200)
            base.signal_strength_dbm = random.uniform(-90, -80)

        elif anomaly_type == AnomalyType.THERMAL_ANOMALY:
            base.temperature_celsius = random.uniform(65, 90)
            base.power_watts = random.uniform(2400, 2800)

        elif anomaly_type == AnomalyType.ORBIT_DEVIATION:
            base.altitude_km = random.uniform(510, 525)
            base.latency_ms = random.uniform(100, 200)

        return base

    def generate_batch(
        self,
        satellite_id: str,
        count: int = 10,
        inject_anomaly: AnomalyType = None,
    ) -> List[TelemetryEvent]:
        """Generate a batch of telemetry events, optionally with anomaly."""
        events = []
        for i in range(count):
            if inject_anomaly and i >= count - 3:
                events.append(self.generate_anomaly(satellite_id, inject_anomaly))
            else:
                events.append(self.generate_normal(satellite_id))
        return events

    @property
    def satellites(self):
        return self._satellites
