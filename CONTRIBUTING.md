# 贡献指南

感谢您对 unilogin-py 项目的关注！我们欢迎各种形式的贡献。

## 🤝 如何贡献

### 报告问题

如果您发现了 bug 或有功能建议，请：

1. 检查 [Issues](https://github.com/unilogin-py/unilogin-py/issues) 确认问题未被报告
2. 创建新的 Issue，包含：
   - 清晰的标题和描述
   - 重现步骤（如果是 bug）
   - 期望的行为
   - 实际的行为
   - 环境信息（Python 版本、操作系统等）

### 提交代码

1. **Fork 项目**
   ```bash
   git clone https://github.com/your-username/unilogin-py.git
   cd unilogin-py
   ```

2. **创建开发环境**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -e .[dev]
   ```

3. **创建功能分支**
   ```bash
   git checkout -b feature/your-feature-name
   ```

4. **编写代码**
   - 遵循项目的代码风格
   - 添加必要的测试
   - 更新文档

5. **运行测试**
   ```bash
   # 运行所有测试
   pytest
   
   # 检查代码覆盖率
   pytest --cov=unilogin --cov-report=html
   
   # 代码格式化
   black unilogin/ tests/ examples/
   isort unilogin/ tests/ examples/
   
   # 代码检查
   flake8 unilogin/ tests/ examples/
   mypy unilogin/
   ```

6. **提交更改**
   ```bash
   git add .
   git commit -m "feat: 添加新功能描述"
   ```

7. **推送并创建 Pull Request**
   ```bash
   git push origin feature/your-feature-name
   ```

## 📝 代码规范

### 代码风格

- 使用 [Black](https://black.readthedocs.io/) 进行代码格式化
- 使用 [isort](https://pycqa.github.io/isort/) 整理导入
- 遵循 [PEP 8](https://www.python.org/dev/peps/pep-0008/) 规范
- 使用类型注解

### 提交信息规范

使用 [Conventional Commits](https://www.conventionalcommits.org/) 格式：

```
<类型>[可选的作用域]: <描述>

[可选的正文]

[可选的脚注]
```

类型包括：
- `feat`: 新功能
- `fix`: 修复 bug
- `docs`: 文档更新
- `style`: 代码格式（不影响代码运行的变动）
- `refactor`: 重构（既不是新增功能，也不是修复 bug 的代码变动）
- `test`: 增加测试
- `chore`: 构建过程或辅助工具的变动

示例：
```
feat(github): 添加 GitHub Provider 支持

- 实现 GitHub OAuth2 流程
- 添加用户信息获取功能
- 增加相关测试用例

Closes #123
```

## 🧪 测试指南

### 测试结构

```
tests/
├── conftest.py          # 测试配置和 fixtures
├── test_models.py       # 数据模型测试
├── test_providers.py    # Provider 测试
├── test_factory.py      # 工厂模式测试
└── test_integration.py  # 集成测试
```

### 编写测试

1. **单元测试**：测试单个函数或方法
2. **集成测试**：测试组件间的交互
3. **Mock 外部依赖**：使用 `pytest-mock` 模拟 HTTP 请求

示例：
```python
def test_github_provider_get_auth_url(github_provider):
    """测试 GitHub Provider 授权 URL 生成"""
    auth_url = github_provider.get_auth_url(state="test_state")
    
    assert "github.com/login/oauth/authorize" in auth_url
    assert "client_id=test_id" in auth_url
    assert "state=test_state" in auth_url
```

### 测试覆盖率

- 目标覆盖率：≥ 80%
- 重点测试核心功能和边界情况
- 确保所有 Provider 都有完整的测试

## 🔌 添加新 Provider

1. **创建 Provider 类**
   ```python
   # unilogin/providers/your_provider.py
   from unilogin.core.base_provider import BaseProvider
   
   class YourProvider(BaseProvider):
       @property
       def provider_name(self) -> str:
           return "your_provider"
       
       # 实现必要的方法...
   ```

2. **注册 Provider**
   ```python
   # unilogin/providers/__init__.py
   from .your_provider import YourProvider
   
   __all__ = [..., "YourProvider"]
   ```

3. **添加到工厂**
   ```python
   # unilogin/factory.py
   def _register_builtin_providers():
       # ... 现有代码
       ProviderFactory.register("your_provider", YourProvider)
   ```

4. **编写测试**
   ```python
   # tests/test_providers.py
   class TestYourProvider:
       def test_get_auth_url(self):
           # 测试授权 URL 生成
           pass
       
       def test_get_access_token(self):
           # 测试令牌获取
           pass
       
       def test_get_user_info(self):
           # 测试用户信息获取
           pass
   ```

5. **更新文档**
   - 在 README.md 中添加支持的平台
   - 添加使用示例
   - 更新 CHANGELOG.md

## 📚 文档贡献

- 文档使用 Markdown 格式
- 确保示例代码可以运行
- 添加必要的注释和说明
- 保持文档与代码同步

## 🎯 开发优先级

1. **高优先级**
   - Bug 修复
   - 安全问题
   - 核心功能改进

2. **中优先级**
   - 新 Provider 支持
   - 性能优化
   - 文档改进

3. **低优先级**
   - 代码重构
   - 新功能特性
   - 工具改进

## 📞 获取帮助

- 💬 [讨论区](https://github.com/unilogin-py/unilogin-py/discussions)
- 📧 邮件：contact@unilogin-py.com
- 🐛 [Issues](https://github.com/unilogin-py/unilogin-py/issues)

感谢您的贡献！🎉