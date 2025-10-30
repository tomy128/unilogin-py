"""
测试 GitHub Provider
"""

from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import pytest

from unilogin.core.exceptions import AuthError, ProviderError
from unilogin.core.models import Gender, TokenInfo, UserInfo
from unilogin.providers.github import GitHubProvider


class TestGitHubProvider:
    """测试 GitHub Provider"""

    @pytest.fixture
    def provider(self, sample_provider_config):
        """创建 GitHub Provider 实例"""
        return GitHubProvider(sample_provider_config)

    def test_init(self, sample_provider_config):
        """测试初始化"""
        provider = GitHubProvider(sample_provider_config)
        assert provider.config == sample_provider_config
        assert provider.http_client is not None

    def test_get_auth_url_basic(self, provider):
        """测试获取基本授权 URL"""
        url = provider.get_auth_url(state="test_state")

        # 解析 URL
        parsed = urlparse(url)
        params = parse_qs(parsed.query)

        # 验证基本参数
        assert parsed.scheme == "https"
        assert parsed.netloc == "github.com"
        assert parsed.path == "/login/oauth/authorize"
        assert params["client_id"][0] == "test_client_id"
        assert params["redirect_uri"][0] == "http://localhost:8000/callback"
        assert "state" in params

    def test_get_auth_url_with_params(self, provider):
        """测试获取带参数的授权 URL"""
        url = provider.get_auth_url(state="custom_state", scope="user:email repo")

        # 解析 URL
        parsed = urlparse(url)
        params = parse_qs(parsed.query)

        # 验证参数
        assert params["state"][0] == "custom_state"
        assert params["scope"][0] == "user:email repo"

    @patch("unilogin.providers.github.GitHubProvider._make_request")
    def test_exchange_code_success(self, mock_request, provider, github_token_response):
        """测试成功交换授权码"""
        # 设置模拟响应
        mock_request.return_value = github_token_response

        # 执行测试
        token = provider.exchange_code("test_code")

        # 验证结果
        assert isinstance(token, TokenInfo)
        assert token.access_token == "gho_test_token"
        assert token.token_type == "bearer"
        assert token.scope == "user:email"

        # 验证请求参数
        mock_request.assert_called_once_with(
            "POST",
            "https://github.com/login/oauth/access_token",
            data={
                "client_id": "test_client_id",
                "client_secret": "test_client_secret",
                "code": "test_code",
                "grant_type": "authorization_code",
                "redirect_uri": "http://localhost:8000/callback",
            },
            headers={
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )

    @patch("unilogin.providers.github.GitHubProvider._make_request")
    def test_exchange_code_error(self, mock_request, provider):
        """测试交换授权码失败"""
        # 设置模拟响应
        mock_request.return_value = {
            "error": "bad_verification_code",
            "error_description": "The code passed is incorrect or expired.",
        }

        # 执行测试
        with pytest.raises(AuthError) as exc_info:
            provider.exchange_code("invalid_code")

        # 验证异常
        assert "The code passed is incorrect or expired" in str(exc_info.value)

    @patch("unilogin.providers.github.GitHubProvider._make_request")
    def test_get_user_info_success(self, mock_request, provider, github_user_response):
        """测试成功获取用户信息"""
        # 设置模拟响应
        mock_request.return_value = github_user_response

        # 创建令牌
        token = TokenInfo(access_token="test_token")

        # 执行测试
        user_info = provider.get_user_info(token)

        # 验证结果
        assert isinstance(user_info, UserInfo)
        assert user_info.id == "12345"
        assert user_info.nickname == "testuser"
        assert user_info.email == "test@example.com"
        assert (
            user_info.avatar_url == "https://avatars.githubusercontent.com/u/12345?v=4"
        )
        assert user_info.gender == Gender.UNKNOWN
        assert user_info.raw_data == github_user_response

        # 验证请求参数
        mock_request.assert_called_once_with(
            "GET",
            "https://api.github.com/user",
            headers={"Authorization": "Bearer test_token"},
        )

    @patch("unilogin.providers.github.GitHubProvider._make_request")
    def test_get_user_info_error(self, mock_request, provider):
        """测试获取用户信息失败"""
        # 设置模拟响应
        mock_request.side_effect = AuthError("API 错误")

        # 创建令牌
        token = TokenInfo(access_token="invalid_token")

        # 执行测试
        with pytest.raises(AuthError):
            provider.get_user_info(token)

    def test_parse_token_response_success(self, provider, github_token_response):
        """测试解析令牌响应成功"""
        token = provider._parse_token_response(github_token_response)

        assert isinstance(token, TokenInfo)
        assert token.access_token == "gho_test_token"
        assert token.token_type == "bearer"
        assert token.scope == "user:email"

    def test_parse_token_response_error(self, provider):
        """测试解析令牌响应错误"""
        error_response = {
            "error": "invalid_client",
            "error_description": "Client authentication failed",
        }

        with pytest.raises(AuthError) as exc_info:
            provider._parse_token_response(error_response)

        assert "No access token in response" in str(exc_info.value)

    def test_parse_user_response(self, provider, github_user_response):
        """测试解析用户响应"""
        user_info = provider._parse_user_response(github_user_response)

        assert isinstance(user_info, UserInfo)
        assert user_info.id == "12345"
        assert user_info.nickname == "testuser"
        assert user_info.email == "test@example.com"
        assert (
            user_info.avatar_url == "https://avatars.githubusercontent.com/u/12345?v=4"
        )
        assert user_info.raw_data == github_user_response

    def test_parse_user_response_minimal(self, provider):
        """测试解析最小用户响应"""
        minimal_response = {"id": 12345, "login": "testuser"}

        user_info = provider._parse_user_response(minimal_response)

        assert user_info.id == "12345"

        assert user_info.nickname == "testuser"
        assert user_info.email is None
        assert user_info.avatar_url is None

    @patch("unilogin.providers.github.GitHubProvider._make_request")
    def test_make_request_with_http_client(self, mock_make_request, provider):
        """测试使用 HTTP 客户端发送请求"""
        # 设置模拟
        mock_response = {"key": "value"}
        mock_make_request.return_value = mock_response

        # 执行测试
        result = provider._make_request("GET", "https://api.github.com/user")

        # 验证结果
        assert result == mock_response
        mock_make_request.assert_called_once_with("GET", "https://api.github.com/user")

    def test_handle_error_with_message(self, provider):
        """测试处理带消息的错误"""
        response = {
            "message": "Bad credentials",
            "documentation_url": "https://docs.github.com",
        }

        with pytest.raises(ProviderError) as exc_info:
            provider._handle_error(response)

        assert "Bad credentials" in str(exc_info.value)

    def test_handle_error_without_message(self, provider):
        """测试处理不带消息的错误"""
        response = {"some": "data"}

        with pytest.raises(ProviderError) as exc_info:
            provider._handle_error(response)

        assert "GitHub API 错误" in str(exc_info.value)
