"""Tests for knowledge_base.py — ITSM knowledge base management."""

import pytest
from models import TicketCategory, Platform, KnowledgeArticle
from knowledge_base import KnowledgeBaseManager, get_sample_articles


class TestGetSampleArticles:
    def test_returns_eight_articles(self):
        articles = get_sample_articles()
        assert len(articles) == 8

    def test_all_have_article_ids(self):
        articles = get_sample_articles()
        for a in articles:
            assert a.article_id.startswith("KB")

    def test_includes_identity_articles(self):
        articles = get_sample_articles()
        identity = [a for a in articles if a.category == TicketCategory.IDENTITY]
        assert len(identity) >= 1

    def test_includes_networking_articles(self):
        articles = get_sample_articles()
        network = [a for a in articles if a.category == TicketCategory.NETWORKING]
        assert len(network) >= 1


class TestKnowledgeBaseSearch:
    def setup_method(self):
        self.kb = KnowledgeBaseManager()

    def test_search_vpn_returns_results(self):
        results = self.kb.search("vpn")
        assert len(results) >= 1

    def test_search_password_returns_results(self):
        results = self.kb.search("password")
        assert len(results) >= 1

    def test_search_docker_returns_results(self):
        results = self.kb.search("docker")
        assert len(results) >= 1

    def test_search_no_match_returns_empty(self):
        results = self.kb.search("xyzxyzxyz_unlikely_query")
        assert results == []

    def test_search_results_sorted_by_usefulness(self):
        results = self.kb.search("windows")
        scores = [a.usefulness_score for a in results]
        assert scores == sorted(scores, reverse=True)

    def test_search_case_insensitive(self):
        lower = self.kb.search("vpn")
        upper = self.kb.search("VPN")
        assert len(lower) == len(upper)


class TestGetByCategory:
    def setup_method(self):
        self.kb = KnowledgeBaseManager()

    def test_get_identity_articles(self):
        articles = self.kb.get_by_category(TicketCategory.IDENTITY)
        assert all(a.category == TicketCategory.IDENTITY for a in articles)

    def test_get_networking_articles(self):
        articles = self.kb.get_by_category(TicketCategory.NETWORKING)
        assert all(a.category == TicketCategory.NETWORKING for a in articles)

    def test_get_by_category_empty_returns_empty(self):
        articles = self.kb.get_by_category(TicketCategory.AV_CONFERENCING)
        assert articles == []


class TestGetByPlatform:
    def setup_method(self):
        self.kb = KnowledgeBaseManager()

    def test_get_windows_articles(self):
        articles = self.kb.get_by_platform(Platform.WINDOWS)
        assert all(Platform.WINDOWS in a.applicable_platforms for a in articles)

    def test_get_m365_articles(self):
        articles = self.kb.get_by_platform(Platform.M365)
        assert all(Platform.M365 in a.applicable_platforms for a in articles)

    def test_get_docker_articles(self):
        articles = self.kb.get_by_platform(Platform.DOCKER)
        assert len(articles) >= 1


class TestViewsAndVotes:
    def setup_method(self):
        self.kb = KnowledgeBaseManager()

    def test_record_view_increments_count(self):
        initial = self.kb.articles["KB001"].view_count
        self.kb.record_view("KB001")
        assert self.kb.articles["KB001"].view_count == initial + 1

    def test_record_helpful_vote_increments(self):
        initial = self.kb.articles["KB001"].helpful_votes
        self.kb.record_helpful_vote("KB001")
        assert self.kb.articles["KB001"].helpful_votes == initial + 1

    def test_record_view_unknown_raises(self):
        with pytest.raises(ValueError):
            self.kb.record_view("KB_NONEXISTENT")

    def test_record_vote_unknown_raises(self):
        with pytest.raises(ValueError):
            self.kb.record_helpful_vote("KB_NONEXISTENT")


class TestTopArticles:
    def setup_method(self):
        self.kb = KnowledgeBaseManager()

    def test_get_top_articles_returns_n(self):
        top = self.kb.get_top_articles(3)
        assert len(top) == 3

    def test_top_articles_sorted_by_score(self):
        top = self.kb.get_top_articles(5)
        scores = [a.usefulness_score for a in top]
        assert scores == sorted(scores, reverse=True)

    def test_top_articles_default_five(self):
        top = self.kb.get_top_articles()
        assert len(top) == 5


class TestCoverageGaps:
    def setup_method(self):
        self.kb = KnowledgeBaseManager()

    def test_find_coverage_gaps(self):
        all_cats = list(TicketCategory)
        gaps = self.kb.get_coverage_gaps(all_cats)
        assert isinstance(gaps, list)

    def test_av_conferencing_is_gap(self):
        gaps = self.kb.get_coverage_gaps(list(TicketCategory))
        assert TicketCategory.AV_CONFERENCING in gaps

    def test_networking_not_a_gap(self):
        gaps = self.kb.get_coverage_gaps(list(TicketCategory))
        assert TicketCategory.NETWORKING not in gaps


class TestAddArticle:
    def setup_method(self):
        self.kb = KnowledgeBaseManager()

    def test_add_article_increases_count(self):
        initial = self.kb.total_articles
        new_article = KnowledgeArticle(
            "KB999", "Test Article", TicketCategory.GENERAL,
            "Test problem", ["Step 1", "Step 2"],
            [Platform.WINDOWS], "bpatel"
        )
        self.kb.add_article(new_article)
        assert self.kb.total_articles == initial + 1

    def test_added_article_retrievable(self):
        new_article = KnowledgeArticle(
            "KB998", "Test Article 2", TicketCategory.SECURITY,
            "Security issue", ["Check access"],
            [Platform.WINDOWS, Platform.M365], "bpatel"
        )
        self.kb.add_article(new_article)
        assert "KB998" in self.kb.articles
