"""
LMAX Service Desk Operations Simulator
Service Desk: incident management, triage, SLA tracking, escalation.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple

from models import (
    SupportTicket, Priority, TicketStatus, TicketCategory,
    Platform, SupportTier
)

# SLA targets in minutes per priority
SLA_TARGETS: Dict[Priority, int] = {
    Priority.P1_CRITICAL: 15,
    Priority.P2_HIGH: 60,
    Priority.P3_MEDIUM: 240,
    Priority.P4_LOW: 1440,
}


def get_sample_tickets() -> List[SupportTicket]:
    base = datetime.now() - timedelta(hours=2)
    return [
        SupportTicket("T001", "Trading platform unresponsive", "Traders cannot log in to trading terminal",
                      TicketCategory.INFRASTRUCTURE, Priority.P1_CRITICAL, Platform.WINDOWS,
                      base - timedelta(minutes=10), "trading_floor@lmax.com", sla_minutes=15),
        SupportTicket("T002", "VPN connection dropping for remote users", "Multiple remote users report VPN drops every 15 min",
                      TicketCategory.NETWORKING, Priority.P2_HIGH, Platform.NETWORK,
                      base - timedelta(minutes=50), "support@lmax.com", sla_minutes=60),
        SupportTicket("T003", "Laptop screen issue on MacBook Pro", "Screen flickering on M1 MacBook",
                      TicketCategory.ENDPOINT, Priority.P3_MEDIUM, Platform.MACOS,
                      base - timedelta(minutes=90), "user1@lmax.com", sla_minutes=240),
        SupportTicket("T004", "New joiner account setup required", "Provision AD, M365, Intune for new analyst",
                      TicketCategory.IDENTITY, Priority.P3_MEDIUM, Platform.M365,
                      base - timedelta(minutes=120), "hr@lmax.com", sla_minutes=240),
        SupportTicket("T005", "Icinga alert: high latency on trading gateway", "Alert triggered on gateway01.lmax.com",
                      TicketCategory.MONITORING, Priority.P2_HIGH, Platform.NETWORK,
                      base - timedelta(minutes=25), "monitoring@lmax.com", sla_minutes=60),
        SupportTicket("T006", "SharePoint permissions issue", "User cannot access compliance documents folder",
                      TicketCategory.IDENTITY, Priority.P3_MEDIUM, Platform.M365,
                      base - timedelta(minutes=200), "compliance@lmax.com", sla_minutes=240),
        SupportTicket("T007", "Docker container for dev tool crashing", "container lmax-dev-tools exits unexpectedly",
                      TicketCategory.INFRASTRUCTURE, Priority.P3_MEDIUM, Platform.DOCKER,
                      base - timedelta(minutes=60), "dev@lmax.com", sla_minutes=240),
        SupportTicket("T008", "Meeting room A/V not working", "Projector in board room won't connect",
                      TicketCategory.AV_CONFERENCING, Priority.P4_LOW, Platform.WINDOWS,
                      base - timedelta(minutes=300), "office@lmax.com", sla_minutes=1440),
        SupportTicket("T009", "Password reset request", "User locked out of AD account",
                      TicketCategory.IDENTITY, Priority.P3_MEDIUM, Platform.WINDOWS,
                      base - timedelta(minutes=30), "trader2@lmax.com", sla_minutes=240),
        SupportTicket("T010", "Windows 11 update causing print driver issues", "Shared printer offline after update",
                      TicketCategory.ENDPOINT, Priority.P3_MEDIUM, Platform.WINDOWS,
                      base - timedelta(minutes=180), "ops@lmax.com", sla_minutes=240),
        SupportTicket("T011", "AWS EC2 instance connectivity issue", "Dev team cannot SSH to dev01.aws.lmax.com",
                      TicketCategory.INFRASTRUCTURE, Priority.P3_MEDIUM, Platform.CLOUD_AWS,
                      base - timedelta(minutes=45), "devops@lmax.com", sla_minutes=240),
        SupportTicket("T012", "Office movers need DHCP lease renewal", "Workstations moved to new network segment",
                      TicketCategory.NETWORKING, Priority.P4_LOW, Platform.NETWORK,
                      base - timedelta(minutes=400), "facilities@lmax.com", sla_minutes=1440),
    ]


def triage_ticket(ticket: SupportTicket) -> SupportTicket:
    """Set SLA target and initial tier based on category and priority."""
    ticket.sla_minutes = SLA_TARGETS[ticket.priority]

    if ticket.priority == Priority.P1_CRITICAL:
        ticket.tier = SupportTier.SECOND_LINE
    elif ticket.category in (TicketCategory.INFRASTRUCTURE, TicketCategory.MONITORING):
        ticket.tier = SupportTier.SECOND_LINE
    elif ticket.category == TicketCategory.IDENTITY and "admin" in ticket.description.lower():
        ticket.tier = SupportTier.SECOND_LINE
    else:
        ticket.tier = SupportTier.FIRST_LINE

    ticket.status = TicketStatus.ASSIGNED
    return ticket


def assign_ticket(ticket: SupportTicket, engineer: str) -> SupportTicket:
    """Assign a ticket to an engineer."""
    ticket.assigned_to = engineer
    ticket.status = TicketStatus.IN_PROGRESS
    return ticket


def resolve_ticket(ticket: SupportTicket, resolution: str,
                   resolved_at: Optional[datetime] = None) -> SupportTicket:
    """Mark a ticket as resolved with notes."""
    ticket.resolution_notes = resolution
    ticket.resolved_at = resolved_at or datetime.now()
    ticket.status = TicketStatus.RESOLVED
    return ticket


def escalate_ticket(ticket: SupportTicket, reason: str,
                    target_tier: SupportTier = SupportTier.INFRASTRUCTURE) -> SupportTicket:
    """Escalate a ticket to a higher support tier."""
    ticket.escalation_reason = reason
    ticket.tier = target_tier
    ticket.status = TicketStatus.ESCALATED
    return ticket


def get_sla_breaches(tickets: List[SupportTicket]) -> List[SupportTicket]:
    """Return open tickets that have breached their SLA target."""
    return [t for t in tickets if t.is_open and not t.within_sla and t.sla_minutes > 0]


def get_open_tickets(tickets: List[SupportTicket]) -> List[SupportTicket]:
    return [t for t in tickets if t.is_open]


def get_tickets_by_priority(tickets: List[SupportTicket], priority: Priority) -> List[SupportTicket]:
    return [t for t in tickets if t.priority == priority]


def get_tickets_by_category(tickets: List[SupportTicket], category: TicketCategory) -> List[SupportTicket]:
    return [t for t in tickets if t.category == category]


def compute_sla_compliance(tickets: List[SupportTicket]) -> Tuple[int, int, float]:
    """Returns (compliant_count, total_with_sla, compliance_pct)."""
    eligible = [t for t in tickets if t.sla_minutes > 0]
    if not eligible:
        return 0, 0, 100.0
    compliant = [t for t in eligible if t.within_sla]
    pct = round(len(compliant) / len(eligible) * 100, 1)
    return len(compliant), len(eligible), pct


def compute_resolution_rate(tickets: List[SupportTicket]) -> float:
    """Percentage of tickets that are resolved/closed."""
    if not tickets:
        return 0.0
    resolved = sum(1 for t in tickets if t.is_resolved)
    return round(resolved / len(tickets) * 100, 1)


def get_escalated_tickets(tickets: List[SupportTicket]) -> List[SupportTicket]:
    return [t for t in tickets if t.status == TicketStatus.ESCALATED]


def build_priority_queue(tickets: List[SupportTicket]) -> List[SupportTicket]:
    """Sort open tickets by priority (P1 first) then by SLA urgency."""
    priority_order = {
        Priority.P1_CRITICAL: 0,
        Priority.P2_HIGH: 1,
        Priority.P3_MEDIUM: 2,
        Priority.P4_LOW: 3,
    }
    open_tickets = get_open_tickets(tickets)
    return sorted(
        open_tickets,
        key=lambda t: (priority_order[t.priority], t.age_minutes * -1)  # oldest high-priority first
    )
