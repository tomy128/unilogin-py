"""
测试微信 Provider
"""

from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import pytest

from unilogin.core.exceptions import AuthError
from unilogin.core.models import Gender, TokenInfo, UserInfo
from unilogin.providers.wechat import WeChatProvider


class TestWeChatProvider:
    """测试微信 Provider"""

    @pytest.fixture
    def provider(self, sample_provider_config):
        """创建微信 Provider 实例"""
        return WeChatProvider(sample_provider_config)

    def test_init(self, sample_provider_config):
        """测试初始化"""
        provider = WeChatProvider(sample_provider_config)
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
        assert parsed.netloc == "open.weixin.qq.com"
        assert parsed.path == "/connect/qrconnect"
        assert params["appid"][0] == "test_client_id"
        assert params["redirect_uri"][0] == "http://localhost:8000/callback"
        assert params["response_type"][0] == "code"
        assert params["scope"][0] == "snsapi_login"
        assert "state" in params

    def test_get_auth_url_with_params(self, provider):
        """测试获取带参数的授权 URL"""
        url = provider.get_auth_url(state="custom_state", scope="snsapi_base")

        # 解析 URL
        parsed = urlparse(url)
        params = parse_qs(parsed.query)

        # 验证参数
        assert params["state"][0] == "custom_state"
        assert params["scope"][0] == "snsapi_base"

    @patch("unilogin.providers.wechat.WeChatProvider._make_request")
    def test_exchange_code_success(self, mock_request, provider, wechat_token_response):
        """测试成功交换授权码"""
        # 设置模拟响应
        mock_request.return_value = wechat_token_response

        # 执行测试
        token = provider.exchange_code("test_code")

        # 验证结果
        assert isinstance(token, TokenInfo)
        assert token.access_token == "ACCESS_TOKEN"
        assert token.expires_in == 7200
        assert token.refresh_token == "REFRESH_TOKEN"

        # 验证请求参数
        mock_request.assert_called_once_with(
            "GET",
            "https://api.weixin.qq.com/sns/oauth2/access_token",
            params={
                "appid": "test_client_id",
                "secret": "test_client_secret",
                "code": "test_code",
                "grant_type": "authorization_code",
            },
        )

    @patch("unilogin.providers.wechat.WeChatProvider._make_request")
    def test_exchange_code_error(self, mock_request, provider):
        """测试交换授权码失败"""
        # 设置模拟响应
        mock_request.return_value = {"errcode": 40029, "errmsg": "invalid code"}

        # 执行测试
        with pytest.raises(AuthError) as exc_info:
            provider.exchange_code("invalid_code")

        # 验证异常
        assert "Invalid oauth_code" in str(exc_info.value)

    @patch("unilogin.providers.wechat.WeChatProvider._make_request")
    def test_get_user_info_success(self, mock_request, provider, wechat_user_response):
        """测试成功获取用户信息"""
        # 设置模拟响应
        mock_request.return_value = wechat_user_response

        # 创建令牌（包含 openid）
        token = TokenInfo(access_token="test_token", raw_data={"openid": "OPENID"})

        # 执行测试
        user_info = provider.get_user_info(token)

        # 验证结果
        assert isinstance(user_info, UserInfo)
        assert user_info.id == "OPENID"
        assert user_info.nickname == "测试用户"
        assert user_info.gender == Gender.MALE  # sex=1 对应男性
        assert user_info.avatar_url == "https://thirdwx.qlogo.cn/mmopen/test.jpg"
        assert user_info.raw_data == wechat_user_response

        # 验证请求参数
        mock_request.assert_called_once_with(
            "GET",
            "https://api.weixin.qq.com/sns/userinfo",
            params={"access_token": "test_token", "openid": "OPENID", "lang": "zh_CN"},
        )

    @patch("unilogin.providers.wechat.WeChatProvider._make_request")
    def test_get_user_info_error(self, mock_request, provider):
        """测试获取用户信息失败"""
        # 设置模拟响应
        mock_request.return_value = {"errcode": 40001, "errmsg": "invalid credential"}

        # 创建令牌
        token = TokenInfo(access_token="invalid_token", raw_data={"openid": "OPENID"})

        # 执行测试
        with pytest.raises(AuthError):
            provider.get_user_info(token)

    @patch("unilogin.providers.wechat.WeChatProvider._make_request")
    def test_refresh_token_success(self, mock_request, provider):
        """测试成功刷新令牌"""
        # 设置模拟响应
        new_token_response = {
            "access_token": "NEW_ACCESS_TOKEN",
            "expires_in": 7200,
            "refresh_token": "NEW_REFRESH_TOKEN",
            "openid": "OPENID",
            "scope": "snsapi_userinfo",
        }
        mock_request.return_value = new_token_response

        # 执行测试
        new_token = provider.refresh_token("old_refresh_token")

        # 验证结果
        assert isinstance(new_token, TokenInfo)
        assert new_token.access_token == "NEW_ACCESS_TOKEN"
        assert new_token.refresh_token == "NEW_REFRESH_TOKEN"

        # 验证请求参数
        mock_request.assert_called_once_with(
            "GET",
            "https://api.weixin.qq.com/sns/oauth2/refresh_token",
            params={
                "appid": "test_client_id",
                "grant_type": "refresh_token",
                "refresh_token": "old_refresh_token",
            },
        )

    @patch("unilogin.providers.wechat.WeChatProvider._make_request")
    def test_validate_token_success(self, mock_request, provider):
        """测试成功验证令牌"""
        # 设置模拟响应
        mock_request.return_value = {"errcode": 0, "errmsg": "ok"}

        # 创建令牌
        token = TokenInfo(access_token="test_token", raw_data={"openid": "OPENID"})

        # 执行测试
        is_valid = provider.validate_token(token)

        # 验证结果
        assert is_valid is True

        # 验证请求参数
        mock_request.assert_called_once_with(
            "GET",
            "https://api.weixin.qq.com/sns/auth",
            params={"access_token": "test_token", "openid": "OPENID"},
        )

    @patch("unilogin.providers.wechat.WeChatProvider._make_request")
    def test_validate_token_invalid(self, mock_request, provider):
        """测试验证无效令牌"""
        # 设置模拟响应
        mock_request.return_value = {"errcode": 40001, "errmsg": "invalid credential"}

        # 创建令牌
        token = TokenInfo(access_token="invalid_token", raw_data={"openid": "OPENID"})

        # 执行测试
        is_valid = provider.validate_token(token)

        # 验证结果
        assert is_valid is False

    def test_parse_token_response_success(self, provider, wechat_token_response):
        """测试解析令牌响应成功"""
        token = provider._parse_token_response(wechat_token_response)

        assert isinstance(token, TokenInfo)
        assert token.access_token == "ACCESS_TOKEN"
        assert token.expires_in == 7200
        assert token.refresh_token == "REFRESH_TOKEN"
        assert token.raw_data["openid"] == "OPENID"

    def test_parse_token_response_error(self, provider):
        """测试解析令牌响应错误"""
        error_response = {"errcode": 40013, "errmsg": "invalid appid"}

        with pytest.raises(AuthError) as exc_info:
            provider._parse_token_response(error_response)

        assert "No access token in response" in str(exc_info.value)

    def test_parse_user_response(self, provider, wechat_user_response):
        """测试解析用户响应"""
        user_info = provider._parse_user_response(wechat_user_response)

        assert isinstance(user_info, UserInfo)
        assert user_info.id == "OPENID"
        assert user_info.nickname == "测试用户"
        assert user_info.gender == Gender.MALE
        assert user_info.avatar_url == "https://thirdwx.qlogo.cn/mmopen/test.jpg"
        assert user_info.raw_data == wechat_user_response

    def test_parse_user_response_gender_mapping(self, provider):
        """测试解析用户响应的性别映射"""
        # 测试男性
        male_response = {"openid": "test", "nickname": "test", "sex": 1}
        user_info = provider._parse_user_response(male_response)
        assert user_info.gender == Gender.MALE

        # 测试女性
        female_response = {"openid": "test", "nickname": "test", "sex": 2}
        user_info = provider._parse_user_response(female_response)
        assert user_info.gender == Gender.FEMALE

        # 测试未知
        unknown_response = {"openid": "test", "nickname": "test", "sex": 0}
        user_info = provider._parse_user_response(unknown_response)
        assert user_info.gender == Gender.UNKNOWN

    def test_handle_wechat_error_known_codes(self, provider):
        """测试处理已知的微信错误码"""
        # 测试无效凭证
        response = {"errcode": 40001, "errmsg": "invalid credential"}
        with pytest.raises(AuthError) as exc_info:
            provider._handle_wechat_error(response)
        assert "Invalid credential" in str(exc_info.value)

        # 测试无效授权码
        response = {"errcode": 40029, "errmsg": "invalid code"}
        with pytest.raises(AuthError) as exc_info:
            provider._handle_wechat_error(response)
        assert "Invalid oauth_code" in str(exc_info.value)

    def test_handle_wechat_error_unknown_code(self, provider):
        """测试处理未知的微信错误码"""
        response = {"errcode": 99999, "errmsg": "unknown error"}
        with pytest.raises(AuthError) as exc_info:
            provider._handle_wechat_error(response)
        assert "unknown error" in str(exc_info.value)
