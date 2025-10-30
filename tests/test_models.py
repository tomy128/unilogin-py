"""
测试数据模型
"""

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from unilogin.core.models import Gender, ProviderConfig, TokenInfo, UserInfo


class TestGender:
    """测试 Gender 枚举"""

    def test_gender_values(self):
        """测试性别枚举值"""
        assert Gender.MALE.value == "male"
        assert Gender.FEMALE.value == "female"
        assert Gender.UNKNOWN.value == "unknown"


class TestUserInfo:
    """测试 UserInfo 模型"""

    def test_create_user_info(self):
        """测试创建用户信息"""
        user_info = UserInfo(
            id="123",
            nickname="测试用户",
            email="test@example.com",
            avatar_url="https://example.com/avatar.jpg",
            gender=Gender.MALE,
            raw_data={"id": "123"},
        )

        assert user_info.id == "123"
        assert user_info.nickname == "测试用户"
        assert user_info.email == "test@example.com"
        assert user_info.avatar_url == "https://example.com/avatar.jpg"
        assert user_info.gender == Gender.MALE
        assert user_info.raw_data == {"id": "123"}

    def test_user_info_minimal(self):
        """测试最小用户信息"""
        user_info = UserInfo(id="123", nickname="测试用户", raw_data={"id": "123"})

        assert user_info.id == "123"
        assert user_info.nickname == "测试用户"
        assert user_info.email is None
        assert user_info.avatar_url is None
        assert user_info.gender == Gender.UNKNOWN

    def test_invalid_email(self):
        """测试无效邮箱"""
        with pytest.raises(ValidationError):
            UserInfo(
                id="123",
                nickname="测试用户",
                email="invalid-email",
                raw_data={"id": "123"},
            )

    def test_invalid_url(self):
        """测试无效 URL"""
        with pytest.raises(ValidationError):
            UserInfo(
                id="123",
                nickname="测试用户",
                avatar_url="invalid-url",
                raw_data={"id": "123"},
            )


class TestTokenInfo:
    """测试 TokenInfo 模型"""

    def test_create_token_info(self):
        """测试创建令牌信息"""
        token_info = TokenInfo(
            access_token="test_token",
            token_type="Bearer",
            expires_in=3600,
            refresh_token="refresh_token",
            scope="user:email",
        )

        assert token_info.access_token == "test_token"
        assert token_info.token_type == "Bearer"
        assert token_info.expires_in == 3600
        assert token_info.refresh_token == "refresh_token"
        assert token_info.scope == "user:email"
        assert token_info.expires_at is not None

    def test_token_info_minimal(self):
        """测试最小令牌信息"""
        token_info = TokenInfo(access_token="test_token")

        assert token_info.access_token == "test_token"
        assert token_info.token_type == "Bearer"
        assert token_info.expires_in is None
        assert token_info.refresh_token is None
        assert token_info.scope is None
        assert token_info.expires_at is None

    def test_is_expired_no_expiry(self):
        """测试无过期时间的令牌"""
        token_info = TokenInfo(access_token="test_token")
        assert not token_info.is_expired()

    def test_is_expired_not_expired(self):
        """测试未过期的令牌"""
        token_info = TokenInfo(access_token="test_token", expires_in=3600)
        assert not token_info.is_expired()

    def test_is_expired_expired(self):
        """测试已过期的令牌"""
        # 创建一个已过期的令牌
        past_time = datetime.now(timezone.utc) - timedelta(hours=1)
        token_info = TokenInfo(access_token="test_token", expires_in=3600)
        # 手动设置过期时间为过去
        token_info.expires_at = past_time

        assert token_info.is_expired()

    def test_remaining_time_no_expiry(self):
        """测试无过期时间的剩余时间"""
        token_info = TokenInfo(access_token="test_token")
        assert token_info.remaining_time() is None

    def test_remaining_time_valid(self):
        """测试有效令牌的剩余时间"""
        token_info = TokenInfo(access_token="test_token", expires_in=3600)
        remaining = token_info.remaining_time()
        assert remaining is not None
        assert remaining.total_seconds() > 3500  # 应该接近 3600 秒

    def test_remaining_time_expired(self):
        """测试过期令牌的剩余时间"""
        past_time = datetime.now(timezone.utc) - timedelta(hours=1)
        token_info = TokenInfo(access_token="test_token", expires_in=3600)
        token_info.expires_at = past_time

        remaining = token_info.remaining_time()
        assert remaining is not None
        assert remaining.total_seconds() < 0


class TestProviderConfig:
    """测试 ProviderConfig 模型"""

    def test_create_provider_config(self):
        """测试创建 Provider 配置"""
        config = ProviderConfig(
            client_id="test_id",
            client_secret="test_secret",
            redirect_uri="http://localhost:8000/callback",
            scope="user:email",
            extra_params={"param1": "value1"},
        )

        assert config.client_id == "test_id"
        assert config.client_secret == "test_secret"
        assert config.redirect_uri == "http://localhost:8000/callback"
        assert config.scope == "user:email"
        assert config.extra_params == {"param1": "value1"}

    def test_provider_config_minimal(self):
        """测试最小 Provider 配置"""
        config = ProviderConfig(client_id="test_id", client_secret="test_secret")

        assert config.client_id == "test_id"
        assert config.client_secret == "test_secret"
        assert config.redirect_uri is None
        assert config.scope is None
        assert config.extra_params == {}

    def test_invalid_redirect_uri(self):
        """测试无效的重定向 URI"""
        with pytest.raises(ValidationError):
            ProviderConfig(
                client_id="test_id",
                client_secret="test_secret",
                redirect_uri="invalid-uri",
            )
