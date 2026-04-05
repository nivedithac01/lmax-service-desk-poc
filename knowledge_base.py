"""
LMAX Service Desk Operations Simulator
Knowledge Base: service desk documentation, runbooks, self-service articles.
"""

from typing import List, Optional, Dict

from models import KnowledgeArticle, TicketCategory, Platform


def get_sample_articles() -> List[KnowledgeArticle]:
    return [
        KnowledgeArticle(
            "KB001", "Reset Active Directory / M365 Password",
            TicketCategory.IDENTITY,
            "User locked out of AD account or needs password reset",
            [
                "Open Active Directory Users and Computers",
                "Locate the user account",
                "Right-click > Reset Password",
                "Uncheck 'User must change password' if temporary access needed",
                "Confirm M365 sync via Azure AD Connect or wait 30 min",
            ],
            [Platform.WINDOWS, Platform.M365],
            "bpatel", view_count=87, helpful_votes=74
        ),
        KnowledgeArticle(
            "KB002", "Troubleshoot VPN Connectivity Issues",
            TicketCategory.NETWORKING,
            "User cannot connect via VPN or VPN drops frequently",
            [
                "Confirm the VPN client version is up to date",
                "Check if the VPN concentrator is reachable: ping vpn01.lmax.com",
                "Review VPN logs for authentication failures",
                "Check DNS resolution: nslookup vpn01.lmax.com",
                "If DHCP lease expired, release and renew: ipconfig /release && ipconfig /renew",
                "Escalate to Infrastructure if concentrator shows high utilisation in Icinga",
            ],
            [Platform.WINDOWS, Platform.MACOS, Platform.NETWORK],
            "bpatel", view_count=65, helpful_votes=58
        ),
        KnowledgeArticle(
            "KB003", "New Joiner Provisioning Checklist",
            TicketCategory.GENERAL,
            "Steps to provision a new employee in Active Directory, M365, and Intune",
            [
                "Create AD user account with correct OU and group membership",
                "Assign M365 E3 license in Azure Admin Centre",
                "Enrol device in Intune — send user the enrolment link",
                "Add user to required distribution groups and SharePoint sites",
                "Create Exchange Online mailbox and confirm mail flow",
                "Log ticket as resolved and notify HR",
            ],
            [Platform.WINDOWS, Platform.M365],
            "bpatel", view_count=42, helpful_votes=40
        ),
        KnowledgeArticle(
            "KB004", "Icinga Alert Triage — Trading Gateway",
            TicketCategory.MONITORING,
            "CRITICAL alert on gateway01.lmax.com response time",
            [
                "Acknowledge alert in Icinga immediately to stop escalation",
                "Check gateway latency: ping -n 10 gateway01.lmax.com",
                "Run TCP port check: Test-NetConnection gateway01.lmax.com -Port 443",
                "Check upstream provider status dashboard",
                "If latency > 100ms sustained, create P1 ticket and page Platform team",
                "Document all findings in ticket before escalation",
            ],
            [Platform.NETWORK, Platform.WINDOWS],
            "bpatel", view_count=30, helpful_votes=28
        ),
        KnowledgeArticle(
            "KB005", "Docker Container Restart Issues",
            TicketCategory.INFRASTRUCTURE,
            "Developer tool Docker container restarting repeatedly",
            [
                "SSH to the dev host: ssh bpatel@dev01.lmax.com",
                "Check container logs: docker logs <container_id> --tail=100",
                "Check container status: docker ps -a",
                "Review resource usage: docker stats",
                "If OOM kill: increase memory limit in docker-compose.yml",
                "Restart container: docker restart <container_id>",
                "If recurring, escalate to Platform team with logs attached",
            ],
            [Platform.DOCKER, Platform.LINUX],
            "bpatel", view_count=22, helpful_votes=18
        ),
        KnowledgeArticle(
            "KB006", "DNS/DHCP Troubleshooting",
            TicketCategory.NETWORKING,
            "Workstation cannot resolve hostnames or obtain IP address",
            [
                "Check current IP config: ipconfig /all (Windows) or ip addr (Linux)",
                "Test DNS resolution: nslookup internal.lmax.com",
                "Release and renew DHCP lease: ipconfig /release && ipconfig /renew",
                "If DNS fails, check secondary DNS server: nslookup internal.lmax.com 8.8.8.8",
                "Verify DHCP server lease pool availability in ITSM monitoring",
                "Escalate to Network team if DHCP pool >80% utilised",
            ],
            [Platform.WINDOWS, Platform.LINUX, Platform.NETWORK],
            "bpatel", view_count=55, helpful_votes=48
        ),
        KnowledgeArticle(
            "KB007", "SharePoint Access Permissions Issue",
            TicketCategory.IDENTITY,
            "User cannot access SharePoint site or document library",
            [
                "Confirm user has M365 license assigned",
                "Check SharePoint site membership in M365 Admin Centre",
                "Add user to the correct SharePoint group (Member / Visitor / Owner)",
                "Ask user to clear browser cache and retry",
                "If issue persists, check Conditional Access policies in Entra ID",
                "Document access change in ticket for audit trail",
            ],
            [Platform.M365],
            "bpatel", view_count=38, helpful_votes=33
        ),
        KnowledgeArticle(
            "KB008", "Windows Endpoint Imaging and Provisioning",
            TicketCategory.ENDPOINT,
            "Deploy a new or refreshed Windows endpoint for a staff member",
            [
                "Boot from WDS/MDT or connect to Intune autopilot",
                "Apply standard Windows 11 image with LMAX baseline config",
                "Join to domain via AD or enrol in Intune (Entra ID joined)",
                "Apply group policy: gpupdate /force",
                "Install standard software bundle (M365, VPN client, endpoint protection)",
                "Run asset tracking update in ITSM with serial number and assigned user",
            ],
            [Platform.WINDOWS, Platform.M365],
            "bpatel", view_count=19, helpful_votes=17
        ),
    ]


class KnowledgeBaseManager:
    """Manages service desk knowledge base articles."""

    def __init__(self, articles: Optional[List[KnowledgeArticle]] = None):
        self.articles: Dict[str, KnowledgeArticle] = {}
        for article in (articles or get_sample_articles()):
            self.articles[article.article_id] = article

    def search(self, query: str) -> List[KnowledgeArticle]:
        """Search articles by keyword in title or description."""
        q = query.lower()
        results = []
        for article in self.articles.values():
            if (q in article.title.lower() or
                    q in article.problem_description.lower()):
                results.append(article)
        return sorted(results, key=lambda a: a.usefulness_score, reverse=True)

    def get_by_category(self, category: TicketCategory) -> List[KnowledgeArticle]:
        return [a for a in self.articles.values() if a.category == category]

    def get_by_platform(self, platform: Platform) -> List[KnowledgeArticle]:
        return [a for a in self.articles.values() if platform in a.applicable_platforms]

    def record_view(self, article_id: str) -> KnowledgeArticle:
        article = self.articles.get(article_id)
        if not article:
            raise ValueError(f"Article {article_id} not found")
        article.view_count += 1
        return article

    def record_helpful_vote(self, article_id: str) -> KnowledgeArticle:
        article = self.articles.get(article_id)
        if not article:
            raise ValueError(f"Article {article_id} not found")
        article.helpful_votes += 1
        return article

    def get_top_articles(self, n: int = 5) -> List[KnowledgeArticle]:
        """Return top N articles by usefulness score."""
        return sorted(
            self.articles.values(),
            key=lambda a: a.usefulness_score,
            reverse=True
        )[:n]

    def get_coverage_gaps(self, categories: List[TicketCategory]) -> List[TicketCategory]:
        """Identify categories with no knowledge articles."""
        covered = {a.category for a in self.articles.values()}
        return [c for c in categories if c not in covered]

    def add_article(self, article: KnowledgeArticle) -> KnowledgeArticle:
        self.articles[article.article_id] = article
        return article

    @property
    def total_articles(self) -> int:
        return len(self.articles)
