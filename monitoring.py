"""
LMAX Service Desk Operations Simulator
Monitoring: Icinga-style alert simulation, network diagnostics, trading system health.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple
import random

from models import MonitoringAlert, NetworkDiagnostic


def get_sample_alerts() -> List[MonitoringAlert]:
    base = datetime.now() - timedelta(minutes=60)
    return [
        MonitoringAlert("A001", "trading-gateway", "gateway01.lmax.com",
                        "CRITICAL", "Response time > 500ms on FX trading gateway",
                        base - timedelta(minutes=15)),
        MonitoringAlert("A002", "vpn-concentrator", "vpn01.lmax.com",
                        "WARNING", "VPN tunnel utilisation at 85%",
                        base - timedelta(minutes=45)),
        MonitoringAlert("A003", "dns-resolver", "dns01.lmax.com",
                        "WARNING", "DNS query latency elevated (>50ms)",
                        base - timedelta(minutes=30)),
        MonitoringAlert("A004", "market-data-feed", "mktdata01.lmax.com",
                        "CRITICAL", "Market data feed disconnected from upstream provider",
                        base - timedelta(minutes=5)),
        MonitoringAlert("A005", "windows-endpoint", "trader-ws01.lmax.com",
                        "WARNING", "Disk utilisation at 90% on C: drive",
                        base - timedelta(minutes=120)),
        MonitoringAlert("A006", "docker-service", "dev01.lmax.com",
                        "WARNING", "Container lmax-dev-tools restarted 3 times in 1h",
                        base - timedelta(minutes=60)),
        MonitoringAlert("A007", "backup-job", "backup01.lmax.com",
                        "OK", "Nightly backup completed successfully",
                        base - timedelta(hours=8), resolved=True),
        MonitoringAlert("A008", "dhcp-server", "dhcp01.lmax.com",
                        "WARNING", "DHCP pool utilisation at 78%",
                        base - timedelta(minutes=200)),
    ]


def simulate_network_diagnostic(host: str) -> NetworkDiagnostic:
    """Simulate a ping/DNS health check for a given host."""
    # Deterministic simulation based on host name
    if "gateway" in host or "trading" in host:
        latency = 0.8 + (hash(host) % 10) * 0.05  # slightly elevated
        loss = 0.0
    elif "vpn" in host:
        latency = 15.0 + (hash(host) % 20)
        loss = 2.0 if "fail" in host else 0.5
    elif "dns" in host:
        latency = 55.0  # elevated
        loss = 0.0
    else:
        latency = max(0.1, (hash(host) % 30) * 0.5)
        loss = 0.0

    return NetworkDiagnostic(
        host=host,
        reachable=True,
        latency_ms=round(latency, 2),
        packet_loss_pct=loss,
        dns_resolved=True,
        timestamp=datetime.now(),
    )


def simulate_unreachable_host(host: str) -> NetworkDiagnostic:
    """Simulate a host that is down."""
    return NetworkDiagnostic(
        host=host,
        reachable=False,
        latency_ms=0.0,
        packet_loss_pct=100.0,
        dns_resolved=False,
        timestamp=datetime.now(),
    )


class AlertManager:
    """Simulates Icinga-style monitoring alert management."""

    def __init__(self, alerts: Optional[List[MonitoringAlert]] = None):
        self.alerts: Dict[str, MonitoringAlert] = {}
        for alert in (alerts or get_sample_alerts()):
            self.alerts[alert.alert_id] = alert

    def get_active_alerts(self) -> List[MonitoringAlert]:
        """Return unresolved alerts."""
        return [a for a in self.alerts.values() if not a.resolved]

    def get_critical_alerts(self) -> List[MonitoringAlert]:
        return [a for a in self.get_active_alerts() if a.severity == "CRITICAL"]

    def get_warning_alerts(self) -> List[MonitoringAlert]:
        return [a for a in self.get_active_alerts() if a.severity == "WARNING"]

    def acknowledge_alert(self, alert_id: str, ticket_id: Optional[str] = None) -> MonitoringAlert:
        alert = self.alerts.get(alert_id)
        if not alert:
            raise ValueError(f"Alert {alert_id} not found")
        alert.acknowledged = True
        if ticket_id:
            alert.linked_ticket_id = ticket_id
        return alert

    def resolve_alert(self, alert_id: str) -> MonitoringAlert:
        alert = self.alerts.get(alert_id)
        if not alert:
            raise ValueError(f"Alert {alert_id} not found")
        alert.resolved = True
        return alert

    def get_unacknowledged_alerts(self) -> List[MonitoringAlert]:
        return [a for a in self.get_active_alerts() if not a.acknowledged]

    def get_alerts_needing_tickets(self) -> List[MonitoringAlert]:
        return [a for a in self.get_active_alerts() if a.needs_ticket]

    def get_trading_system_alerts(self) -> List[MonitoringAlert]:
        trading_services = {"trading-gateway", "market-data-feed", "order-matching-engine"}
        return [a for a in self.get_active_alerts() if a.service in trading_services]

    def compute_alert_summary(self) -> Dict[str, int]:
        active = self.get_active_alerts()
        return {
            "total_active": len(active),
            "critical": sum(1 for a in active if a.severity == "CRITICAL"),
            "warning": sum(1 for a in active if a.severity == "WARNING"),
            "acknowledged": sum(1 for a in active if a.acknowledged),
            "unacknowledged": sum(1 for a in active if not a.acknowledged),
            "needing_tickets": len(self.get_alerts_needing_tickets()),
            "trading_alerts": len(self.get_trading_system_alerts()),
        }

    def add_alert(self, alert: MonitoringAlert) -> MonitoringAlert:
        self.alerts[alert.alert_id] = alert
        return alert


def run_network_health_check(hosts: List[str]) -> Tuple[int, int, List[str]]:
    """Run diagnostics on a list of hosts. Returns (healthy, total, unhealthy_hosts)."""
    unhealthy = []
    for host in hosts:
        diag = simulate_network_diagnostic(host)
        if not diag.is_healthy:
            unhealthy.append(host)
    healthy = len(hosts) - len(unhealthy)
    return healthy, len(hosts), unhealthy
