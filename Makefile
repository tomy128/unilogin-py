# unilogin-py 代码质量检查 Makefile
# 使用方法: make <target>

.PHONY: help format lint type-check quality-check install-dev clean

# 默认目标
help:
	@echo "可用的命令:"
	@echo "  install-dev     - 安装开发依赖"
	@echo "  format          - 格式化代码 (black + isort)"
	@echo "  lint            - 代码风格检查 (flake8)"
	@echo "  type-check      - 类型检查 (mypy)"
	@echo "  quality-check   - 运行所有代码质量检查"
	@echo "  clean           - 清理缓存文件"
	@echo "  test            - 运行测试"

# 安装开发依赖
install-dev:
	@echo "安装开发依赖..."
	pip install -r requirements-dev.txt

# 代码格式化
format:
	@echo "格式化代码..."
	@echo "1. 使用 black 格式化代码..."
	black unilogin/
	@echo "2. 使用 isort 排序导入..."
	isort unilogin/
	@echo "3. 使用 autoflake 移除未使用的导入..."
	autoflake --remove-all-unused-imports --recursive --in-place unilogin/
	@echo "代码格式化完成!"

# 代码风格检查
lint:
	@echo "运行 flake8 代码风格检查..."
	flake8 unilogin/ --max-line-length=128
	@echo "flake8 检查通过!"

# 类型检查
type-check:
	@echo "运行 mypy 类型检查..."
	mypy unilogin/ || echo "mypy 发现了一些类型问题，请查看上面的输出"

# 运行所有代码质量检查
quality-check: format lint type-check
	@echo "所有代码质量检查完成!"

# 运行测试
test:
	@echo "运行测试..."
	pytest tests/ -v --cov=unilogin --cov-report=term-missing

# 清理缓存文件
clean:
	@echo "清理缓存文件..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@echo "缓存文件清理完成!"

# 快速检查（仅 lint 和 type-check，不格式化）
quick-check:
	@echo "运行快速代码质量检查..."
	@$(MAKE) lint
	@$(MAKE) type-check
	@echo "快速检查完成!"