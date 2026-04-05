"""Tests for service_desk.py — incident management and SLA tracking."""

import pytest
from datetime import datetime, timedelta
from models import Priority, TicketStatus, TicketCategory, Platform, SupportTier
from service_desk import (
    get_sample_tickets, triage_ticket, assign_ticket, resolve_ticket,
    escalate_ticket, get_sla_breaches, get_open_tickets,
    get_tickets_by_priority, get_tickets_by_category,
    compute_sla_compliance, compute_resolution_rate,
    get_escalated_tickets, build_priority_queue, SLA_TARGETS
)


class TestSLATargets:
    def test_p1_sla_is_15_minutes(self):
        assert SLA_TARGETS[Priority.P1_CRITICAL] == 15

    def test_p2_sla_is_60_minutes(self):
        assert SLA_TARGETS[Priority.P2_HIGH] == 60

    def test_p3_sla_is_240_minutes(self):
        assert SLA_TARGETS[Priority.P3_MEDIUM] == 240

    def test_p4_sla_is_1440_minutes(self):
        assert SLA_TARGETS[Priority.P4_LOW] == 1440


class TestGetSampleTickets:
    def test_returns_twelve_tickets(self):
        tickets = get_sample_tickets()
        assert len(tickets) == 12

    def test_all_have_ticket_ids(self):
        tickets = get_sample_tickets()
        for t in tickets:
            assert t.ticket_id.startswith("T")

    def test_includes_p1_critical(self):
        tickets = get_sample_tickets()
        p1 = [t for t in tickets if t.priority == Priority.P1_CRITICAL]
        assert len(p1) >= 1

    def test_includes_networking_tickets(self):
        tickets = get_sample_tickets()
        network = [t for t in tickets if t.category == TicketCategory.NETWORKING]
        assert len(network) >= 1


class TestTriageTicket:
    def _make_ticket(self, priority=Priority.P3_MEDIUM, category=TicketCategory.ENDPOINT):
        from models import SupportTicket
        return SupportTicket(
            ticket_id="T001", title="Test", description="Test",
            category=category, priority=priority,
            platform=Platform.WINDOWS,
            created_at=datetime.now(), reporter="user@lmax.com"
        )

    def test_triage_sets_sla_minutes(self):
        ticket = self._make_ticket(Priority.P3_MEDIUM)
        triaged = triage_ticket(ticket)
        assert triaged.sla_minutes == 240

    def test_triage_p1_sets_second_line(self):
        ticket = self._make_ticket(Priority.P1_CRITICAL)
        triaged = triage_ticket(ticket)
        assert triaged.tier == SupportTier.SECOND_LINE

    def test_triage_infrastructure_sets_second_line(self):
        ticket = self._make_ticket(Priority.P3_MEDIUM, TicketCategory.INFRASTRUCTURE)
        triaged = triage_ticket(ticket)
        assert triaged.tier == SupportTier.SECOND_LINE

    def test_triage_monitoring_sets_second_line(self):
        ticket = self._make_ticket(Priority.P2_HIGH, TicketCategory.MONITORING)
        triaged = triage_ticket(ticket)
        assert triaged.tier == SupportTier.SECOND_LINE

    def test_triage_endpoint_sets_first_line(self):
        ticket = self._make_ticket(Priority.P3_MEDIUM, TicketCategory.ENDPOINT)
        triaged = triage_ticket(ticket)
        assert triaged.tier == SupportTier.FIRST_LINE

    def test_triage_sets_status_assigned(self):
        ticket = self._make_ticket()
        triaged = triage_ticket(ticket)
        assert triaged.status == TicketStatus.ASSIGNED

    def test_triage_p4_sets_1440_sla(self):
        ticket = self._make_ticket(Priority.P4_LOW)
        triaged = triage_ticket(ticket)
        assert triaged.sla_minutes == 1440


class TestAssignTicket:
    def _make_ticket(self):
        from models import SupportTicket
        return SupportTicket(
            ticket_id="T001", title="Test", description="Test",
            category=TicketCategory.ENDPOINT, priority=Priority.P3_MEDIUM,
            platform=Platform.WINDOWS,
            created_at=datetime.now(), reporter="user@lmax.com"
        )

    def test_assign_sets_engineer(self):
        t = assign_ticket(self._make_ticket(), "bpatel")
        assert t.assigned_to == "bpatel"

    def test_assign_sets_in_progress(self):
        t = assign_ticket(self._make_ticket(), "bpatel")
        assert t.status == TicketStatus.IN_PROGRESS


class TestResolveTicket:
    def _make_ticket(self):
        from models import SupportTicket
        return SupportTicket(
            ticket_id="T001", title="Test", description="Test",
            category=TicketCategory.IDENTITY, priority=Priority.P3_MEDIUM,
            platform=Platform.M365,
            created_at=datetime.now(), reporter="user@lmax.com"
        )

    def test_resolve_sets_resolved_status(self):
        t = resolve_ticket(self._make_ticket(), "Password reset via AD")
        assert t.status == TicketStatus.RESOLVED

    def test_resolve_sets_notes(self):
        t = resolve_ticket(self._make_ticket(), "Password reset via AD")
        assert t.resolution_notes == "Password reset via AD"

    def test_resolve_sets_timestamp(self):
        t = resolve_ticket(self._make_ticket(), "Fixed")
        assert t.resolved_at is not None

    def test_resolve_uses_provided_timestamp(self):
        ts = datetime(2026, 1, 15, 10, 30)
        t = resolve_ticket(self._make_ticket(), "Fixed", resolved_at=ts)
        assert t.resolved_at == ts


class TestEscalateTicket:
    def _make_ticket(self):
        from models import SupportTicket
        return SupportTicket(
            ticket_id="T001", title="Test", description="Test",
            category=TicketCategory.INFRASTRUCTURE, priority=Priority.P2_HIGH,
            platform=Platform.DOCKER,
            created_at=datetime.now(), reporter="dev@lmax.com"
        )

    def test_escalate_sets_escalated_status(self):
        t = escalate_ticket(self._make_ticket(), "Docker issue needs Platform team")
        assert t.status == TicketStatus.ESCALATED

    def test_escalate_sets_reason(self):
        t = escalate_ticket(self._make_ticket(), "Docker issue needs Platform team")
        assert t.escalation_reason == "Docker issue needs Platform team"

    def test_escalate_default_tier(self):
        t = escalate_ticket(self._make_ticket(), "Reason")
        assert t.tier == SupportTier.INFRASTRUCTURE

    def test_escalate_custom_tier(self):
        t = escalate_ticket(self._make_ticket(), "Reason", SupportTier.PLATFORM)
        assert t.tier == SupportTier.PLATFORM


class TestSLAAndMetrics:
    def test_compute_sla_compliance_all_within(self):
        tickets = get_sample_tickets()
        # All tickets have large SLA — none should be breached
        for t in tickets:
            t.sla_minutes = 9999
        compliant, total, pct = compute_sla_compliance(tickets)
        assert pct == 100.0

    def test_compute_sla_compliance_none_within(self):
        tickets = get_sample_tickets()
        for t in tickets:
            t.sla_minutes = 1  # 1 minute SLA — all breached
        compliant, total, pct = compute_sla_compliance(tickets)
        assert pct == 0.0

    def test_compute_resolution_rate_zero_when_none_resolved(self):
        tickets = get_sample_tickets()
        rate = compute_resolution_rate(tickets)
        assert rate == 0.0

    def test_compute_resolution_rate_full_when_all_resolved(self):
        tickets = get_sample_tickets()
        for t in tickets:
            t.status = TicketStatus.RESOLVED
            t.resolved_at = datetime.now()
        rate = compute_resolution_rate(tickets)
        assert rate == 100.0

    def test_get_sla_breaches_returns_only_breached(self):
        tickets = get_sample_tickets()
        for t in tickets:
            t.sla_minutes = 1
        breaches = get_sla_breaches(tickets)
        assert len(breaches) > 0

    def test_get_open_tickets(self):
        tickets = get_sample_tickets()
        open_t = get_open_tickets(tickets)
        assert len(open_t) == len(tickets)  # all start open

    def test_get_tickets_by_priority(self):
        tickets = get_sample_tickets()
        p1 = get_tickets_by_priority(tickets, Priority.P1_CRITICAL)
        assert all(t.priority == Priority.P1_CRITICAL for t in p1)

    def test_get_tickets_by_category(self):
        tickets = get_sample_tickets()
        net = get_tickets_by_category(tickets, TicketCategory.NETWORKING)
        assert all(t.category == TicketCategory.NETWORKING for t in net)

    def test_build_priority_queue_p1_first(self):
        tickets = get_sample_tickets()
        queue = build_priority_queue(tickets)
        assert queue[0].priority == Priority.P1_CRITICAL

    def test_get_escalated_tickets_empty_initially(self):
        tickets = get_sample_tickets()
        escalated = get_escalated_tickets(tickets)
        assert escalated == []
