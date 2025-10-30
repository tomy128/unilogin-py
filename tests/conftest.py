"""
pytest 配置文件

提供测试夹具和配置。
"""

from unittest.mock import Mock, patch

import pytest

from unilogin.core.http_client import HttpClient
from unilogin.core.models import Gender, ProviderConfig, TokenInfo, UserInfo


@pytest.fixture
def mock_http_client():
    """模拟 HTTP 客户端"""
    return Mock(spec=HttpClient)


@pytest.fixture
def sample_provider_config():
    """示例 Provider 配置"""
    return ProviderConfig(
        client_id="test_client_id",
        client_secret="test_client_secret",
        redirect_uri="http://localhost:8000/callback",
    )


@pytest.fixture
def sample_user_info():
    """示例用户信息"""
    return UserInfo(
        id="123456",
        nickname="测试用户",
        email="test@example.com",
        avatar_url="https://example.com/avatar.jpg",
        gender=Gender.UNKNOWN,
        raw_data={"id": "123456", "login": "testuser"},
    )


@pytest.fixture
def sample_token_info():
    """示例令牌信息"""
    return TokenInfo(
        access_token="test_access_token",
        token_type="Bearer",
        expires_in=3600,
        refresh_token="test_refresh_token",
        scope="user:email",
    )


@pytest.fixture
def github_token_response():
    """GitHub 令牌响应"""
    return {
        "access_token": "gho_test_token",
        "token_type": "bearer",
        "scope": "user:email",
    }


@pytest.fixture
def github_user_response():
    """GitHub 用户响应"""
    return {
        "id": 12345,
        "login": "testuser",
        "name": "Test User",
        "email": "test@example.com",
        "avatar_url": "https://avatars.githubusercontent.com/u/12345?v=4",
        "bio": "Test bio",
        "location": "Test City",
        "blog": "https://example.com",
        "company": "Test Company",
    }


@pytest.fixture
def wechat_token_response():
    """微信令牌响应"""
    return {
        "access_token": "ACCESS_TOKEN",
        "expires_in": 7200,
        "refresh_token": "REFRESH_TOKEN",
        "openid": "OPENID",
        "scope": "snsapi_userinfo",
    }


@pytest.fixture
def wechat_user_response():
    """微信用户响应"""
    return {
        "openid": "OPENID",
        "nickname": "测试用户",
        "sex": 1,
        "province": "北京",
        "city": "北京",
        "country": "中国",
        "headimgurl": "https://thirdwx.qlogo.cn/mmopen/test.jpg",
        "privilege": [],
    }


@pytest.fixture
def mock_requests():
    """模拟 requests 库"""
    with patch("unilogin.core.http_client.requests") as mock:
        yield mock
