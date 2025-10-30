"""
集成测试

测试整个 unilogin-py 包的集成功能。
"""

from unittest.mock import patch

import pytest

import unilogin
from unilogin import get_provider, list_providers
from unilogin.core.exceptions import UniLoginError
from unilogin.core.models import ProviderConfig, TokenInfo, UserInfo


class TestPackageIntegration:
    """测试包集成"""

    def test_package_exports(self):
        """测试包导出"""
        # 测试主要函数导出
        assert hasattr(unilogin, "get_provider")
        assert hasattr(unilogin, "register_provider")
        assert hasattr(unilogin, "list_providers")

        # 测试数据模型导出
        assert hasattr(unilogin, "UserInfo")
        assert hasattr(unilogin, "TokenInfo")
        assert hasattr(unilogin, "Gender")

        # 测试异常导出
        assert hasattr(unilogin, "UniLoginError")
        assert hasattr(unilogin, "AuthError")
        assert hasattr(unilogin, "ConfigError")

    def test_package_metadata(self):
        """测试包元数据"""
        assert hasattr(unilogin, "__version__")
        assert hasattr(unilogin, "__author__")
        assert hasattr(unilogin, "__email__")

        assert isinstance(unilogin.__version__, str)
        assert isinstance(unilogin.__author__, str)
        assert isinstance(unilogin.__email__, str)

    def test_list_builtin_providers(self):
        """测试列出内置 Provider"""
        providers = list_providers()

        assert isinstance(providers, list)
        assert "github" in providers
        assert "wechat" in providers
        assert len(providers) >= 2

    def test_create_github_provider(self):
        """测试创建 GitHub Provider"""
        config = ProviderConfig(
            client_id="test_github_id",
            client_secret="test_github_secret",
            redirect_uri="http://localhost:8000/callback",
        )

        provider = get_provider("github", config)
        assert provider is not None
        assert provider.config == config

        # 测试获取授权 URL
        auth_url = provider.get_auth_url(state="test_state")
        assert "github.com" in auth_url
        assert "test_github_id" in auth_url
        assert "test_state" in auth_url

    def test_create_wechat_provider(self):
        """测试创建微信 Provider"""
        config = ProviderConfig(
            client_id="test_wechat_id",
            client_secret="test_wechat_secret",
            redirect_uri="http://localhost:8000/callback",
        )

        provider = get_provider("wechat", config)
        assert provider is not None
        assert provider.config == config

        # 测试获取授权 URL
        auth_url = provider.get_auth_url(state="test_state")
        assert "weixin.qq.com" in auth_url
        assert "test_wechat_id" in auth_url
        assert "test_state" in auth_url

    def test_provider_workflow_simulation(self):
        """测试 Provider 工作流程模拟"""
        # 创建 Provider
        provider = get_provider(
            "github",
            client_id="test_id",
            client_secret="test_secret",
            redirect_uri="http://localhost:8000/callback",
        )

        # 1. 获取授权 URL
        auth_url = provider.get_auth_url(state="random_state")
        assert isinstance(auth_url, str)
        assert "github.com" in auth_url

        # 2. 模拟授权码交换（使用 mock）
        with patch.object(provider, "_make_request") as mock_request:
            # 模拟令牌响应
            mock_request.return_value = {
                "access_token": "gho_test_token",
                "token_type": "bearer",
                "scope": "user:email",
            }

            token = provider.exchange_code("test_authorization_code")
            assert isinstance(token, TokenInfo)
            assert token.access_token == "gho_test_token"

        # 3. 模拟获取用户信息
        with patch.object(provider, "_make_request") as mock_request:
            # 模拟用户响应
            mock_request.return_value = {
                "id": 12345,
                "login": "testuser",
                "name": "Test User",
                "email": "test@example.com",
                "avatar_url": "https://avatars.githubusercontent.com/u/12345?v=4",
            }

            user_info = provider.get_user_info(token)
            assert isinstance(user_info, UserInfo)
            assert user_info.id == "12345"
            assert user_info.nickname == "testuser"
            assert user_info.email == "test@example.com"

    def test_error_handling_integration(self):
        """测试错误处理集成"""
        # 测试创建不存在的 Provider
        with pytest.raises(UniLoginError):
            get_provider("nonexistent_provider")

        # 测试无效配置
        with pytest.raises(UniLoginError):
            get_provider("github")  # 缺少配置

        # 测试 Provider 错误处理
        provider = get_provider(
            "github",
            client_id="test_id",
            client_secret="test_secret",
            redirect_uri="http://localhost:8000/callback",
        )

        with patch.object(provider, "_make_request") as mock_request:
            # 模拟 API 错误
            mock_request.return_value = {
                "error": "invalid_client",
                "error_description": "Client authentication failed",
            }

            with pytest.raises(UniLoginError):
                provider.exchange_code("invalid_code")

    def test_multiple_providers_coexistence(self):
        """测试多个 Provider 共存"""
        # 创建 GitHub Provider
        github_provider = get_provider(
            "github",
            client_id="github_id",
            client_secret="github_secret",
            redirect_uri="http://localhost:8000/callback",
        )

        # 创建微信 Provider
        wechat_provider = get_provider(
            "wechat",
            client_id="wechat_id",
            client_secret="wechat_secret",
            redirect_uri="http://localhost:8000/callback",
        )

        # 验证两个 Provider 独立工作
        github_url = github_provider.get_auth_url()
        wechat_url = wechat_provider.get_auth_url()

        assert "github.com" in github_url
        assert "weixin.qq.com" in wechat_url
        assert github_url != wechat_url

    def test_config_flexibility(self):
        """测试配置灵活性"""
        # 使用 ProviderConfig 对象
        config = ProviderConfig(
            client_id="test_id",
            client_secret="test_secret",
            redirect_uri="http://localhost:8000/callback",
            scope="user:email",
            extra_params={"custom_param": "value"},
        )
        provider1 = get_provider("github", config)

        # 使用关键字参数
        provider2 = get_provider(
            "github",
            client_id="test_id",
            client_secret="test_secret",
            redirect_uri="http://localhost:8000/callback",
        )

        # 验证两种方式都有效
        assert provider1.config.client_id == provider2.config.client_id
        assert provider1.config.client_secret == provider2.config.client_secret

    @pytest.mark.slow
    def test_real_api_endpoints_reachable(self):
        """测试真实 API 端点可达性（慢速测试）"""
        import requests

        # 测试 GitHub API 可达性
        try:
            response = requests.get("https://api.github.com", timeout=5)
            assert response.status_code in [200, 403]  # 403 表示需要认证但端点可达
        except requests.RequestException:
            pytest.skip("GitHub API 不可达")

        # 测试微信 API 可达性
        try:
            response = requests.get("https://api.weixin.qq.com", timeout=5)
            # 微信 API 可能返回不同的状态码
            assert response.status_code in [200, 400, 403, 404]
        except requests.RequestException:
            pytest.skip("微信 API 不可达")

    def test_thread_safety_simulation(self):
        """测试线程安全性模拟"""
        import threading
        import time

        results = []
        errors = []
        lock = threading.Lock()

        def create_provider_worker(worker_id):
            try:
                # 添加小延迟确保线程并发
                time.sleep(0.01)
                provider = get_provider(
                    "github",
                    client_id=f"test_id_{worker_id}",
                    client_secret="test_secret",
                    redirect_uri="http://localhost:8000/callback",
                )
                with lock:
                    results.append(provider)
            except Exception as e:
                with lock:
                    errors.append(e)

        # 创建多个线程同时创建 Provider
        threads = []
        for i in range(5):
            thread = threading.Thread(target=create_provider_worker, args=(i,))
            threads.append(thread)

        # 启动所有线程
        for thread in threads:
            thread.start()

        # 等待所有线程完成
        for thread in threads:
            thread.join(timeout=5.0)  # 添加超时

        # 验证结果
        assert len(errors) == 0, f"线程安全测试失败: {errors}"
        assert len(results) == 5, f"期望5个结果，实际得到{len(results)}个"

        # 验证每个 Provider 都是独立的
        client_ids = [p.config.client_id for p in results]
        assert (
            len(set(client_ids)) == 5
        ), f"期望5个不同的client_id，实际得到{len(set(client_ids))}个"
