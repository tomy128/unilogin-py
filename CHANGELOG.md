# 更新日志

本文档记录了 unilogin-py 项目的所有重要变更。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)，
并且本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [未发布]

### 计划中
- 新增 QQ Provider 支持
- 新增支付宝 Provider 支持
- 新增 Google Provider 支持
- FastAPI 集成示例
- 缓存机制支持
- 异步支持

## [0.1.0] - 2024-01-XX

### 新增
- 🎉 项目初始版本发布
- ✨ 核心架构实现
  - BaseProvider 抽象基类
  - 统一的数据模型（UserInfo、TokenInfo、ProviderConfig）
  - 异常处理体系
  - HTTP 客户端封装
- 🔌 Provider 工厂模式
  - 动态注册和加载 Provider
  - 统一的创建接口
  - 内置 Provider 自动注册
- 🚀 支持的 Provider
  - GitHub Provider（完整实现）
  - 微信 Provider（完整实现）
- 📦 Flask 集成示例
  - 完整的登录流程演示
  - 错误处理和状态验证
  - 多 Provider 支持
- 🧪 完整的测试套件
  - 单元测试覆盖率 > 80%
  - 集成测试
  - 线程安全测试
- 📚 完善的文档
  - 详细的 README
  - API 文档
  - 使用示例
  - 扩展指南

### 技术特性
- 🔹 框架无关设计
- 🔹 插件式架构
- 🔹 统一接口
- 🔹 轻量依赖（仅 requests + pydantic）
- 🔹 类型安全
- 🔹 生产就绪

### 依赖
- Python >= 3.8
- requests >= 2.28.0
- pydantic >= 2.0.0

[未发布]: https://github.com/unilogin-py/unilogin-py/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/unilogin-py/unilogin-py/releases/tag/v0.1.0