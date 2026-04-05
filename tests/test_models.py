"""Tests for models.py — data structures for LMAX service desk simulator."""

import pytest
from datetime import datetime, timedelta
from models import (
    SupportTicket, Priority, TicketStatus, TicketCategory, Platform,
    SupportTier, ADUser, NetworkDiagnostic, MonitoringAlert, KnowledgeArticle
)


class TestPriorityEnum:
    def test_all_priorities_defined(self):
        priorities = list(Priority)
        assert len(priorities) == 4

    def test_p1_critical_exists(self):
        assert Priority.P1_CRITICAL.value == "P1_CRITICAL"

    def test_p4_low_exists(self):
        assert Priority.P4_LOW.value == "P4_LOW"


class TestTicketStatus:
    def test_all_statuses(self):
        statuses = list(TicketStatus)
        assert len(statuses) == 7

    def test_resolved_status(self):
        assert TicketStatus.RESOLVED.value == "RESOLVED"

    def test_escalated_status(self):
        assert TicketStatus.ESCALATED.value == "ESCALATED"


class TestTicketCategory:
    def test_all_categories_defined(self):
        categories = list(TicketCategory)
        assert len(categories) == 8

    def test_networking_category(self):
        assert TicketCategory.NETWORKING.value == "NETWORKING"

    def test_monitoring_category(self):
        assert TicketCategory.MONITORING.value == "MONITORING"

    def test_identity_category(self):
        assert TicketCategory.IDENTITY.value == "IDENTITY"


class TestSupportTicket:
    def _make_ticket(self, status=TicketStatus.NEW,
                     priority=Priority.P3_MEDIUM,
                     sla_minutes=240) -> SupportTicket:
        return SupportTicket(
            ticket_id="T001",
            title="Test ticket",
            description="Test description",
            category=TicketCategory.ENDPOINT,
            priority=priority,
            platform=Platform.WINDOWS,
            created_at=datetime.now() - timedelta(minutes=30),
            reporter="user@lmax.com",
            status=status,
            sla_minutes=sla_minutes,
        )

    def test_is_resolved_true_for_resolved(self):
        t = self._make_ticket(status=TicketStatus.RESOLVED)
        assert t.is_resolved is True

    def test_is_resolved_true_for_closed(self):
        t = self._make_ticket(status=TicketStatus.CLOSED)
        assert t.is_resolved is True

    def test_is_resolved_false_for_new(self):
        t = self._make_ticket(status=TicketStatus.NEW)
        assert t.is_resolved is False

    def test_is_open_true_for_new(self):
        t = self._make_ticket(status=TicketStatus.NEW)
        assert t.is_open is True

    def test_is_open_false_for_resolved(self):
        t = self._make_ticket(status=TicketStatus.RESOLVED)
        assert t.is_open is False

    def test_age_minutes_positive(self):
        t = self._make_ticket()
        assert t.age_minutes >= 29  # at least 29 minutes old

    def test_within_sla_true_when_sla_generous(self):
        t = self._make_ticket(sla_minutes=1440)  # 24 hours
        assert t.within_sla is True

    def test_within_sla_false_when_sla_exceeded(self):
        t = self._make_ticket(sla_minutes=10)  # 10 min — ticket is 30 min old
        assert t.within_sla is False

    def test_within_sla_true_when_zero(self):
        t = self._make_ticket(sla_minutes=0)
        assert t.within_sla is True

    def test_age_minutes_uses_resolved_at_when_set(self):
        created = datetime.now() - timedelta(minutes=120)
        resolved = datetime.now() - timedelta(minutes=60)
        t = SupportTicket(
            ticket_id="T999", title="X", description="X",
            category=TicketCategory.GENERAL, priority=Priority.P4_LOW,
            platform=Platform.WINDOWS, created_at=created, reporter="x",
            status=TicketStatus.RESOLVED, resolved_at=resolved
        )
        assert 55 <= t.age_minutes <= 65


class TestADUser:
    def test_default_active(self):
        user = ADUser("jdoe", "John Doe", "jdoe@lmax.com", "IT")
        assert user.is_active is True

    def test_default_unlicensed(self):
        user = ADUser("jdoe", "John Doe", "jdoe@lmax.com", "IT")
        assert user.m365_licensed is False

    def test_default_unenrolled(self):
        user = ADUser("jdoe", "John Doe", "jdoe@lmax.com", "IT")
        assert user.intune_enrolled is False

    def test_default_groups_empty(self):
        user = ADUser("jdoe", "John Doe", "jdoe@lmax.com", "IT")
        assert user.groups == []


class TestNetworkDiagnostic:
    def test_healthy_when_all_ok(self):
        diag = NetworkDiagnostic(
            host="gateway01.lmax.com",
            reachable=True,
            latency_ms=5.0,
            packet_loss_pct=0.0,
            dns_resolved=True
        )
        assert diag.is_healthy is True

    def test_unhealthy_when_unreachable(self):
        diag = NetworkDiagnostic(
            host="gateway01.lmax.com",
            reachable=False,
            latency_ms=0.0,
            packet_loss_pct=100.0,
            dns_resolved=False
        )
        assert diag.is_healthy is False

    def test_unhealthy_when_high_latency(self):
        diag = NetworkDiagnostic(
            host="gateway01.lmax.com",
            reachable=True,
            latency_ms=150.0,
            packet_loss_pct=0.0,
            dns_resolved=True
        )
        assert diag.is_healthy is False

    def test_unhealthy_when_packet_loss(self):
        diag = NetworkDiagnostic(
            host="gateway01.lmax.com",
            reachable=True,
            latency_ms=5.0,
            packet_loss_pct=5.0,
            dns_resolved=True
        )
        assert diag.is_healthy is False

    def test_unhealthy_when_dns_fails(self):
        diag = NetworkDiagnostic(
            host="gateway01.lmax.com",
            reachable=True,
            latency_ms=5.0,
            packet_loss_pct=0.0,
            dns_resolved=False
        )
        assert diag.is_healthy is False


class TestMonitoringAlert:
    def _make_alert(self, severity="CRITICAL", linked_ticket_id=None) -> MonitoringAlert:
        return MonitoringAlert(
            alert_id="A001",
            service="trading-gateway",
            host="gateway01.lmax.com",
            severity=severity,
            message="Latency elevated",
            triggered_at=datetime.now(),
            linked_ticket_id=linked_ticket_id,
        )

    def test_needs_ticket_critical_no_ticket(self):
        alert = self._make_alert(severity="CRITICAL")
        assert alert.needs_ticket is True

    def test_needs_ticket_warning_no_ticket(self):
        alert = self._make_alert(severity="WARNING")
        assert alert.needs_ticket is True

    def test_no_ticket_needed_when_linked(self):
        alert = self._make_alert(severity="CRITICAL", linked_ticket_id="T001")
        assert alert.needs_ticket is False

    def test_ok_severity_no_ticket_needed(self):
        alert = self._make_alert(severity="OK")
        assert alert.needs_ticket is False

    def test_default_not_acknowledged(self):
        alert = self._make_alert()
        assert alert.acknowledged is False


class TestKnowledgeArticle:
    def test_usefulness_score_zero_when_no_views(self):
        article = KnowledgeArticle(
            "KB001", "Test", TicketCategory.GENERAL,
            "Problem", ["Step 1"], [Platform.WINDOWS], "author"
        )
        assert article.usefulness_score == 0.0

    def test_usefulness_score_calculated(self):
        article = KnowledgeArticle(
            "KB001", "Test", TicketCategory.GENERAL,
            "Problem", ["Step 1"], [Platform.WINDOWS], "author",
            view_count=10, helpful_votes=8
        )
        assert article.usefulness_score == 0.8

    def test_usefulness_score_full(self):
        article = KnowledgeArticle(
            "KB001", "Test", TicketCategory.GENERAL,
            "Problem", ["Step 1"], [Platform.WINDOWS], "author",
            view_count=5, helpful_votes=5
        )
        assert article.usefulness_score == 1.0
