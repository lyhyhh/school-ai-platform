"""Agent 执行追踪 — 数据模型

AgentRun  — 一次 Agent 执行的全生命周期
AgentStep — 图中单个节点的执行记录

两张表共同提供完整的可观测性：
- 每次 run 的执行路径（经过哪些节点）
- 每个节点的耗时和状态
- 支持 HITL 的 thread_id 映射
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from db.session import Base


class AgentRun(Base):
    """Agent 执行记录"""
    __tablename__ = "agent_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    trace_id = Column(String(36), unique=True, nullable=False, index=True)
    agent_name = Column(String(100), nullable=False, comment="NoticeAgent / TranslationAgent")
    status = Column(String(20), default="running", comment="running / completed / failed / interrupted")
    input_data = Column(Text, nullable=True, comment="调用参数 JSON")
    output_data = Column(Text, nullable=True, comment="返回结果 JSON")
    total_duration_ms = Column(Integer, nullable=True)
    error = Column(Text, nullable=True)
    thread_id = Column(String(100), nullable=True, comment="LangGraph thread_id，用于 resume")
    created_at = Column(DateTime, default=datetime.now)
    completed_at = Column(DateTime, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "trace_id": self.trace_id,
            "agent_name": self.agent_name,
            "status": self.status,
            "input_data": self.input_data,
            "output_data": self.output_data,
            "total_duration_ms": self.total_duration_ms,
            "error": self.error,
            "thread_id": self.thread_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


class AgentStep(Base):
    """Agent 单节点执行记录"""
    __tablename__ = "agent_steps"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey("agent_runs.id"), nullable=False, index=True)
    trace_id = Column(String(36), nullable=False, index=True)
    node_name = Column(String(100), nullable=False, comment="build_prompt / call_llm / ...")
    status = Column(String(20), default="completed", comment="completed / failed")
    input_keys = Column(Text, nullable=True, comment="输入 state 的 key 列表 JSON")
    output_keys = Column(Text, nullable=True, comment="输出 state update 的 key 列表 JSON")
    duration_ms = Column(Integer, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "run_id": self.run_id,
            "trace_id": self.trace_id,
            "node_name": self.node_name,
            "status": self.status,
            "input_keys": self.input_keys,
            "output_keys": self.output_keys,
            "duration_ms": self.duration_ms,
            "error": self.error,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
