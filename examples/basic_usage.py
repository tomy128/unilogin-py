"""
基础使用示例

演示 unilogin-py 的基本用法。
"""

import os

from unilogin import get_provider, list_providers
from unilogin.core.exceptions import UniLoginError
from unilogin.core.models import ProviderConfig


def main():
    """主函数"""
    print("unilogin-py 基础使用示例")
    print("=" * 40)

    # 1. 查看可用的 Provider
    print("1. 可用的 Provider:")
    providers = list_providers()
    for provider in providers:
        print(f"   - {provider}")
    print()

    # 2. 创建 Provider 实例
    print("2. 创建 GitHub Provider 实例:")

    # 方法一：使用配置对象
    config = ProviderConfig(
        client_id=os.environ.get("GITHUB_CLIENT_ID", "your_github_client_id"),
        client_secret=os.environ.get(
            "GITHUB_CLIENT_SECRET", "your_github_client_secret"
        ),
        redirect_uri="http://localhost:8000/callback",
    )

    try:
        github_provider = get_provider("github", config)
        print(f"   Provider 创建成功: {github_provider}")
    except UniLoginError as e:
        print(f"   Provider 创建失败: {e}")
        return

    # 方法二：使用关键字参数
    print("\n3. 使用关键字参数创建微信 Provider:")
    try:
        wechat_provider = get_provider(
            "wechat",
            client_id=os.environ.get("WECHAT_CLIENT_ID", "your_wechat_client_id"),
            client_secret=os.environ.get(
                "WECHAT_CLIENT_SECRET", "your_wechat_client_secret"
            ),
            redirect_uri="http://localhost:8000/callback",
        )
        print(f"   Provider 创建成功: {wechat_provider}")
    except UniLoginError as e:
        print(f"   Provider 创建失败: {e}")
        return

    # 方法三：创建 QQ Provider
    print("\n4. 创建 QQ Provider:")
    try:
        qq_provider = get_provider(
            "qq",
            client_id=os.environ.get("QQ_CLIENT_ID", "your_qq_client_id"),
            client_secret=os.environ.get("QQ_CLIENT_SECRET", "your_qq_client_secret"),
            redirect_uri="http://localhost:8000/callback",
        )
        print(f"   Provider 创建成功: {qq_provider}")
    except UniLoginError as e:
        print(f"   Provider 创建失败: {e}")
        return

    # 3. 获取授权 URL
    print("\n5. 获取授权 URL:")
    try:
        # GitHub 授权 URL
        github_auth_url = github_provider.get_auth_url(state="random_state_123")
        print(f"   GitHub 授权 URL: {github_auth_url}")

        # 微信授权 URL
        wechat_auth_url = wechat_provider.get_auth_url(state="random_state_456")
        print(f"   微信授权 URL: {wechat_auth_url}")

        # QQ 授权 URL
        qq_auth_url = qq_provider.get_auth_url(state="random_state_789")
        print(f"   QQ 授权 URL: {qq_auth_url}")

    except UniLoginError as e:
        print(f"   获取授权 URL 失败: {e}")

    # 4. 模拟授权码交换（需要真实的授权码）
    print("\n6. 授权码交换示例:")
    print("   注意: 以下代码需要真实的授权码才能执行")
    print("   # 获取授权码后的处理流程")
    print("   code = 'authorization_code_from_callback'")
    print("   token = provider.exchange_code(code)")
    print("   user_info = provider.get_user_info(token)")
    print("   print(f'用户信息: {user_info.nickname}')")

    # 5. 错误处理示例
    print("\n7. 错误处理示例:")
    try:
        # 尝试创建不存在的 Provider
        get_provider("unknown_provider")
    except UniLoginError as e:
        print(f"   捕获到异常: {type(e).__name__}: {e}")

    print("\n示例完成！")
    print("\n使用说明:")
    print("1. 设置环境变量 GITHUB_CLIENT_ID 和 GITHUB_CLIENT_SECRET")
    print("2. 设置环境变量 WECHAT_CLIENT_ID 和 WECHAT_CLIENT_SECRET")
    print("3. 设置环境变量 QQ_CLIENT_ID 和 QQ_CLIENT_SECRET")
    print("4. 在实际应用中，用户点击授权链接后会跳转到回调地址")
    print("5. 从回调地址的查询参数中获取授权码")
    print("6. 使用授权码交换访问令牌")
    print("7. 使用访问令牌获取用户信息")


if __name__ == "__main__":
    main()
