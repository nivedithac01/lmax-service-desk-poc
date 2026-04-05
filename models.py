"""
LMAX Service Desk Operations Simulator
Models: core data structures for fintech service desk support simulation.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, List


class Priority(Enum):
    P1_CRITICAL = "P1_CRITICAL"      # Trading halt / system down
    P2_HIGH = "P2_HIGH"              # Partial degradation / trading impacted
    P3_MEDIUM = "P3_MEDIUM"          # Individual user issue
    P4_LOW = "P4_LOW"                # Non-urgent request


class TicketStatus(Enum):
    NEW = "NEW"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    AWAITING_USER = "AWAITING_USER"
    ESCALATED = "ESCALATED"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class TicketCategory(Enum):
    ENDPOINT = "ENDPOINT"            # macOS / Windows hardware or OS
    NETWORKING = "NETWORKING"        # LAN, WAN, VPN, DNS, DHCP
    IDENTITY = "IDENTITY"            # Active Directory, Entra ID, M365
    MONITORING = "MONITORING"        # Icinga alerts, trading system alerts
    INFRASTRUCTURE = "INFRASTRUCTURE" # Server, Docker, Linux, AWS
    SECURITY = "SECURITY"            # Access review, patching, compliance
    AV_CONFERENCING = "AV_CONFERENCING"  # Meeting room A/V
    GENERAL = "GENERAL"              # Onboarding, provisioning, general request


class SupportTier(Enum):
    FIRST_LINE = "1st Line"
    SECOND_LINE = "2nd Line"
    INFRASTRUCTURE = "Infrastructure"
    PLATFORM = "Platform"
    VENDOR = "Vendor"


class Platform(Enum):
    MACOS = "macOS"
    WINDOWS = "Windows"
    LINUX = "Linux"
    CLOUD_AWS = "AWS"
    DOCKER = "Docker"
    NETWORK = "Network"
    M365 = "M365"


@dataclass
class SupportTicket:
    ticket_id: str
    title: str
    description: str
    category: TicketCategory
    priority: Priority
    platform: Optional[Platform]
    created_at: datetime
    reporter: str
    assigned_to: Optional[str] = None
    tier: SupportTier = SupportTier.FIRST_LINE
    status: TicketStatus = TicketStatus.NEW
    resolution_notes: Optional[str] = None
    resolved_at: Optional[datetime] = None
    sla_minutes: int = 0  # target resolution time in minutes
    escalation_reason: Optional[str] = None
    tags: List[str] = field(default_factory=list)

    @property
    def is_resolved(self) -> bool:
        return self.status in (TicketStatus.RESOLVED, TicketStatus.CLOSED)

    @property
    def is_open(self) -> bool:
        return not self.is_resolved

    @property
    def age_minutes(self) -> int:
        """Minutes since ticket was created."""
        if self.resolved_at:
            delta = self.resolved_at - self.created_at
        else:
            delta = datetime.now() - self.created_at
        return max(0, int(delta.total_seconds() / 60))

    @property
    def within_sla(self) -> bool:
        if self.sla_minutes == 0:
            return True
        return self.age_minutes <= self.sla_minutes


@dataclass
class ADUser:
    username: str
    display_name: str
    email: str
    department: str
    is_active: bool = True
    groups: List[str] = field(default_factory=list)
    m365_licensed: bool = False
    intune_enrolled: bool = False
    last_password_reset: Optional[datetime] = None


@dataclass
class NetworkDiagnostic:
    host: str
    reachable: bool
    latency_ms: float
    packet_loss_pct: float
    dns_resolved: bool
    timestamp: datetime = field(default_factory=datetime.now)

    @property
    def is_healthy(self) -> bool:
        return (self.reachable and
                self.latency_ms < 100 and
                self.packet_loss_pct < 1.0 and
                self.dns_resolved)


@dataclass
class MonitoringAlert:
    alert_id: str
    service: str
    host: str
    severity: str          # CRITICAL, WARNING, UNKNOWN, OK
    message: str
    triggered_at: datetime
    acknowledged: bool = False
    resolved: bool = False
    linked_ticket_id: Optional[str] = None

    @property
    def needs_ticket(self) -> bool:
        return self.severity in ("CRITICAL", "WARNING") and not self.linked_ticket_id


@dataclass
class KnowledgeArticle:
    article_id: str
    title: str
    category: TicketCategory
    problem_description: str
    resolution_steps: List[str]
    applicable_platforms: List[Platform]
    created_by: str
    view_count: int = 0
    helpful_votes: int = 0

    @property
    def usefulness_score(self) -> float:
        if self.view_count == 0:
            return 0.0
        return round(self.helpful_votes / self.view_count, 2)
