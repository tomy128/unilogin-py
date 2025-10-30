"""
测试工厂模式
"""

from unittest.mock import Mock

import pytest

from unilogin.core.base_provider import BaseProvider
from unilogin.core.exceptions import ConfigError, ProviderNotFoundError
from unilogin.core.models import ProviderConfig
from unilogin.factory import (
    ProviderFactory,
    get_provider,
    list_providers,
    register_provider,
)
from unilogin.providers.github import GitHubProvider
from unilogin.providers.wechat import WeChatProvider


class MockProvider(BaseProvider):
    """模拟 Provider 用于测试"""

    def get_auth_url(self, state=None, **kwargs):
        return f"https://mock.com/auth?state={state}"

    def exchange_code(self, code, **kwargs):
        return Mock()

    def get_user_info(self, token, **kwargs):
        return Mock()


class TestProviderFactory:
    """测试 Provider 工厂"""

    def test_init(self):
        """测试初始化"""
        factory = ProviderFactory()
        assert isinstance(factory._providers, dict)
        # 内置 Provider 已自动注册，所以不是 0
        assert len(factory._providers) >= 2

    def test_register_provider(self):
        """测试注册 Provider"""
        factory = ProviderFactory()
        factory.register("mock", MockProvider)

        assert "mock" in factory._providers
        assert factory._providers["mock"] == MockProvider

        # 清理
        factory.unregister("mock")

    def test_register_provider_duplicate(self):
        """测试重复注册 Provider"""
        factory = ProviderFactory()
        factory.register("mock", MockProvider)

        # 重复注册应该覆盖
        factory.register("mock", MockProvider)
        assert factory._providers["mock"] == MockProvider

        # 清理
        factory.unregister("mock")

    def test_unregister_provider(self):
        """测试注销 Provider"""
        factory = ProviderFactory()
        factory.register("mock", MockProvider)

        # 注销存在的 Provider
        factory.unregister("mock")
        assert "mock" not in factory._providers

        # 注销不存在的 Provider 应该不报错
        factory.unregister("nonexistent")

    def test_create_provider_success(self, sample_provider_config):
        """测试成功创建 Provider"""
        factory = ProviderFactory()
        factory.register("mock", MockProvider)

        provider = factory.create("mock", sample_provider_config)
        assert isinstance(provider, MockProvider)
        assert provider.config == sample_provider_config

        # 清理
        factory.unregister("mock")

    def test_create_provider_with_kwargs(self):
        """测试使用关键字参数创建 Provider"""
        factory = ProviderFactory()
        factory.register("mock", MockProvider)

        provider = factory.create(
            "mock",
            client_id="test_id",
            client_secret="test_secret",
            redirect_uri="http://localhost:8000/callback",
        )
        assert isinstance(provider, MockProvider)
        assert provider.config.client_id == "test_id"
        assert provider.config.client_secret == "test_secret"

        # 清理
        factory.unregister("mock")

    def test_create_provider_not_found(self):
        """测试创建不存在的 Provider"""
        factory = ProviderFactory()

        with pytest.raises(ProviderNotFoundError) as exc_info:
            factory.create("nonexistent")

        assert "nonexistent" in str(exc_info.value)

    def test_create_provider_invalid_config(self):
        """测试使用无效配置创建 Provider"""
        factory = ProviderFactory()
        factory.register("mock", MockProvider)

        # 缺少必需参数
        with pytest.raises(ConfigError):
            factory.create("mock")

        # 清理
        factory.unregister("mock")

    def test_list_providers(self):
        """测试列出 Provider"""
        factory = ProviderFactory()
        initial_count = len(factory.list_providers())

        factory.register("mock1", MockProvider)
        factory.register("mock2", MockProvider)

        providers = factory.list_providers()
        assert "mock1" in providers
        assert "mock2" in providers
        assert len(providers) == initial_count + 2

        # 清理
        factory.unregister("mock1")
        factory.unregister("mock2")

    def test_is_registered(self):
        """测试检查 Provider 是否已注册"""
        factory = ProviderFactory()
        factory.register("mock", MockProvider)

        assert factory.is_registered("mock") is True
        assert factory.is_registered("nonexistent") is False

        # 清理
        factory.unregister("mock")

    def test_get_provider_class(self):
        """测试获取 Provider 类"""
        factory = ProviderFactory()
        factory.register("mock", MockProvider)

        provider_class = factory.get_provider_class("mock")
        assert provider_class == MockProvider

        with pytest.raises(ProviderNotFoundError):
            factory.get_provider_class("nonexistent")

        # 清理
        factory.unregister("mock")

    def test_clear(self):
        """测试清空所有 Provider"""
        factory = ProviderFactory()
        factory.list_providers().copy()

        factory.register("mock1", MockProvider)
        factory.register("mock2", MockProvider)

        factory.clear()
        assert len(factory._providers) == 0

        # 恢复内置 Provider
        from unilogin.factory import _register_builtin_providers

        _register_builtin_providers()


class TestGlobalFunctions:
    """测试全局函数"""

    def test_get_provider_github(self, sample_provider_config):
        """测试获取 GitHub Provider"""
        provider = get_provider("github", sample_provider_config)
        assert isinstance(provider, GitHubProvider)

    def test_get_provider_wechat(self, sample_provider_config):
        """测试获取微信 Provider"""
        provider = get_provider("wechat", sample_provider_config)
        assert isinstance(provider, WeChatProvider)

    def test_get_provider_with_kwargs(self):
        """测试使用关键字参数获取 Provider"""
        provider = get_provider(
            "github",
            client_id="test_id",
            client_secret="test_secret",
            redirect_uri="http://localhost:8000/callback",
        )
        assert isinstance(provider, GitHubProvider)
        assert provider.config.client_id == "test_id"

    def test_get_provider_not_found(self):
        """测试获取不存在的 Provider"""
        with pytest.raises(ProviderNotFoundError):
            get_provider("nonexistent")

    def test_register_provider_global(self):
        """测试全局注册 Provider"""
        register_provider("test_mock", MockProvider)

        # 验证注册成功
        providers = list_providers()
        assert "test_mock" in providers

        # 清理
        from unilogin.factory import _factory

        _factory.unregister("test_mock")

    def test_list_providers_global(self):
        """测试全局列出 Provider"""
        providers = list_providers()

        # 应该包含内置的 Provider
        assert "github" in providers
        assert "wechat" in providers
        assert isinstance(providers, list)

    def test_builtin_providers_registered(self):
        """测试内置 Provider 已自动注册"""
        from unilogin.factory import _factory

        # 验证内置 Provider 已注册
        assert _factory.is_registered("github")
        assert _factory.is_registered("wechat")

        # 验证 Provider 类正确
        assert _factory.get_provider_class("github") == GitHubProvider
        assert _factory.get_provider_class("wechat") == WeChatProvider

    def test_provider_config_validation(self):
        """测试 Provider 配置验证"""
        # 测试有效配置
        config = ProviderConfig(
            client_id="test_id",
            client_secret="test_secret",
            redirect_uri="http://localhost:8000/callback",
        )
        provider = get_provider("github", config)
        assert isinstance(provider, GitHubProvider)

        # 测试无效配置（缺少必需字段）
        with pytest.raises(ConfigError):
            get_provider("github", client_id="test_id")  # 缺少 client_secret

    def test_provider_config_from_dict(self):
        """测试从字典创建 Provider 配置"""
        config_dict = {
            "client_id": "test_id",
            "client_secret": "test_secret",
            "redirect_uri": "http://localhost:8000/callback",
        }

        provider = get_provider("github", **config_dict)
        assert isinstance(provider, GitHubProvider)
        assert provider.config.client_id == "test_id"
        assert provider.config.client_secret == "test_secret"
        assert provider.config.redirect_uri == "http://localhost:8000/callback"
