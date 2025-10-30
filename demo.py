#!/usr/bin/env python3
"""
unilogin-py 功能演示脚本

演示 SDK 的核心功能，包括：
1. Provider 创建
2. 授权 URL 生成
3. 数据模型使用
4. 错误处理
"""

import sys

sys.path.insert(0, ".")

from unilogin import Gender, TokenInfo, UserInfo, get_provider, list_providers
from unilogin.core.exceptions import ProviderNotFoundError


def print_section(title):
    """打印章节标题"""
    print(f"\n{'='*60}")
    print(f" {title}")
    print(f"{'='*60}")


def demo_provider_list():
    """演示 Provider 列表功能"""
    print_section("1. 可用的 Provider 列表")

    providers = list_providers()
    print(f"共有 {len(providers)} 个可用的 Provider:")
    for i, provider in enumerate(providers, 1):
        print(f"  {i}. {provider}")


def demo_github_provider():
    """演示 GitHub Provider"""
    print_section("2. GitHub Provider 演示")

    try:
        # 创建 GitHub Provider
        github = get_provider(
            "github",
            client_id="demo_github_client_id",
            client_secret="demo_github_client_secret",
            redirect_uri="http://localhost:8000/callback/github",
        )

        print(f"✅ GitHub Provider 创建成功")
        print(f"   Provider 名称: {github.name}")
        print(f"   默认权限范围: {github.default_scope}")

        # 生成授权 URL
        auth_url = github.get_auth_url(state="demo_state_123")
        print(f"   授权 URL: {auth_url}")

        # 展示 URL 参数解析
        from urllib.parse import parse_qs, urlparse

        parsed = urlparse(auth_url)
        params = parse_qs(parsed.query)
        print(f"   URL 参数解析:")
        for key, value in params.items():
            print(f"     {key}: {value[0]}")

    except Exception as e:
        print(f"❌ GitHub Provider 演示失败: {e}")


def demo_wechat_provider():
    """演示微信 Provider"""
    print_section("3. 微信 Provider 演示")

    try:
        # 创建微信 Provider
        wechat = get_provider(
            "wechat",
            client_id="demo_wechat_appid",
            client_secret="demo_wechat_secret",
            redirect_uri="http://localhost:8000/callback/wechat",
        )

        print(f"✅ 微信 Provider 创建成功")
        print(f"   Provider 名称: {wechat.name}")
        print(f"   默认权限范围: {wechat.default_scope}")

        # 生成授权 URL
        auth_url = wechat.get_auth_url(state="demo_state_456")
        print(f"   授权 URL: {auth_url}")

        # 展示 URL 参数解析
        from urllib.parse import parse_qs, urlparse

        parsed = urlparse(auth_url)
        params = parse_qs(parsed.query)
        print(f"   URL 参数解析:")
        for key, value in params.items():
            print(f"     {key}: {value[0]}")

    except Exception as e:
        print(f"❌ 微信 Provider 演示失败: {e}")


def demo_data_models():
    """演示数据模型"""
    print_section("4. 数据模型演示")

    # UserInfo 模型演示
    print("📋 UserInfo 模型:")
    try:
        user = UserInfo(
            id="demo_user_123",
            nickname="演示用户",
            email="demo@example.com",
            avatar_url="https://example.com/avatar.jpg",
            gender=Gender.MALE,
            raw_data={
                "platform": "github",
                "created_at": "2023-01-01",
                "followers": 100,
            },
        )

        print(f"   ✅ 用户信息创建成功")
        print(f"   用户ID: {user.id}")
        print(f"   昵称: {user.nickname}")
        print(f"   邮箱: {user.email}")
        print(f"   性别: {user.gender}")
        print(f"   头像: {user.avatar_url}")
        print(f"   原始数据: {user.raw_data}")

    except Exception as e:
        print(f"   ❌ UserInfo 模型演示失败: {e}")

    # TokenInfo 模型演示
    print("\n🔑 TokenInfo 模型:")
    try:
        token = TokenInfo(
            access_token="demo_access_token_abc123",
            token_type="Bearer",
            expires_in=3600,
            refresh_token="demo_refresh_token_xyz789",
            scope="user:email",
        )

        print(f"   ✅ 令牌信息创建成功")
        print(f"   访问令牌: {token.access_token[:20]}...")
        print(f"   令牌类型: {token.token_type}")
        print(f"   过期时间: {token.expires_in} 秒")
        print(f"   刷新令牌: {token.refresh_token[:20]}...")
        print(f"   权限范围: {token.scope}")
        print(f"   是否过期: {token.is_expired()}")

        if token.remaining_time():
            remaining = token.remaining_time()
            print(f"   剩余时间: {remaining.total_seconds():.0f} 秒")

    except Exception as e:
        print(f"   ❌ TokenInfo 模型演示失败: {e}")


def demo_error_handling():
    """演示错误处理"""
    print_section("5. 错误处理演示")

    # 测试不存在的 Provider
    print("🚫 测试不存在的 Provider:")
    try:
        unknown_provider = get_provider("unknown_provider")
    except ProviderNotFoundError as e:
        print(f"   ✅ 正确捕获异常: {type(e).__name__}")
        print(f"   错误信息: {e}")
    except Exception as e:
        print(f"   ❌ 意外异常: {type(e).__name__}: {e}")


def demo_workflow():
    """演示完整工作流程"""
    print_section("6. 完整工作流程演示")

    print("🔄 OAuth2 登录流程:")
    print("   1. 用户访问应用")
    print("   2. 用户选择第三方登录平台")
    print("   3. 应用生成授权 URL")
    print("   4. 用户跳转到第三方平台授权")
    print("   5. 用户授权后跳转回应用")
    print("   6. 应用获取授权码")
    print("   7. 应用使用授权码换取访问令牌")
    print("   8. 应用使用访问令牌获取用户信息")
    print("   9. 应用完成登录流程")


def main():
    """主函数"""
    print("🚀 unilogin-py SDK 功能演示")
    print("这是一个统一的第三方登录 Python SDK")

    try:
        demo_provider_list()
        demo_github_provider()
        demo_wechat_provider()
        demo_data_models()
        demo_error_handling()
        demo_workflow()

        print_section("演示完成")
        print("🎉 所有功能演示完成！")
        print("\n📚 更多信息:")
        print("   - 查看 README.md 了解详细使用说明")
        print("   - 查看 examples/ 目录了解集成示例")
        print("   - 查看 tests/ 目录了解测试用例")
        print("   - 运行 pytest 执行完整测试")

    except Exception as e:
        print(f"\n❌ 演示过程中发生错误: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
