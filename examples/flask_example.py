"""
Flask 集成示例

演示如何在 Flask 应用中使用 unilogin-py 进行第三方登录。
"""

import os
import secrets

from flask import (
    Flask,
    jsonify,
    redirect,
    render_template_string,
    request,
    session,
    url_for,
)

# 导入 unilogin
from unilogin import get_provider, list_providers
from unilogin.core.exceptions import UniLoginError

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(16))

# 配置信息（实际使用时应该从环境变量或配置文件读取）
PROVIDERS_CONFIG = {
    "github": {
        "client_id": os.environ.get("GITHUB_CLIENT_ID", "your_github_client_id"),
        "client_secret": os.environ.get(
            "GITHUB_CLIENT_SECRET", "your_github_client_secret"
        ),
        "redirect_uri": "http://localhost:5000/callback/github",
    },
    "wechat": {
        "client_id": os.environ.get("WECHAT_CLIENT_ID", "your_wechat_client_id"),
        "client_secret": os.environ.get(
            "WECHAT_CLIENT_SECRET", "your_wechat_client_secret"
        ),
        "redirect_uri": "http://localhost:5000/callback/wechat",
    },
}

# HTML 模板
HOME_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>unilogin-py Flask 示例</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .container { max-width: 800px; margin: 0 auto; }
        .login-buttons { margin: 20px 0; }
        .btn {
            display: inline-block;
            padding: 10px 20px;
            margin: 5px;
            text-decoration: none;
            border-radius: 5px;
            color: white;
        }
        .btn-github { background-color: #333; }
        .btn-wechat { background-color: #1aad19; }
        .user-info {
            background-color: #f5f5f5;
            padding: 20px;
            border-radius: 5px;
            margin: 20px 0;
        }
        .error { color: red; margin: 10px 0; }
        .success { color: green; margin: 10px 0; }
    </style>
</head>
<body>
    <div class="container">
        <h1>unilogin-py Flask 示例</h1>

        {% if user %}
            <div class="user-info">
                <h2>用户信息</h2>
                <p><strong>ID:</strong> {{ user.id }}</p>
                <p><strong>用户名:</strong> {{ user.username or '未提供' }}</p>
                <p><strong>昵称:</strong> {{ user.nickname or '未提供' }}</p>
                <p><strong>邮箱:</strong> {{ user.email or '未提供' }}</p>
                <p><strong>性别:</strong> {{ user.gender }}</p>
                <p><strong>位置:</strong> {{ user.location or '未提供' }}</p>
                <p><strong>个人简介:</strong> {{ user.bio or '未提供' }}</p>
                <p><strong>网站:</strong> {{ user.website or '未提供' }}</p>
                <p><strong>平台:</strong> {{ user.provider }}</p>
                {% if user.avatar_url %}
                    <p><strong>头像:</strong></p>
                    <img src="{{ user.avatar_url }}" alt="头像" style="width: 100px; height: 100px; border-radius: 50px;">
                {% endif %}
                <p><a href="{{ url_for('logout') }}">退出登录</a></p>
            </div>
        {% else %}
            <p>请选择登录方式：</p>
            <div class="login-buttons">
                {% for provider in providers %}
                    <a href="{{ url_for('login', provider=provider) }}" class="btn btn-{{ provider }}">
                        使用 {{ provider.title() }} 登录
                    </a>
                {% endfor %}
            </div>
        {% endif %}

        {% if error %}
            <div class="error">{{ error }}</div>
        {% endif %}

        {% if success %}
            <div class="success">{{ success }}</div>
        {% endif %}

        <h2>可用的 Provider</h2>
        <ul>
            {% for provider in providers %}
                <li>{{ provider }}</li>
            {% endfor %}
        </ul>

        <h2>API 端点</h2>
        <ul>
            <li><a href="{{ url_for('api_user') }}">GET /api/user</a> - 获取当前用户信息</li>
            <li><a href="{{ url_for('api_providers') }}">GET /api/providers</a> - 获取可用的 Provider 列表</li>
        </ul>
    </div>
</body>
</html>
"""


@app.route("/")
def home():
    """首页"""
    user = session.get("user")
    error = request.args.get("error")
    success = request.args.get("success")
    providers = list_providers()

    return render_template_string(
        HOME_TEMPLATE, user=user, error=error, success=success, providers=providers
    )


@app.route("/login/<provider>")
def login(provider):
    """开始登录流程"""
    try:
        # 检查 Provider 是否支持
        if provider not in PROVIDERS_CONFIG:
            return redirect(url_for("home", error=f"不支持的登录方式: {provider}"))

        # 获取 Provider 实例
        provider_instance = get_provider(provider, **PROVIDERS_CONFIG[provider])

        # 生成状态参数防止 CSRF 攻击
        state = secrets.token_urlsafe(32)
        session["oauth_state"] = state
        session["oauth_provider"] = provider

        # 获取授权 URL
        auth_url = provider_instance.get_auth_url(state=state)

        return redirect(auth_url)

    except UniLoginError as e:
        return redirect(url_for("home", error=f"登录失败: {str(e)}"))
    except Exception as e:
        return redirect(url_for("home", error=f"系统错误: {str(e)}"))


@app.route("/callback/<provider>")
def callback(provider):
    """处理登录回调"""
    try:
        # 验证状态参数
        state = request.args.get("state")
        if not state or state != session.get("oauth_state"):
            return redirect(url_for("home", error="状态验证失败，可能存在安全风险"))

        # 验证 Provider
        if provider != session.get("oauth_provider"):
            return redirect(url_for("home", error="Provider 不匹配"))

        # 获取授权码
        code = request.args.get("code")
        if not code:
            error = request.args.get("error", "未知错误")
            error_description = request.args.get("error_description", "")
            return redirect(
                url_for("home", error=f"授权失败: {error} {error_description}")
            )

        # 获取 Provider 实例
        provider_instance = get_provider(provider, **PROVIDERS_CONFIG[provider])

        # 交换令牌
        token = provider_instance.exchange_code(code, state)

        # 获取用户信息
        user_info = provider_instance.get_user_info(token)

        # 保存用户信息到会话
        session["user"] = user_info.dict()
        session["token"] = token.dict()

        # 清理临时数据
        session.pop("oauth_state", None)
        session.pop("oauth_provider", None)

        return redirect(url_for("home", success="登录成功"))

    except UniLoginError as e:
        return redirect(url_for("home", error=f"登录失败: {str(e)}"))
    except Exception as e:
        return redirect(url_for("home", error=f"系统错误: {str(e)}"))


@app.route("/logout")
def logout():
    """退出登录"""
    session.clear()
    return redirect(url_for("home", success="已退出登录"))


# API 端点
@app.route("/api/user")
def api_user():
    """获取当前用户信息 API"""
    user = session.get("user")
    if not user:
        return jsonify({"error": "Not authenticated"}), 401

    return jsonify(user)


@app.route("/api/providers")
def api_providers():
    """获取可用的 Provider 列表 API"""
    providers = list_providers()
    return jsonify({"providers": providers})


@app.route("/api/token/validate")
def api_validate_token():
    """验证令牌有效性 API"""
    user = session.get("user")
    token_data = session.get("token")

    if not user or not token_data:
        return jsonify({"error": "Not authenticated"}), 401

    try:
        # 重新创建令牌对象
        from unilogin.core.models import TokenInfo

        token = TokenInfo(**token_data)

        # 获取 Provider 实例
        provider_name = user["provider"]
        provider_instance = get_provider(
            provider_name, **PROVIDERS_CONFIG[provider_name]
        )

        # 验证令牌
        is_valid = provider_instance.validate_token(token)

        return jsonify(
            {
                "valid": is_valid,
                "expires_in": token.expires_in_seconds(),
                "is_expired": token.is_expired(),
            }
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    """404 错误处理"""
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    """500 错误处理"""
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    print("unilogin-py Flask 示例应用")
    print("=" * 50)
    print("配置说明：")
    print("1. 设置环境变量：")
    print("   - GITHUB_CLIENT_ID: GitHub 应用的 Client ID")
    print("   - GITHUB_CLIENT_SECRET: GitHub 应用的 Client Secret")
    print("   - WECHAT_CLIENT_ID: 微信应用的 App ID")
    print("   - WECHAT_CLIENT_SECRET: 微信应用的 App Secret")
    print("   - SECRET_KEY: Flask 会话密钥（可选）")
    print()
    print("2. 在第三方平台配置回调地址：")
    print("   - GitHub: http://localhost:5000/callback/github")
    print("   - 微信: http://localhost:5000/callback/wechat")
    print()
    print("3. 访问 http://localhost:5000 开始测试")
    print("=" * 50)

    # 检查配置
    missing_config = []
    for provider, config in PROVIDERS_CONFIG.items():
        for key, value in config.items():
            if key in ["client_id", "client_secret"] and value.startswith("your_"):
                missing_config.append(f"{provider.upper()}_{key.upper()}")

    if missing_config:
        print(f"警告: 以下环境变量未配置: {', '.join(missing_config)}")
        print("请配置相应的环境变量后重新启动应用")
        print()

    app.run(debug=True, host="0.0.0.0", port=5000)
