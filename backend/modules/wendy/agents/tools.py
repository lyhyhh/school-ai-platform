"""Agent 工具函数 — AI 编排的基础操作

职责：
1. Prompt 构建（build_prompt / build_translation_prompt）
2. LLM 调用封装（call_llm）
3. 响应解析（parse_llm_json — 失败时 raise）
4. 降级策略（fallback_generate）

依赖关系：
- tools → prompts/__init__ (load_prompt)  — 唯一的外部依赖
- tools → llm_client 通过 callable 注入，无直接 import

设计原则：
- 每个工具函数职责单一
- 失败时不返回猜测数据，而是 raise -> 由节点层决定策略
- 纯函数（除 _load_prompt_file 外无外部依赖）
"""

import json
import re
from typing import Callable

from modules.wendy.prompts import load_prompt as _load_prompt_file


# ─── 自定义异常 ──────────────────────────────────


class LlmParseError(Exception):
    """LLM 输出无法解析为有效 JSON"""
    pass


# ─── Prompt 构建 ─────────────────────────────────


def build_prompt(template: dict, variables: dict) -> str:
    """构建通告生成的 LLM prompt

    优先使用外部 prompt 文件 notice_generate_zh.md，
    文件不存在时使用内置降级 prompt。
    """
    try:
        return _load_prompt_file(
            "notice_generate_zh.md",
            template_title=template.get("title", ""),
            template_content=template.get("content", ""),
            variables=variables,
        )
    except FileNotFoundError:
        return build_default_prompt(template, variables)


def build_translation_prompt(content_zh: str) -> str:
    """构建翻译的 LLM prompt"""
    try:
        return _load_prompt_file("notice_generate_en.md", content_zh=content_zh)
    except FileNotFoundError:
        return f"Translate to formal English:\n\n{content_zh}"


def build_default_prompt(template: dict, variables: dict) -> str:
    """内置降级 prompt（prompt 文件不存在时使用）"""
    parts = [f"- {k}：{v}" for k, v in variables.items()]
    return f"""请根据以下信息生成一份给家长的中文通告：

【范本名称】{template.get('title', '')}
【范本内容】{template.get('content', '')}
【关键信息】
{chr(10).join(parts)}

请返回JSON：{{"title":"通告标题","content_zh":"","summary":"","warnings":[],"confidence":"high"}}"""


# ─── LLM 调用 ────────────────────────────────────


async def call_llm(
    llm_func: Callable,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.7,
    max_tokens: int = 2000,
) -> str:
    """调用 LLM 并返回原始文本输出

    llm_func 通过依赖注入传入，方便测试时注入 mock。
    """
    return await llm_func(system_prompt, user_prompt, temperature, max_tokens)


# ─── 响应解析 ────────────────────────────────────


def parse_llm_json(raw: str) -> dict:
    """从 LLM 输出中提取 JSON

    处理两种格式：
    1. ```json ... ``` 代码块包裹的 JSON
    2. 纯 JSON 字符串

    Raises:
        LlmParseError: 两种格式都解析失败时

    注意：不再返回猜测数据。调用方（节点层）自行决定降级策略。
    """
    raw = raw.strip()
    json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw)
    if json_match:
        raw = json_match.group(1).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        raise LlmParseError(f"LLM 输出无法解析为 JSON: {raw[:300]}")


# ─── 降级策略 ────────────────────────────────────


def fallback_generate(template: dict, variables: dict) -> str:
    """模板变量替换降级

    AI 不可用时，直接用用户填写的变量替换范本中的 {{占位符}}。
    """
    content = template.get("content", "")
    for key, value in variables.items():
        content = content.replace("{{" + key + "}}", str(value))
    return content
