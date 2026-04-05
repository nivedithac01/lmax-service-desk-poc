"""Tests for monitoring.py — Icinga-style alert management and network diagnostics."""

import pytest
from datetime import datetime
from models import MonitoringAlert
from monitoring import (
    AlertManager, simulate_network_diagnostic, simulate_unreachable_host,
    run_network_health_check, get_sample_alerts
)


class TestGetSampleAlerts:
    def test_returns_eight_alerts(self):
        alerts = get_sample_alerts()
        assert len(alerts) == 8

    def test_has_critical_alerts(self):
        alerts = get_sample_alerts()
        critical = [a for a in alerts if a.severity == "CRITICAL"]
        assert len(critical) >= 1

    def test_has_ok_alert(self):
        alerts = get_sample_alerts()
        ok = [a for a in alerts if a.severity == "OK"]
        assert len(ok) >= 1


class TestAlertManager:
    def setup_method(self):
        self.mgr = AlertManager()

    def test_get_active_alerts(self):
        active = self.mgr.get_active_alerts()
        assert len(active) > 0

    def test_get_critical_alerts(self):
        critical = self.mgr.get_critical_alerts()
        assert all(a.severity == "CRITICAL" for a in critical)

    def test_get_warning_alerts(self):
        warnings = self.mgr.get_warning_alerts()
        assert all(a.severity == "WARNING" for a in warnings)

    def test_acknowledge_alert(self):
        alert = self.mgr.acknowledge_alert("A001")
        assert alert.acknowledged is True

    def test_acknowledge_alert_with_ticket(self):
        alert = self.mgr.acknowledge_alert("A002", ticket_id="T005")
        assert alert.linked_ticket_id == "T005"

    def test_acknowledge_unknown_raises(self):
        with pytest.raises(ValueError):
            self.mgr.acknowledge_alert("UNKNOWN999")

    def test_resolve_alert(self):
        alert = self.mgr.resolve_alert("A001")
        assert alert.resolved is True

    def test_resolve_unknown_raises(self):
        with pytest.raises(ValueError):
            self.mgr.resolve_alert("UNKNOWN999")

    def test_get_unacknowledged_alerts(self):
        unack = self.mgr.get_unacknowledged_alerts()
        assert all(not a.acknowledged for a in unack)

    def test_get_alerts_needing_tickets(self):
        needing = self.mgr.get_alerts_needing_tickets()
        assert all(a.severity in ("CRITICAL", "WARNING") for a in needing)

    def test_get_trading_system_alerts(self):
        trading = self.mgr.get_trading_system_alerts()
        # trading-gateway and market-data-feed are trading services
        services = {a.service for a in trading}
        assert "trading-gateway" in services or "market-data-feed" in services

    def test_compute_alert_summary(self):
        summary = self.mgr.compute_alert_summary()
        assert "total_active" in summary
        assert "critical" in summary
        assert "warning" in summary
        assert "acknowledged" in summary
        assert "unacknowledged" in summary
        assert summary["total_active"] >= 0

    def test_summary_counts_consistent(self):
        summary = self.mgr.compute_alert_summary()
        assert summary["acknowledged"] + summary["unacknowledged"] == summary["total_active"]

    def test_add_alert(self):
        new_alert = MonitoringAlert(
            "A999", "test-service", "test01.lmax.com",
            "WARNING", "Test alert", datetime.now()
        )
        self.mgr.add_alert(new_alert)
        assert "A999" in self.mgr.alerts

    def test_resolved_alert_not_in_active(self):
        self.mgr.resolve_alert("A007")  # A007 is already resolved in sample
        active = self.mgr.get_active_alerts()
        active_ids = {a.alert_id for a in active}
        # A007 is already resolved — verify it's not counted
        assert "A007" not in active_ids


class TestNetworkDiagnostic:
    def test_simulate_returns_diagnostic(self):
        diag = simulate_network_diagnostic("gateway01.lmax.com")
        assert diag.host == "gateway01.lmax.com"
        assert diag.latency_ms >= 0

    def test_simulate_reachable(self):
        diag = simulate_network_diagnostic("gateway01.lmax.com")
        assert diag.reachable is True

    def test_simulate_dns_resolved(self):
        diag = simulate_network_diagnostic("dns01.lmax.com")
        assert diag.dns_resolved is True

    def test_simulate_unreachable_host(self):
        diag = simulate_unreachable_host("dead-host.lmax.com")
        assert diag.reachable is False

    def test_simulate_unreachable_not_healthy(self):
        diag = simulate_unreachable_host("dead-host.lmax.com")
        assert diag.is_healthy is False

    def test_simulate_unreachable_full_packet_loss(self):
        diag = simulate_unreachable_host("dead-host.lmax.com")
        assert diag.packet_loss_pct == 100.0

    def test_vpn_host_has_latency(self):
        diag = simulate_network_diagnostic("vpn01.lmax.com")
        assert diag.latency_ms > 0

    def test_dns_host_elevated_latency(self):
        diag = simulate_network_diagnostic("dns01.lmax.com")
        assert diag.latency_ms >= 50  # DNS host is intentionally elevated


class TestRunNetworkHealthCheck:
    def test_returns_tuple(self):
        result = run_network_health_check(["gateway01.lmax.com"])
        assert isinstance(result, tuple)
        assert len(result) == 3

    def test_healthy_plus_unhealthy_equals_total(self):
        hosts = ["gateway01.lmax.com", "vpn01.lmax.com", "dns01.lmax.com"]
        healthy, total, unhealthy = run_network_health_check(hosts)
        assert healthy + len(unhealthy) == total
        assert total == len(hosts)

    def test_empty_host_list(self):
        healthy, total, unhealthy = run_network_health_check([])
        assert total == 0
        assert healthy == 0
        assert unhealthy == []
