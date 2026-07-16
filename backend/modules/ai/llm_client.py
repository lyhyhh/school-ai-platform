"""LLM API 客户端 — 支持 DeepSeek API 和本地 Qwen 切换"""

from core.config import settings
import httpx


async def chat_completion(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.7,
    max_tokens: int = 2000,
) -> str:
    """统一 LLM 调用接口"""
    if settings.USE_LOCAL_LLM and settings.LOCAL_LLM_URL:
        return await _call_local(system_prompt, user_prompt, temperature)
    else:
        return await _call_deepseek(system_prompt, user_prompt, temperature, max_tokens)


async def _call_deepseek(system_prompt: str, user_prompt: str, temperature: float, max_tokens: int) -> str:
    """调 DeepSeek API"""
    if not settings.DEEPSEEK_API_KEY:
        raise Exception("DeepSeek API Key 未配置")

    async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT) as client:
        resp = await client.post(
            settings.DEEPSEEK_API_URL,
            headers={
                "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
        )
        if resp.status_code != 200:
            raise Exception(f"DeepSeek API 调用失败: {resp.status_code} {resp.text[:200]}")
        return resp.json()["choices"][0]["message"]["content"]


async def _call_local(system_prompt: str, user_prompt: str, temperature: float) -> str:
    """调本地 Ollama Qwen"""
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            settings.LOCAL_LLM_URL,
            json={
                "model": "qwen2.5:7b",
                "prompt": f"{system_prompt}\n\n{user_prompt}",
                "options": {"temperature": temperature},
                "stream": False,
            },
        )
        return resp.json()["response"]
