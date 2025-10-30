#!/usr/bin/env python
# -*- coding: utf-8 -*-

from setuptools import find_packages, setup

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [
        line.strip() for line in fh if line.strip() and not line.startswith("#")
    ]

setup(
    name="unilogin-py",
    version="0.1.0",
    author="unilogin-py Team",
    author_email="contact@unilogin-py.com",
    description="一个框架无关的统一第三方登录 Python SDK",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/unilogin-py/unilogin-py",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Internet :: WWW/HTTP",
        "Topic :: System :: Systems Administration :: Authentication/Directory",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "black>=22.0.0",
            "flake8>=5.0.0",
            "mypy>=1.0.0",
        ],
        "examples": [
            "flask>=2.0.0",
            "fastapi>=0.68.0",
            "uvicorn>=0.15.0",
        ],
    },
    keywords="oauth2 login authentication wechat github qq alipay",
    project_urls={
        "Bug Reports": "https://github.com/unilogin-py/unilogin-py/issues",
        "Source": "https://github.com/unilogin-py/unilogin-py",
        "Documentation": "https://unilogin-py.readthedocs.io/",
    },
)
