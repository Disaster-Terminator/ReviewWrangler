from review_wrangler.models import EnrichedContext, ReviewThreadState
from review_wrangler.resolver import ReviewResolver


class TestInjectSourceryTypes:
    """测试 _inject_sourcery_types 方法"""

    def _create_resolver(self):
        return ReviewResolver(token="fake-token", owner="test", repo="test")

    def test_inject_bug_risk(self):
        """测试注入 bug_risk 类型"""
        resolver = self._create_resolver()
        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="**issue (bug_risk):** Using the package's own name",
            comment_url="https://example.com",
            source="Sourcery",
        )

        result = resolver._inject_sourcery_types([thread])
        assert result[0].enriched_context is not None
        assert result[0].enriched_context.issue_type == "bug_risk"
        assert "Using the package's own name" in result[0].enriched_context.issue_to_address

    def test_inject_suggestion(self):
        """测试注入 suggestion 类型"""
        resolver = self._create_resolver()
        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="**suggestion:** 配置加载异常时同时使用 print",
            comment_url="https://example.com",
            source="Sourcery",
        )

        result = resolver._inject_sourcery_types([thread])
        assert result[0].enriched_context is not None
        assert result[0].enriched_context.issue_type == "suggestion"

    def test_no_injection_for_non_sourcery(self):
        """测试非 Sourcery Thread 不注入"""
        resolver = self._create_resolver()
        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="Some Qodo comment",
            comment_url="https://example.com",
            source="Qodo",
        )

        result = resolver._inject_sourcery_types([thread])
        assert result[0].enriched_context is None

    def test_no_injection_for_already_enriched(self):
        """测试已有 enriched_context 不覆盖"""
        resolver = self._create_resolver()
        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="**issue (bug_risk):** Test",
            comment_url="https://example.com",
            source="Sourcery",
            enriched_context=EnrichedContext(issue_type="existing_type"),
        )

        result = resolver._inject_sourcery_types([thread])
        assert result[0].enriched_context.issue_type == "existing_type"


class TestInjectQodoTypes:
    """测试 _inject_qodo_types 方法"""

    def _create_resolver(self):
        return ReviewResolver(token="fake-token", owner="test", repo="test")

    def test_inject_qodo_types(self):
        """测试注入 Qodo 类型"""
        resolver = self._create_resolver()
        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="""<code>📘 Rule violation</code> <code>⛨ Security</code>

<pre>
ReviewResolver directly returns exception text.
</pre>

<details>
<summary><strong>Agent Prompt</strong></summary>

```
## Issue description
ReviewResolver returns raw exception strings.

## Fix Focus Areas
- src/review/resolver.py[171-173]
```

</details>""",
            comment_url="https://example.com",
            source="Qodo",
        )

        result = resolver._inject_qodo_types([thread])
        assert result[0].enriched_context is not None
        assert "Rule violation" in result[0].enriched_context.issue_type
        assert "Security" in result[0].enriched_context.issue_type
        assert result[0].enriched_context.issue_to_address is not None

    def test_no_injection_for_non_qodo(self):
        """测试非 Qodo Thread 不注入"""
        resolver = self._create_resolver()
        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="Some Sourcery comment",
            comment_url="https://example.com",
            source="Sourcery",
        )

        result = resolver._inject_qodo_types([thread])
        assert result[0].enriched_context is None

    def test_no_injection_for_already_enriched(self):
        """测试已有 enriched_context 不覆盖"""
        resolver = self._create_resolver()
        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="<code>Bug</code>",
            comment_url="https://example.com",
            source="Qodo",
            enriched_context=EnrichedContext(issue_type="existing_type"),
        )

        result = resolver._inject_qodo_types([thread])
        assert result[0].enriched_context.issue_type == "existing_type"


class TestMarkResolvedLocally:
    """测试 mark_resolved_locally 状态映射"""

    def _create_manager(self, tmp_path):
        from review_wrangler.comment_manager import ReviewManager

        return ReviewManager(db_path=str(tmp_path / "test.json"))

    def test_code_fixed_maps_to_resolved(self, tmp_path):
        """测试 code_fixed 映射到 resolved"""
        from review_wrangler.comment_manager import ReviewManager
        from review_wrangler.models import ReviewMetadata

        manager = ReviewManager(db_path=str(tmp_path / "test.json"))
        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="Test",
            comment_url="https://example.com",
            source="Sourcery",
        )
        metadata = ReviewMetadata(pr_number=1, owner="test", repo="test")
        manager.save_threads([thread], metadata)

        manager.mark_resolved_locally("test-id", "code_fixed")

        result = manager.get_thread_by_id("test-id")
        assert result.local_status == "resolved"
        assert result.resolution_type == "code_fixed"

    def test_rejected_maps_to_ignored(self, tmp_path):
        """测试 rejected 映射到 ignored"""
        from review_wrangler.comment_manager import ReviewManager
        from review_wrangler.models import ReviewMetadata

        manager = ReviewManager(db_path=str(tmp_path / "test.json"))
        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="Test",
            comment_url="https://example.com",
            source="Sourcery",
        )
        metadata = ReviewMetadata(pr_number=1, owner="test", repo="test")
        manager.save_threads([thread], metadata)

        manager.mark_resolved_locally("test-id", "rejected")

        result = manager.get_thread_by_id("test-id")
        assert result.local_status == "ignored"
        assert result.resolution_type == "rejected"

    def test_false_positive_maps_to_ignored(self, tmp_path):
        """测试 false_positive 映射到 ignored"""
        from review_wrangler.comment_manager import ReviewManager
        from review_wrangler.models import ReviewMetadata

        manager = ReviewManager(db_path=str(tmp_path / "test.json"))
        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="Test",
            comment_url="https://example.com",
            source="Sourcery",
        )
        metadata = ReviewMetadata(pr_number=1, owner="test", repo="test")
        manager.save_threads([thread], metadata)

        manager.mark_resolved_locally("test-id", "false_positive")

        result = manager.get_thread_by_id("test-id")
        assert result.local_status == "ignored"
        assert result.resolution_type == "false_positive"

    def test_outdated_maps_to_ignored(self, tmp_path):
        """测试 outdated 映射到 ignored"""
        from review_wrangler.comment_manager import ReviewManager
        from review_wrangler.models import ReviewMetadata

        manager = ReviewManager(db_path=str(tmp_path / "test.json"))
        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="Test",
            comment_url="https://example.com",
            source="Sourcery",
        )
        metadata = ReviewMetadata(pr_number=1, owner="test", repo="test")
        manager.save_threads([thread], metadata)

        manager.mark_resolved_locally("test-id", "outdated")

        result = manager.get_thread_by_id("test-id")
        assert result.local_status == "ignored"
        assert result.resolution_type == "outdated"

    def test_adopted_maps_to_resolved(self, tmp_path):
        """测试 adopted 映射到 resolved"""
        from review_wrangler.comment_manager import ReviewManager
        from review_wrangler.models import ReviewMetadata

        manager = ReviewManager(db_path=str(tmp_path / "test.json"))
        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="Test",
            comment_url="https://example.com",
            source="Sourcery",
        )
        metadata = ReviewMetadata(pr_number=1, owner="test", repo="test")
        manager.save_threads([thread], metadata)

        manager.mark_resolved_locally("test-id", "adopted")

        result = manager.get_thread_by_id("test-id")
        assert result.local_status == "resolved"
        assert result.resolution_type == "adopted"


class TestSaveThreadsStatusPreservation:
    """测试 save_threads 状态保留逻辑"""

    def test_pending_synced_to_resolved(self, tmp_path):
        """测试 pending 状态在云端解决后同步为 resolved"""
        from review_wrangler.comment_manager import ReviewManager
        from review_wrangler.models import ReviewMetadata

        manager = ReviewManager(db_path=str(tmp_path / "test.json"))

        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="Test",
            comment_url="https://example.com",
            source="Sourcery",
            local_status="pending",
        )
        metadata = ReviewMetadata(pr_number=1, owner="test", repo="test")
        manager.save_threads([thread], metadata)

        updated_thread = ReviewThreadState(
            id="test-id",
            is_resolved=True,
            primary_comment_body="Test",
            comment_url="https://example.com",
            source="Sourcery",
        )
        manager.save_threads([updated_thread], metadata)

        result = manager.get_thread_by_id("test-id")
        assert result.local_status == "resolved"
        assert result.resolution_type == "manual_on_github"

    def test_ignored_preserved_on_fetch(self, tmp_path):
        """测试 ignored 状态在 fetch 后保留"""
        from review_wrangler.comment_manager import ReviewManager
        from review_wrangler.models import ReviewMetadata

        manager = ReviewManager(db_path=str(tmp_path / "test.json"))

        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="Test",
            comment_url="https://example.com",
            source="Sourcery",
            local_status="pending",
        )
        metadata = ReviewMetadata(pr_number=1, owner="test", repo="test")
        manager.save_threads([thread], metadata)

        manager.mark_resolved_locally("test-id", "rejected")

        updated_thread = ReviewThreadState(
            id="test-id",
            is_resolved=True,
            primary_comment_body="Test",
            comment_url="https://example.com",
            source="Sourcery",
        )
        manager.save_threads([updated_thread], metadata)

        result = manager.get_thread_by_id("test-id")
        assert result.local_status == "ignored"
        assert result.resolution_type == "rejected"

    def test_resolved_preserved_on_fetch(self, tmp_path):
        """测试 resolved 状态在 fetch 后保留"""
        from review_wrangler.comment_manager import ReviewManager
        from review_wrangler.models import ReviewMetadata

        manager = ReviewManager(db_path=str(tmp_path / "test.json"))

        thread = ReviewThreadState(
            id="test-id",
            is_resolved=False,
            primary_comment_body="Test",
            comment_url="https://example.com",
            source="Sourcery",
            local_status="pending",
        )
        metadata = ReviewMetadata(pr_number=1, owner="test", repo="test")
        manager.save_threads([thread], metadata)

        manager.mark_resolved_locally("test-id", "code_fixed")

        updated_thread = ReviewThreadState(
            id="test-id",
            is_resolved=True,
            primary_comment_body="Test",
            comment_url="https://example.com",
            source="Sourcery",
        )
        manager.save_threads([updated_thread], metadata)

        result = manager.get_thread_by_id("test-id")
        assert result.local_status == "resolved"
        assert result.resolution_type == "code_fixed"
