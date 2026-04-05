"""Tests for identity_management.py — Active Directory / Entra ID user lifecycle."""

import pytest
from datetime import datetime, timedelta
from models import ADUser
from identity_management import ActiveDirectoryManager, get_sample_users


class TestGetSampleUsers:
    def test_returns_six_users(self):
        users = get_sample_users()
        assert len(users) == 6

    def test_includes_inactive_users(self):
        users = get_sample_users()
        inactive = [u for u in users if not u.is_active]
        assert len(inactive) >= 1


class TestProvisionUser:
    def setup_method(self):
        self.mgr = ActiveDirectoryManager()

    def test_provision_creates_user(self):
        user = self.mgr.provision_user("tnewuser", "Test User", "t@lmax.com", "Risk")
        assert "tnewuser" in self.mgr.users

    def test_provision_sets_active(self):
        user = self.mgr.provision_user("tnewuser2", "Test User2", "t2@lmax.com", "Risk")
        assert user.is_active is True

    def test_provision_sets_password_reset(self):
        user = self.mgr.provision_user("tnewuser3", "Test User3", "t3@lmax.com", "Risk")
        assert user.last_password_reset is not None

    def test_provision_duplicate_raises(self):
        self.mgr.provision_user("tnewuniq", "X", "x@lmax.com", "IT")
        with pytest.raises(ValueError):
            self.mgr.provision_user("tnewuniq", "Y", "y@lmax.com", "IT")

    def test_provision_with_groups(self):
        user = self.mgr.provision_user("tgrouped", "Grouped", "g@lmax.com", "Trading",
                                        groups=["Traders", "M365-E3"])
        assert "Traders" in user.groups
        assert "M365-E3" in user.groups


class TestDeprovisionUser:
    def setup_method(self):
        self.mgr = ActiveDirectoryManager()

    def test_deprovision_disables_user(self):
        user = self.mgr.deprovision_user("jsmith")
        assert user.is_active is False

    def test_deprovision_removes_groups(self):
        user = self.mgr.deprovision_user("jsmith")
        assert user.groups == []

    def test_deprovision_removes_m365_license(self):
        user = self.mgr.deprovision_user("jsmith")
        assert user.m365_licensed is False

    def test_deprovision_removes_intune(self):
        user = self.mgr.deprovision_user("jsmith")
        assert user.intune_enrolled is False

    def test_deprovision_unknown_user_raises(self):
        with pytest.raises(ValueError):
            self.mgr.deprovision_user("nonexistent_xyz")


class TestPasswordReset:
    def setup_method(self):
        self.mgr = ActiveDirectoryManager()

    def test_reset_updates_timestamp(self):
        before = datetime.now() - timedelta(seconds=1)
        user = self.mgr.reset_password("jsmith")
        assert user.last_password_reset > before

    def test_reset_unknown_user_raises(self):
        with pytest.raises(ValueError):
            self.mgr.reset_password("nobody_xyz")


class TestGroupManagement:
    def setup_method(self):
        self.mgr = ActiveDirectoryManager()

    def test_add_to_group(self):
        user = self.mgr.add_to_group("jsmith", "NewGroup")
        assert "NewGroup" in user.groups

    def test_add_to_group_no_duplicate(self):
        self.mgr.add_to_group("jsmith", "Traders")
        user = self.mgr.get_user("jsmith")
        assert user.groups.count("Traders") == 1

    def test_remove_from_group(self):
        user = self.mgr.remove_from_group("jsmith", "Traders")
        assert "Traders" not in user.groups

    def test_remove_nonexistent_group_ok(self):
        user = self.mgr.remove_from_group("jsmith", "NonExistentGroup")
        assert user is not None

    def test_add_to_group_unknown_user_raises(self):
        with pytest.raises(ValueError):
            self.mgr.add_to_group("nobody_xyz", "Group")


class TestLicenseAndIntune:
    def setup_method(self):
        self.mgr = ActiveDirectoryManager()

    def test_assign_m365_license(self):
        user = self.mgr.assign_m365_license("enewjoiner")
        assert user.m365_licensed is True

    def test_enrol_intune(self):
        user = self.mgr.enrol_intune("cchen")
        assert user.intune_enrolled is True

    def test_license_unknown_user_raises(self):
        with pytest.raises(ValueError):
            self.mgr.assign_m365_license("nobody_xyz")

    def test_intune_unknown_user_raises(self):
        with pytest.raises(ValueError):
            self.mgr.enrol_intune("nobody_xyz")


class TestAccessReview:
    def setup_method(self):
        self.mgr = ActiveDirectoryManager()

    def test_access_review_returns_dict(self):
        report = self.mgr.run_access_review()
        assert isinstance(report, dict)

    def test_access_review_has_stale_accounts(self):
        report = self.mgr.run_access_review()
        assert "stale_accounts" in report

    def test_access_review_finds_inactive_users(self):
        report = self.mgr.run_access_review()
        assert "dold_account" in report["stale_accounts"] or "enewjoiner" in report["stale_accounts"]

    def test_access_review_unenrolled_in_intune(self):
        report = self.mgr.run_access_review()
        assert "unenrolled_in_intune" in report
        assert "cchen" in report["unenrolled_in_intune"]

    def test_get_inactive_users(self):
        inactive = self.mgr.get_inactive_users()
        assert all(not u.is_active for u in inactive)

    def test_get_all_active_users(self):
        active = self.mgr.get_all_active_users()
        assert all(u.is_active for u in active)

    def test_total_users(self):
        assert self.mgr.total_users == 6

    def test_active_count(self):
        active_count = self.mgr.active_count
        assert active_count >= 1

    def test_get_users_needing_password_reset(self):
        users = self.mgr.get_users_needing_password_reset(max_days=30)
        # cchen has password 60 days old — should be in this list
        usernames = [u.username for u in users]
        assert "cchen" in usernames
