"""Prompt 加载工具"""

import os


def load_prompt(name: str, **kwargs) -> str:
    """加载 prompt 文件并替换模板变量 {{key}}"""
    path = os.path.join(os.path.dirname(__file__), name)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Prompt 文件不存在: {name}")
    with open(path, encoding="utf-8") as f:
        content = f.read()
    # 替换 {{变量}}
    for key, value in kwargs.items():
        content = content.replace("{{" + key + "}}", str(value))
    return content
