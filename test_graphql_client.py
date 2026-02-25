from unittest.mock import MagicMock, patch

import httpx
import pytest

from review_wrangler.graphql_client import GraphQLClient


class TestGraphQLClient:
    """测试 GraphQL 客户端"""

    def setup_method(self):
        self.client = GraphQLClient(token="test-token")

    def test_init(self):
        """测试初始化"""
        assert self.client.token == "test-token"
        assert self.client.endpoint == "https://api.github.com/graphql"
        assert self.client.rest_endpoint == "https://api.github.com"
        assert "Authorization" in self.client.headers
        assert "Bearer test-token" in self.client.headers["Authorization"]

    @patch("httpx.post")
    def test_execute_success(self, mock_post):
        """测试 GraphQL 执行成功"""
        mock_response = MagicMock()
        mock_response.json.return_value = {"data": {"test": "value"}}
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        result = self.client._execute("query { test }")

        assert result == {"test": "value"}
        mock_post.assert_called_once()

    @patch("httpx.post")
    def test_execute_graphql_error(self, mock_post):
        """测试 GraphQL 错误"""
        mock_response = MagicMock()
        mock_response.json.return_value = {"errors": [{"message": "Error"}]}
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        with pytest.raises(Exception, match="GraphQL Error"):
            self.client._execute("query { test }")

    @patch("httpx.post")
    def test_fetch_pr_threads(self, mock_post):
        """测试获取 PR 线程"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "data": {
                "repository": {
                    "pullRequest": {
                        "reviewThreads": {
                            "nodes": [
                                {
                                    "id": "thread-1",
                                    "isResolved": False,
                                    "path": "test.py",
                                    "line": 10,
                                    "comments": {
                                        "nodes": [
                                            {
                                                "author": {"login": "sourcery-ai"},
                                                "body": "Test comment",
                                                "url": "https://github.com/test",
                                            }
                                        ]
                                    },
                                }
                            ]
                        }
                    }
                }
            }
        }
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        threads = self.client.fetch_pr_threads("owner", "repo", 1)

        assert len(threads) == 1
        assert threads[0]["id"] == "thread-1"
        assert threads[0]["isResolved"] is False

    @patch("httpx.post")
    def test_fetch_pr_reviews(self, mock_post):
        """测试获取 PR Reviews"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "data": {
                "repository": {
                    "pullRequest": {
                        "reviews": {
                            "nodes": [
                                {
                                    "id": "review-1",
                                    "body": "LGTM",
                                    "state": "APPROVED",
                                    "author": {"login": "reviewer"},
                                    "url": "https://github.com/test",
                                    "submittedAt": "2024-01-01T00:00:00Z",
                                }
                            ]
                        }
                    }
                }
            }
        }
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        reviews = self.client.fetch_pr_reviews("owner", "repo", 1)

        assert len(reviews) == 1
        assert reviews[0]["id"] == "review-1"
        assert reviews[0]["state"] == "APPROVED"

    @patch("httpx.post")
    def test_resolve_thread(self, mock_post):
        """测试解决线程"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "data": {"resolveReviewThread": {"thread": {"isResolved": True}}}
        }
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        result = self.client.resolve_thread("thread-123")

        assert result is True

    @patch("httpx.post")
    def test_reply_to_thread(self, mock_post):
        """测试回复线程"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "data": {"addPullRequestReviewThreadReply": {"comment": {"id": "comment-123"}}}
        }
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        comment_id = self.client.reply_to_thread("thread-123", "Reply text")

        assert comment_id == "comment-123"


class TestGraphQLClientRestAPI:
    """测试 REST API 方法"""

    def setup_method(self):
        self.client = GraphQLClient(token="test-token")

    @patch("httpx.get")
    def test_fetch_issue_comments(self, mock_get):
        """测试获取 Issue Comments"""
        mock_response = MagicMock()
        mock_response.json.side_effect = [
            [
                {
                    "id": 1,
                    "body": "Comment 1",
                    "user": {"login": "qodo-ai"},
                    "html_url": "https://github.com/test#issuecomment-1",
                }
            ],
            [],
        ]
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        comments = self.client.fetch_issue_comments("owner", "repo", 1)

        assert len(comments) == 1
        assert comments[0]["id"] == 1

    @patch("httpx.post")
    def test_add_issue_comment(self, mock_post):
        """测试添加 Issue Comment"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "id": 123,
            "body": "@sourcery-ai review",
            "html_url": "https://github.com/owner/repo/issues/1#issuecomment-123",
            "user": {"login": "test-user"},
        }
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        result = self.client.add_issue_comment("owner", "repo", 1, "@sourcery-ai review")

        assert result["id"] == 123
        assert result["body"] == "@sourcery-ai review"
        mock_post.assert_called_once()

        call_args = mock_post.call_args
        assert "repos/owner/repo/issues/1/comments" in call_args[0][0]
        assert call_args[1]["json"]["body"] == "@sourcery-ai review"

    @patch("httpx.post")
    def test_add_issue_comment_qodo(self, mock_post):
        """测试添加 Qodo 审查请求"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "id": 456,
            "body": "/agentic_review",
            "html_url": "https://github.com/owner/repo/issues/1#issuecomment-456",
        }
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        result = self.client.add_issue_comment("owner", "repo", 1, "/agentic_review")

        assert result["id"] == 456
        assert result["body"] == "/agentic_review"

    @patch("httpx.post")
    def test_add_issue_comment_error(self, mock_post):
        """测试添加 Issue Comment 失败"""
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Unauthorized", request=MagicMock(), response=MagicMock(status_code=401)
        )
        mock_post.return_value = mock_response

        with pytest.raises(httpx.HTTPStatusError):
            self.client.add_issue_comment("owner", "repo", 1, "test comment")
