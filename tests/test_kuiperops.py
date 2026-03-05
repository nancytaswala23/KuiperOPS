import sys
sys.path.insert(0, "/app")

from datetime import datetime
import pytest

from models.models import AnomalyType, IncidentStatus, Severity
from data.simulator import TelemetrySimulator
from agent.agent import KuiperOpsAgent


@pytest.fixture
def simulator():
    return TelemetrySimulator()


@pytest.fixture
def agent(monkeypatch):
    """Agent with mocked Groq API call."""
    a = KuiperOpsAgent.__new__(KuiperOpsAgent)
    a.api_key = "test-key"
    a._incident_store = {}

    def mock_groq(telemetry, anomaly_type):
        return {
            "diagnosis": "Test diagnosis for simulation.",
            "root_cause": "Simulated root cause.",
            "recommended_actions": ["Action 1", "Action 2", "Action 3"],
            "estimated_resolution_time": "15 minutes",
        }
    a._call_groq = mock_groq
    return a


class TestTelemetrySimulator:
    def test_normal_telemetry_in_range(self, simulator):
        event = simulator.generate_normal("KP-SAT-001")
        assert -70 <= event.signal_strength_dbm <= -50
        assert 20 <= event.latency_ms <= 60
        assert 0 <= event.packet_loss_pct <= 2
        assert 550 <= event.altitude_km <= 560

    def test_signal_loss_anomaly(self, simulator):
        event = simulator.generate_anomaly("KP-SAT-001", AnomalyType.SIGNAL_LOSS)
        assert event.signal_strength_dbm < -90
        assert event.packet_loss_pct > 40

    def test_high_latency_anomaly(self, simulator):
        event = simulator.generate_anomaly("KP-SAT-001", AnomalyType.HIGH_LATENCY)
        assert event.latency_ms > 800

    def test_thermal_anomaly(self, simulator):
        event = simulator.generate_anomaly("KP-SAT-001", AnomalyType.THERMAL_ANOMALY)
        assert event.temperature_celsius > 60

    def test_batch_generation(self, simulator):
        events = simulator.generate_batch("KP-SAT-001", count=10)
        assert len(events) == 10

    def test_batch_with_injected_anomaly(self, simulator):
        events = simulator.generate_batch(
            "KP-SAT-001", count=10, inject_anomaly=AnomalyType.SIGNAL_LOSS
        )
        # Last 3 events should be anomalous
        assert events[-1].signal_strength_dbm < -90


class TestAnomalyDetection:
    def test_detects_signal_loss(self, agent, simulator):
        events = simulator.generate_batch(
            "KP-SAT-001", count=10, inject_anomaly=AnomalyType.SIGNAL_LOSS
        )
        detected = agent.detect_anomaly(events)
        assert detected == AnomalyType.SIGNAL_LOSS

    def test_detects_high_latency(self, agent, simulator):
        events = simulator.generate_batch(
            "KP-SAT-002", count=10, inject_anomaly=AnomalyType.HIGH_LATENCY
        )
        detected = agent.detect_anomaly(events)
        assert detected == AnomalyType.HIGH_LATENCY

    def test_normal_telemetry_no_anomaly(self, agent, simulator):
        events = simulator.generate_batch("KP-SAT-003", count=10)
        detected = agent.detect_anomaly(events)
        assert detected == AnomalyType.UNKNOWN


class TestIncidentDiagnosis:
    def test_diagnose_creates_incident(self, agent, simulator):
        events = simulator.generate_batch(
            "KP-SAT-001", count=10, inject_anomaly=AnomalyType.SIGNAL_LOSS
        )
        incident = agent.diagnose(events)

        assert incident.incident_id.startswith("INC-")
        assert incident.satellite_id == "KP-SAT-001"
        assert incident.severity == Severity.CRITICAL
        assert incident.status == IncidentStatus.OPEN
        assert len(incident.recommended_actions) > 0

    def test_incident_stored(self, agent, simulator):
        events = simulator.generate_batch(
            "KP-SAT-002", count=10, inject_anomaly=AnomalyType.HIGH_LATENCY
        )
        incident = agent.diagnose(events)
        retrieved = agent.get_incident(incident.incident_id)
        assert retrieved is not None
        assert retrieved.incident_id == incident.incident_id

    def test_resolve_incident(self, agent, simulator):
        events = simulator.generate_batch(
            "KP-SAT-003", count=10, inject_anomaly=AnomalyType.PACKET_LOSS
        )
        incident = agent.diagnose(events)
        resolved = agent.resolve_incident(incident.incident_id)

        assert resolved.status == IncidentStatus.RESOLVED
        assert resolved.resolved_at is not None

    def test_get_all_incidents(self, agent, simulator):
        for sat in ["KP-SAT-001", "KP-SAT-002"]:
            events = simulator.generate_batch(
                sat, count=10, inject_anomaly=AnomalyType.SIGNAL_LOSS
            )
            agent.diagnose(events)

        all_incidents = agent.get_all_incidents()
        assert len(all_incidents) == 2
