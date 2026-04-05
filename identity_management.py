"""
LMAX Service Desk Operations Simulator
Identity Management: Active Directory, Entra ID, M365 user lifecycle.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict

from models import ADUser


def get_sample_users() -> List[ADUser]:
    return [
        ADUser("jsmith", "John Smith", "jsmith@lmax.com", "Trading",
               is_active=True, groups=["Traders", "M365-E3", "VPN-Users"],
               m365_licensed=True, intune_enrolled=True,
               last_password_reset=datetime.now() - timedelta(days=45)),
        ADUser("alewis", "Alice Lewis", "alewis@lmax.com", "Compliance",
               is_active=True, groups=["Compliance-Team", "M365-E3", "SharePoint-Compliance"],
               m365_licensed=True, intune_enrolled=True,
               last_password_reset=datetime.now() - timedelta(days=30)),
        ADUser("bpatel", "Bob Patel", "bpatel@lmax.com", "Technology",
               is_active=True, groups=["IT-Support", "M365-E3", "AD-Admins"],
               m365_licensed=True, intune_enrolled=True,
               last_password_reset=datetime.now() - timedelta(days=10)),
        ADUser("cchen", "Carol Chen", "cchen@lmax.com", "Development",
               is_active=True, groups=["Developers", "M365-E3", "GitHub-Access", "Docker-Users"],
               m365_licensed=True, intune_enrolled=False,
               last_password_reset=datetime.now() - timedelta(days=60)),
        ADUser("dold_account", "Departed User", "dold@lmax.com", "Operations",
               is_active=False, groups=[],
               m365_licensed=False, intune_enrolled=False),
        ADUser("enewjoiner", "Emma Newjoiner", "enewjoiner@lmax.com", "Risk",
               is_active=False, groups=[],
               m365_licensed=False, intune_enrolled=False),
    ]


class ActiveDirectoryManager:
    """Simulates AD/Entra ID user lifecycle operations."""

    def __init__(self, users: Optional[List[ADUser]] = None):
        self.users: Dict[str, ADUser] = {}
        for user in (users or get_sample_users()):
            self.users[user.username] = user

    def get_user(self, username: str) -> Optional[ADUser]:
        return self.users.get(username)

    def provision_user(self, username: str, display_name: str, email: str,
                       department: str, groups: Optional[List[str]] = None) -> ADUser:
        """Create a new AD/Entra ID user (new joiner provisioning)."""
        if username in self.users:
            raise ValueError(f"User {username} already exists")
        user = ADUser(
            username=username,
            display_name=display_name,
            email=email,
            department=department,
            is_active=True,
            groups=groups or [],
            m365_licensed=False,
            intune_enrolled=False,
            last_password_reset=datetime.now(),
        )
        self.users[username] = user
        return user

    def deprovision_user(self, username: str) -> ADUser:
        """Disable and remove group membership (leaver offboarding)."""
        user = self.users.get(username)
        if not user:
            raise ValueError(f"User {username} not found")
        user.is_active = False
        user.groups = []
        user.m365_licensed = False
        user.intune_enrolled = False
        return user

    def reset_password(self, username: str) -> ADUser:
        """Reset user password and record timestamp."""
        user = self.users.get(username)
        if not user:
            raise ValueError(f"User {username} not found")
        user.last_password_reset = datetime.now()
        return user

    def add_to_group(self, username: str, group: str) -> ADUser:
        user = self.users.get(username)
        if not user:
            raise ValueError(f"User {username} not found")
        if group not in user.groups:
            user.groups.append(group)
        return user

    def remove_from_group(self, username: str, group: str) -> ADUser:
        user = self.users.get(username)
        if not user:
            raise ValueError(f"User {username} not found")
        if group in user.groups:
            user.groups.remove(group)
        return user

    def assign_m365_license(self, username: str) -> ADUser:
        user = self.users.get(username)
        if not user:
            raise ValueError(f"User {username} not found")
        user.m365_licensed = True
        return user

    def enrol_intune(self, username: str) -> ADUser:
        user = self.users.get(username)
        if not user:
            raise ValueError(f"User {username} not found")
        user.intune_enrolled = True
        return user

    def get_inactive_users(self) -> List[ADUser]:
        return [u for u in self.users.values() if not u.is_active]

    def get_unlicensed_active_users(self) -> List[ADUser]:
        return [u for u in self.users.values()
                if u.is_active and not u.m365_licensed]

    def get_users_needing_password_reset(self, max_days: int = 90) -> List[ADUser]:
        """Return active users whose password hasn't been reset within max_days."""
        threshold = datetime.now() - timedelta(days=max_days)
        return [u for u in self.users.values()
                if u.is_active and
                (u.last_password_reset is None or u.last_password_reset < threshold)]

    def run_access_review(self) -> Dict[str, List[str]]:
        """Generate access review report for compliance."""
        report: Dict[str, List[str]] = {
            "stale_accounts": [u.username for u in self.get_inactive_users()],
            "unlicensed_active": [u.username for u in self.get_unlicensed_active_users()],
            "password_expiry_risk": [
                u.username for u in self.get_users_needing_password_reset(60)
            ],
            "unenrolled_in_intune": [
                u.username for u in self.users.values()
                if u.is_active and not u.intune_enrolled
            ],
        }
        return report

    def get_all_active_users(self) -> List[ADUser]:
        return [u for u in self.users.values() if u.is_active]

    @property
    def total_users(self) -> int:
        return len(self.users)

    @property
    def active_count(self) -> int:
        return sum(1 for u in self.users.values() if u.is_active)
