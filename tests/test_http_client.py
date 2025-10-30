"""
测试 HTTP 客户端
"""

from unittest.mock import Mock, patch

import pytest
import requests

from unilogin.core.exceptions import NetworkError, RateLimitError
from unilogin.core.http_client import HttpClient


class TestHttpClient:
    """测试 HTTP 客户端"""

    def test_init_default(self):
        """测试默认初始化"""
        client = HttpClient()
        assert client.timeout == 30
        assert client.max_retries == 3
        assert client.session is not None

    def test_init_custom(self):
        """测试自定义初始化"""
        client = HttpClient(timeout=60, max_retries=5)
        assert client.timeout == 60
        assert client.max_retries == 5

    @patch("unilogin.core.http_client.requests.Session")
    def test_get_success(self, mock_session_class):
        """测试 GET 请求成功"""
        # 设置模拟
        mock_session = Mock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.ok = True
        mock_response.json.return_value = {"key": "value"}
        mock_session.request.return_value = mock_response
        mock_session.headers = {}
        mock_session_class.return_value = mock_session

        # 执行测试
        client = HttpClient()
        result = client.get("https://api.example.com/test")

        # 验证结果
        assert result.json() == {"key": "value"}
        mock_session.request.assert_called_once()

    @patch("unilogin.core.http_client.requests.Session")
    def test_post_success(self, mock_session_class):
        """测试 POST 请求成功"""
        # 设置模拟
        mock_session = Mock()
        mock_response = Mock()
        mock_response.status_code = 201
        mock_response.ok = True
        mock_response.json.return_value = {"id": 123}
        mock_session.request.return_value = mock_response
        mock_session.headers = {}
        mock_session_class.return_value = mock_session

        # 执行测试
        client = HttpClient()
        data = {"name": "test"}
        result = client.post("https://api.example.com/create", data=data)

        # 验证结果
        assert result.json() == {"id": 123}
        mock_session.request.assert_called_once()

    @patch("unilogin.core.http_client.requests.Session")
    def test_post_json(self, mock_session_class):
        """测试 POST JSON 请求"""
        # 设置模拟
        mock_session = Mock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.ok = True
        mock_response.json.return_value = {"success": True}
        mock_session.request.return_value = mock_response
        mock_session.headers = {}
        mock_session_class.return_value = mock_session

        # 执行测试
        client = HttpClient()
        json_data = {"key": "value"}
        result = client.post_json("https://api.example.com/json", json_data=json_data)

        # 验证结果
        assert result == {"success": True}
        mock_session.request.assert_called_once()

    @patch("unilogin.core.http_client.requests.Session")
    def test_rate_limit_error(self, mock_session_class):
        """测试速率限制错误"""
        # 设置模拟
        mock_session = Mock()
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.ok = False
        mock_response.headers = {"Retry-After": "60"}
        mock_response.text = "Rate limit exceeded"
        mock_session.request.return_value = mock_response
        mock_session.headers = {}
        mock_session_class.return_value = mock_session

        # 执行测试
        client = HttpClient()

        with pytest.raises(RateLimitError) as exc_info:
            client.get("https://api.example.com/test")

        # 验证异常
        assert exc_info.value.retry_after == 60

    @patch("unilogin.core.http_client.requests.Session")
    def test_network_error_timeout(self, mock_session_class):
        """测试网络超时错误"""
        # 设置模拟
        mock_session = Mock()
        mock_session.request.side_effect = requests.exceptions.Timeout()
        mock_session.headers = {}
        mock_session_class.return_value = mock_session

        # 执行测试
        client = HttpClient()

        with pytest.raises(NetworkError) as exc_info:
            client.get("https://api.example.com/test")

        # 验证异常
        assert exc_info.value.error_code == "TIMEOUT"

    @patch("unilogin.core.http_client.requests.Session")
    def test_network_error_connection(self, mock_session_class):
        """测试网络连接错误"""
        # 设置模拟
        mock_session = Mock()
        mock_session.request.side_effect = requests.exceptions.ConnectionError()
        mock_session.headers = {}
        mock_session_class.return_value = mock_session

        # 执行测试
        client = HttpClient()

        with pytest.raises(NetworkError) as exc_info:
            client.get("https://api.example.com/test")

        # 验证异常
        assert exc_info.value.error_code == "CONNECTION_ERROR"

    @patch("unilogin.core.http_client.requests.Session")
    def test_network_error_general(self, mock_session_class):
        """测试一般网络错误"""
        # 设置模拟
        mock_session = Mock()
        mock_session.request.side_effect = requests.exceptions.RequestException(
            "General error"
        )
        mock_session.headers = {}
        mock_session_class.return_value = mock_session

        # 执行测试
        client = HttpClient()

        with pytest.raises(NetworkError) as exc_info:
            client.get("https://api.example.com/test")

        # 验证异常
        assert exc_info.value.error_code == "REQUEST_ERROR"

    def test_build_url(self):
        """测试构建 URL"""
        client = HttpClient()

        # 测试基本 URL
        url = client.build_url("https://api.example.com", "/users")
        assert url == "https://api.example.com/users"

        # 测试带参数的 URL
        url = client.build_url(
            "https://api.example.com", "/users", {"page": 1, "limit": 10}
        )
        assert "page=1" in url
        assert "limit=10" in url

    @patch("unilogin.core.http_client.requests.Session")
    def test_context_manager(self, mock_session_class):
        """测试上下文管理器"""
        mock_session = Mock()
        mock_session_class.return_value = mock_session

        with HttpClient() as client:
            assert client.session is not None

        # 验证 session 被关闭
        mock_session.close.assert_called_once()

    @patch("unilogin.core.http_client.requests.Session")
    def test_put_request(self, mock_session_class):
        """测试 PUT 请求"""
        # 设置模拟
        mock_session = Mock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.ok = True
        mock_response.json.return_value = {"updated": True}
        mock_session.request.return_value = mock_response
        mock_session.headers = {}
        mock_session_class.return_value = mock_session

        # 执行测试
        client = HttpClient()
        data = {"name": "updated"}
        result = client.put("https://api.example.com/update/1", data=data)

        # 验证结果
        assert result.json() == {"updated": True}
        mock_session.request.assert_called_once()

    @patch("unilogin.core.http_client.requests.Session")
    def test_delete_request(self, mock_session_class):
        """测试 DELETE 请求"""
        # 设置模拟
        mock_session = Mock()
        mock_response = Mock()
        mock_response.status_code = 204
        mock_response.ok = True
        mock_session.request.return_value = mock_response
        mock_session.headers = {}
        mock_session_class.return_value = mock_session

        # 执行测试
        client = HttpClient()
        result = client.delete("https://api.example.com/delete/1")

        # 验证结果
        assert result.status_code == 204
        mock_session.request.assert_called_once()
