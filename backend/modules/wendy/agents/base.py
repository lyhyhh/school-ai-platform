"""Agent 基类 — 依赖注入 + 抽象接口"""

from abc import ABC, abstractmethod
from typing import Callable

from sqlalchemy.ext.asyncio import AsyncSession


class BaseAgent(ABC):
    """所有 Agent 的基类

    职责：
    - 持有注入的 db 和 llm 依赖
    - 定义统一的 run() 接口
    - 子类实现 _workflow() 返回 {key: value}

    依赖注入让测试可以替换 llm=mock 和 db=mock。
    """

    def __init__(self, db: AsyncSession, llm: Callable):
        self.db = db
        self.llm = llm

    @abstractmethod
    async def run(self, **kwargs) -> dict:
        """执行 Agent 工作流，返回结构化结果"""
        ...
