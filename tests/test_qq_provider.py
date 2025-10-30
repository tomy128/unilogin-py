"""
测试 QQ Provider
"""

from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import pytest

from unilogin.core.exceptions import AuthError
from unilogin.core.models import Gender, TokenInfo, UserInfo
from unilogin.providers.qq import QQProvider


class TestQQProvider:
    """测试 QQ Provider"""

    @pytest.fixture
    def provider(self, sample_provider_config):
        """创建 QQ Provider 实例"""
        return QQProvider(sample_provider_config)

    @pytest.fixture
    def qq_token_response(self):
        """QQ 令牌响应数据"""
        return {
            "access_token": "qq_test_token_123",
            "expires_in": "7776000",
            "refresh_token": "qq_refresh_token_456",
        }

    @pytest.fixture
    def qq_openid_response(self):
        """QQ OpenID 响应数据"""
        return 'callback( {"client_id":"test_client_id","openid":"test_openid_123"} );'

    @pytest.fixture
    def qq_user_response(self):
        """QQ 用户信息响应数据"""
        return {
            "ret": 0,
            "msg": "",
            "nickname": "QQ测试用户",
            "gender": "男",
            "figureurl_qq_1": "http://q.qlogo.cn/qqapp/test/test/40",
            "figureurl_qq_2": "http://q.qlogo.cn/qqapp/test/test/100",
            "province": "广东",
            "city": "深圳",
        }

    def test_init(self, sample_provider_config):
        """测试初始化"""
        provider = QQProvider(sample_provider_config)
        assert provider.config == sample_provider_config
        assert provider.http_client is not None
        assert provider.name == "qq"
        assert provider.default_scope == "get_user_info"

    def test_get_auth_url_basic(self, provider):
        """测试获取基本授权 URL"""
        url = provider.get_auth_url(state="test_state")

        # 解析 URL
        parsed = urlparse(url)
        params = parse_qs(parsed.query)

        # 验证基本参数
        assert parsed.scheme == "https"
        assert parsed.netloc == "graph.qq.com"
        assert parsed.path == "/oauth2.0/authorize"
        assert params["client_id"][0] == "test_client_id"
        assert params["redirect_uri"][0] == "http://localhost:8000/callback"
        assert params["response_type"][0] == "code"
        assert params["scope"][0] == "get_user_info"
        assert params["display"][0] == "pc"
        assert "state" in params

    def test_get_auth_url_with_params(self, provider):
        """测试获取带参数的授权 URL"""
        url = provider.get_auth_url(
            state="custom_state", scope="get_user_info,get_vip_info", display="mobile"
        )

        # 解析 URL
        parsed = urlparse(url)
        params = parse_qs(parsed.query)

        # 验证参数
        assert params["state"][0] == "custom_state"
        assert params["scope"][0] == "get_user_info,get_vip_info"
        assert params["display"][0] == "mobile"

    @patch("unilogin.providers.qq.QQProvider._make_request")
    def test_exchange_code_success(self, mock_request, provider, qq_token_response):
        """测试成功交换授权码"""
        # 设置模拟响应 - QQ 返回 URL 编码格式
        mock_request.return_value = "access_token=qq_test_token_123&expires_in=7776000&refresh_token=qq_refresh_token_456"

        # 执行测试
        token = provider.exchange_code("test_code")

        # 验证结果
        assert isinstance(token, TokenInfo)
        assert token.access_token == "qq_test_token_123"
        assert token.expires_in == 7776000
        assert token.refresh_token == "qq_refresh_token_456"

        # 验证请求参数
        mock_request.assert_called_once_with(
            "GET",
            "https://graph.qq.com/oauth2.0/token",
            params={
                "client_id": "test_client_id",
                "client_secret": "test_client_secret",
                "code": "test_code",
                "grant_type": "authorization_code",
                "redirect_uri": "http://localhost:8000/callback",
            },
        )

    @patch("unilogin.providers.qq.QQProvider._make_request")
    def test_exchange_code_error(self, mock_request, provider):
        """测试交换授权码失败"""
        # 设置模拟响应
        mock_request.return_value = (
            "error=invalid_grant&error_description=authorization code is invalid"
        )

        # 执行测试
        with pytest.raises(AuthError) as exc_info:
            provider.exchange_code("invalid_code")

        assert "Invalid authorization code" in str(exc_info.value)

    @patch("unilogin.providers.qq.QQProvider._make_request")
    def test_get_user_info_success(
        self, mock_request, provider, qq_openid_response, qq_user_response
    ):
        """测试成功获取用户信息"""
        # 设置模拟响应
        mock_request.side_effect = [
            qq_openid_response,  # 第一次调用获取 OpenID
            qq_user_response,  # 第二次调用获取用户信息
        ]

        # 创建测试令牌
        token = TokenInfo(access_token="test_token", token_type="Bearer")

        # 执行测试
        user_info = provider.get_user_info(token)

        # 验证结果
        assert isinstance(user_info, UserInfo)
        assert user_info.id == "test_openid_123"
        assert user_info.nickname == "QQ测试用户"
        assert user_info.gender == Gender.MALE
        assert user_info.avatar_url == "http://q.qlogo.cn/qqapp/test/test/100"
        assert user_info.email is None  # QQ 不提供邮箱

        # 验证请求调用
        assert mock_request.call_count == 2

    @patch("unilogin.providers.qq.QQProvider._make_request")
    def test_get_user_info_error(self, mock_request, provider):
        """测试获取用户信息失败"""
        # 设置模拟响应 - OpenID 获取失败
        mock_request.return_value = 'callback( {"error":"invalid_token"} );'

        # 创建测试令牌
        token = TokenInfo(access_token="invalid_token", token_type="Bearer")

        # 执行测试
        with pytest.raises(AuthError):
            provider.get_user_info(token)

    def test_get_openid_success(self, provider, qq_openid_response):
        """测试成功获取 OpenID"""
        with patch.object(provider, "_make_request", return_value=qq_openid_response):
            token = TokenInfo(access_token="test_token", token_type="Bearer")
            openid = provider._get_openid(token)
            assert openid == "test_openid_123"

    def test_get_openid_invalid_jsonp(self, provider):
        """测试无效的 JSONP 响应"""
        with patch.object(provider, "_make_request", return_value="invalid response"):
            token = TokenInfo(access_token="test_token", token_type="Bearer")
            with pytest.raises(AuthError) as exc_info:
                provider._get_openid(token)
            assert "Invalid JSONP response format" in str(exc_info.value)

    def test_parse_token_response_success(self, provider, qq_token_response):
        """测试解析令牌响应成功"""
        token = provider._parse_token_response(qq_token_response)

        assert isinstance(token, TokenInfo)
        assert token.access_token == "qq_test_token_123"
        assert token.expires_in == 7776000
        assert token.refresh_token == "qq_refresh_token_456"

    def test_parse_token_response_error(self, provider):
        """测试解析令牌响应失败"""
        with pytest.raises(AuthError) as exc_info:
            provider._parse_token_response({})

        assert "No access token in response" in str(exc_info.value)

    def test_parse_user_response(self, provider, qq_user_response):
        """测试解析用户信息响应"""
        user_info = provider._parse_user_response(qq_user_response, "test_openid")

        assert isinstance(user_info, UserInfo)
        assert user_info.id == "test_openid"
        assert user_info.nickname == "QQ测试用户"
        assert user_info.gender == Gender.MALE
        assert user_info.avatar_url == "http://q.qlogo.cn/qqapp/test/test/100"

    def test_parse_user_response_female(self, provider):
        """测试解析女性用户信息"""
        user_data = {
            "ret": 0,
            "nickname": "女性用户",
            "gender": "女",
            "figureurl_qq_1": "http://example.com/avatar.jpg",
        }

        user_info = provider._parse_user_response(user_data, "test_openid")
        assert user_info.gender == Gender.FEMALE

    def test_parse_user_response_unknown_gender(self, provider):
        """测试解析未知性别用户信息"""
        user_data = {
            "ret": 0,
            "nickname": "未知性别用户",
            "gender": "未知",
            "figureurl_qq_1": "http://example.com/avatar.jpg",
        }

        user_info = provider._parse_user_response(user_data, "test_openid")
        assert user_info.gender == Gender.UNKNOWN

    def test_parse_query_string(self, provider):
        """测试解析查询字符串"""
        query = "access_token=test&expires_in=3600&refresh_token=refresh"
        result = provider._parse_query_string(query)

        assert result["access_token"] == "test"
        assert result["expires_in"] == "3600"
        assert result["refresh_token"] == "refresh"

    def test_parse_query_string_empty(self, provider):
        """测试解析空查询字符串"""
        result = provider._parse_query_string("")
        assert result == {}

    def test_handle_qq_error_invalid_grant(self, provider):
        """测试处理无效授权错误"""
        error_data = {"error": "invalid_grant", "error_description": "Invalid code"}

        with pytest.raises(AuthError) as exc_info:
            provider._handle_qq_error(error_data, "Test operation")

        assert "Invalid authorization code" in str(exc_info.value)
        assert exc_info.value.error_code == "INVALID_GRANT"

    def test_handle_qq_error_invalid_client(self, provider):
        """测试处理无效客户端错误"""
        error_data = {"error": "invalid_client", "error_description": "Invalid client"}

        with pytest.raises(AuthError) as exc_info:
            provider._handle_qq_error(error_data, "Test operation")

        assert "Invalid client credentials" in str(exc_info.value)
        assert exc_info.value.error_code == "INVALID_CLIENT"

    def test_handle_qq_error_invalid_token(self, provider):
        """测试处理无效令牌错误"""
        error_data = {"ret": 100016, "msg": "Invalid access token"}

        with pytest.raises(AuthError) as exc_info:
            provider._handle_qq_error(error_data, "Test operation")

        assert "Invalid access token" in str(exc_info.value)
        assert exc_info.value.error_code == "INVALID_ACCESS_TOKEN"

    def test_handle_qq_error_unknown(self, provider):
        """测试处理未知错误"""
        error_data = {
            "error": "unknown_error",
            "error_description": "Unknown error occurred",
        }

        with pytest.raises(AuthError) as exc_info:
            provider._handle_qq_error(error_data, "Test operation")

        assert "Unknown error occurred" in str(exc_info.value)
        assert exc_info.value.error_code == "QQ_ERROR_unknown_error"

    @patch("unilogin.providers.qq.QQProvider._make_request")
    def test_refresh_token_success(self, mock_request, provider):
        """测试成功刷新令牌"""
        # 设置模拟响应
        mock_request.return_value = "access_token=new_token&expires_in=7776000"

        # 执行测试
        token = provider.refresh_token("old_refresh_token")

        # 验证结果
        assert isinstance(token, TokenInfo)
        assert token.access_token == "new_token"
        assert token.expires_in == 7776000

        # 验证请求参数
        mock_request.assert_called_once_with(
            "GET",
            "https://graph.qq.com/oauth2.0/token",
            params={
                "grant_type": "refresh_token",
                "refresh_token": "old_refresh_token",
                "client_id": "test_client_id",
                "client_secret": "test_client_secret",
            },
        )

    @patch("unilogin.providers.qq.QQProvider._make_request")
    def test_refresh_token_error(self, mock_request, provider):
        """测试刷新令牌失败"""
        # 设置模拟响应
        mock_request.return_value = (
            "error=invalid_grant&error_description=Invalid refresh token"
        )

        # 执行测试
        with pytest.raises(AuthError) as exc_info:
            provider.refresh_token("invalid_refresh_token")

        assert "Invalid authorization code" in str(exc_info.value)
